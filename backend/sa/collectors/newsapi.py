import os
import time
import requests
from urllib.parse import urlparse
from collections import Counter, defaultdict
from dotenv import load_dotenv

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), '../../.env'),
    override=True
)

from backend.sa.platform_utils import detect_platform


class NewsAPICollector:

    BASE_URL = "https://newsapi.org/v2/everything"

    def __init__(self):
        self.stats = {
            "source": "newsapi",
            "entities": defaultdict(lambda: {
                "queries": 0,
                "api_articles": 0,
                "kept": 0,
                "skipped_duplicate_in_run": 0,
                "skipped_removed": 0,
                "skipped_short": 0,
                "rate_limited": 0,
                "errors": 0,
                "error_samples": [],
                "top_publications": Counter(),
            })
        }

    def collect_entity(self, entity: dict) -> list[dict]:
        """
        Queries NewsAPI for the entity name.
        NewsAPI has a 100 req/day free limit so we use one
        query per entity (5 total across all entities).
        """
        key = os.environ.get("NEWSAPI_KEY")
        if not key:
            print("[NewsAPI] No API key — skipping")
            return []

        entity_name = entity["name"]
        results = []
        seen = set()

        for query in self._build_queries(entity):
            self.stats["entities"][entity_name]["queries"] += 1
            try:
                r = requests.get(
                    self.BASE_URL,
                    params={
                        "q": query,
                        "language": "en",
                        "sortBy": "publishedAt",
                        "pageSize": 100,
                        "apiKey": key
                    },
                    timeout=12
                )

                if r.status_code == 429:
                    print("[NewsAPI] Rate limit hit — daily quota reached")
                    self.stats["entities"][entity_name]["rate_limited"] += 1
                    return results

                if r.status_code == 401:
                    print("[NewsAPI] Invalid API key")
                    self.stats["entities"][entity_name]["errors"] += 1
                    return results

                r.raise_for_status()
                data = r.json()

                if data.get("status") != "ok":
                    print(f"[NewsAPI] Error: {data.get('message', 'unknown')}")
                    self.stats["entities"][entity_name]["errors"] += 1
                    continue

                articles = data.get("articles", [])
                self.stats["entities"][entity_name]["api_articles"] += len(articles)

                for article in articles:
                    url = article.get("url", "")
                    if not url:
                        continue
                    if url in seen:
                        self.stats["entities"][entity_name]["skipped_duplicate_in_run"] += 1
                        continue

                    title = article.get("title") or ""
                    description = article.get("description") or ""

                    if "[Removed]" in title or "[Removed]" in description:
                        self.stats["entities"][entity_name]["skipped_removed"] += 1
                        continue

                    raw_text = f"{title}. {description}".strip()
                    if len(raw_text.split()) < 8:
                        self.stats["entities"][entity_name]["skipped_short"] += 1
                        continue

                    seen.add(url)
                    source_name = (
                        article.get("source", {}).get("name") or
                        urlparse(url).netloc.replace("www.", "")
                    )
                    self.stats["entities"][entity_name]["kept"] += 1
                    self.stats["entities"][entity_name]["top_publications"][source_name] += 1

                    results.append({
                        "entity": entity_name,
                        "source": "newsapi",
                        "source_url": url,
                        "title": title,
                        "raw_text": raw_text,
                        "publication_name": source_name,
                        "published_at": article.get("publishedAt"),
                        "platform": detect_platform(url, "newsapi"),
                        "collection_query": query,
                    })

                time.sleep(0.5)

            except Exception as e:
                self.stats["entities"][entity_name]["errors"] += 1
                samples = self.stats["entities"][entity_name]["error_samples"]
                if len(samples) < 3:
                    samples.append(str(e).replace(key, "[redacted]")[:300])
                print(f"[NewsAPI] Error for '{entity_name}' / '{query}': {e}")

        print(f"[NewsAPI] {entity_name}: {len(results)} articles")
        return results

    def collect_all(self) -> list[dict]:
        """
        Collect for all entities.
        Adds 2-second delay between entities to stay within rate limits.
        """
        from backend.sa.entities import ENTITIES
        all_results = []
        for i, entity in enumerate(ENTITIES):
            all_results.extend(self.collect_entity(entity))
            if i < len(ENTITIES) - 1:
                time.sleep(2)
        return all_results

    def diagnostics(self) -> dict:
        return {
            "source": "newsapi",
            "entities": {
                entity: {
                    **{k: v for k, v in data.items()
                       if k != "top_publications"},
                    "top_publications": data["top_publications"].most_common(10),
                }
                for entity, data in self.stats["entities"].items()
            }
        }

    def _build_queries(self, entity: dict) -> list[str]:
        name = entity["name"]
        aliases = entity.get("aliases", [])
        terms = entity.get("query_terms", [])

        queries = [
            f'"{name}"',
            f'"{name}" AND ("mutual fund" OR MFD OR IFA)',
            f'"{name}" AND (software OR platform OR app)',
            f'"{name}" AND (review OR launch OR funding OR partnership)',
        ]

        for alias in aliases[:3]:
            queries.append(f'"{alias}"')
            queries.append(f'"{alias}" AND ("mutual fund" OR software OR platform)')

        for term in terms[:3]:
            queries.append(f'"{name}" AND "{term}"')

        seen = set()
        unique = []
        for query in queries:
            normalized = " ".join(query.split())
            if normalized.lower() not in seen:
                seen.add(normalized.lower())
                unique.append(normalized)
        return unique
