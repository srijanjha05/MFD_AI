"""
News collector — Serper /news + Google News RSS + Trafilatura enrichment.

Discovery:  Serper /news API  (already-held key)
            Google News RSS   (free, no key)
Enrichment: Trafilatura fetches the full article body for the top items
            so the classifier and digest have real content, not a snippet.
"""
import os
import time
import requests
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, urlparse
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), '../../.env'),
    override=True
)

from backend.sa.platform_utils import detect_platform

SERPER_NEWS_URL = "https://google.serper.dev/news"
GNEWS_RSS       = "https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"

# Domains we know block Trafilatura — skip to avoid wasted time
SKIP_FETCH_DOMAINS = {
    "linkedin.com", "twitter.com", "x.com", "facebook.com",
    "instagram.com", "play.google.com", "apps.apple.com",
}


class NewsCollector:

    def __init__(self):
        self.stats = defaultdict(lambda: {
            "serper_news": 0, "gnews_rss": 0,
            "enriched": 0, "enrich_failed": 0, "errors": 0,
        })

    def collect_entity(self, entity: dict) -> list[dict]:
        name = entity["name"]
        results = []
        seen: set[str] = set()

        queries = self._build_queries(entity)

        for q in queries:
            for item in self._serper_news(name, q):
                if item["source_url"] not in seen:
                    seen.add(item["source_url"])
                    results.append(item)
                    self.stats[name]["serper_news"] += 1
            time.sleep(0.3)

        for q in queries[:4]:
            for item in self._gnews_rss(name, q):
                if item["source_url"] not in seen:
                    seen.add(item["source_url"])
                    results.append(item)
                    self.stats[name]["gnews_rss"] += 1
            time.sleep(0.4)

        # Enrich top-20 items with full article text via Trafilatura
        if results:
            results = self._enrich(name, results, max_items=20)

        print(f"[NewsCollector] {name}: {len(results)} news items")
        return results

    def collect_all(self) -> list[dict]:
        from backend.sa.entities import ENTITIES
        all_results = []
        for entity in ENTITIES:
            all_results.extend(self.collect_entity(entity))
        return all_results

    def diagnostics(self) -> dict:
        return dict(self.stats)

    # ------------------------------------------------------------------ #
    #  Discovery                                                           #
    # ------------------------------------------------------------------ #

    def _build_queries(self, entity: dict) -> list[str]:
        name  = entity["name"]
        terms = entity.get("query_terms", [])[:2]
        aliases = entity.get("aliases", [])[:1]
        base_term = terms[0] if terms else "MFD"

        templates = [
            f"{name} new feature",
            f"{name} product launch",
            f"{name} update 2025",
            f"{name} partnership",
            f"{name} announcement",
            f"{name} {base_term}",
        ]
        for alias in aliases:
            templates.append(f"{alias} launch OR update OR feature 2025")

        seen: set[str] = set()
        unique = []
        for q in templates:
            if q.lower() not in seen:
                seen.add(q.lower())
                unique.append(q)
        return unique[:4]

    def _serper_news(self, entity_name: str, query: str) -> list[dict]:
        key = os.environ.get("SERPER_API_KEY")
        if not key:
            return []
        try:
            r = requests.post(
                SERPER_NEWS_URL,
                headers={"X-API-KEY": key, "Content-Type": "application/json"},
                json={"q": query, "num": 10, "gl": "in", "hl": "en"},
                timeout=12,
            )
            r.raise_for_status()
            items = []
            for art in r.json().get("news", []):
                url = art.get("link", "")
                if not url:
                    continue
                title   = art.get("title", "")
                snippet = art.get("snippet", "")
                raw     = f"{title}. {snippet}".strip()
                if len(raw.split()) < 5:
                    continue
                items.append(self._make_item(entity_name, url, title, raw,
                                             art.get("source", self._domain(url)),
                                             art.get("date")))
            return items
        except Exception as e:
            self.stats[entity_name]["errors"] += 1
            print(f"[NewsCollector] Serper error '{query}': {e}")
            return []

    def _gnews_rss(self, entity_name: str, query: str) -> list[dict]:
        try:
            url = GNEWS_RSS.format(q=quote_plus(query))
            r = requests.get(url, timeout=12,
                             headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            root = ET.fromstring(r.content)
            items = []
            for item in root.findall(".//item"):
                link  = (item.findtext("link") or "").strip()
                title = (item.findtext("title") or "").strip()
                desc  = (item.findtext("description") or "").strip()
                if not link or not title:
                    continue
                raw = f"{title}. {desc}".strip()
                if len(raw.split()) < 5:
                    continue
                src = item.find("source")
                pub = src.text if src is not None else self._domain(link)
                items.append(self._make_item(entity_name, link, title, raw,
                                             pub, item.findtext("pubDate")))
            return items
        except Exception as e:
            self.stats[entity_name]["errors"] += 1
            print(f"[NewsCollector] RSS error '{query}': {e}")
            return []

    def _make_item(self, entity_name, url, title, raw_text,
                   pub_name, published_at) -> dict:
        return {
            "entity":           entity_name,
            "source":           "news",
            "source_url":       url,
            "title":            title,
            "raw_text":         raw_text,
            "publication_name": pub_name,
            "published_at":     published_at,
            "platform":         detect_platform(url, "news"),
            "content_type":     "news",
        }

    # ------------------------------------------------------------------ #
    #  Trafilatura enrichment                                              #
    # ------------------------------------------------------------------ #

    def _enrich(self, entity_name: str, items: list[dict],
                max_items: int = 20) -> list[dict]:
        """
        Fetches full article text for up to max_items news items.
        Items whose snippet is already long (>100 words) are skipped.
        Runs up to 5 fetches in parallel.
        """
        try:
            import trafilatura
        except ImportError:
            return items

        to_enrich = [
            (i, item) for i, item in enumerate(items[:max_items])
            if len(item.get("raw_text", "").split()) < 100
            and not any(d in item["source_url"] for d in SKIP_FETCH_DOMAINS)
        ]

        if not to_enrich:
            return items

        results = list(items)   # shallow copy

        def fetch_one(idx_item):
            idx, item = idx_item
            try:
                downloaded = trafilatura.fetch_url(item["source_url"],
                                                   no_ssl=True)
                if not downloaded:
                    return idx, None
                text = trafilatura.extract(
                    downloaded,
                    include_comments=False,
                    include_tables=False,
                    no_fallback=False,
                )
                return idx, text
            except Exception:
                return idx, None

        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = {pool.submit(fetch_one, pair): pair[0]
                       for pair in to_enrich}
            for future in as_completed(futures):
                idx, text = future.result()
                if text and len(text.split()) > len(
                        results[idx].get("raw_text", "").split()):
                    results[idx] = dict(results[idx])
                    results[idx]["raw_text"] = text[:3000]
                    self.stats[entity_name]["enriched"] += 1
                else:
                    self.stats[entity_name]["enrich_failed"] += 1

        return results

    # ------------------------------------------------------------------ #

    def _domain(self, url: str) -> str:
        try:
            return urlparse(url).netloc.replace("www.", "")
        except Exception:
            return "unknown"
