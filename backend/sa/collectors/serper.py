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


class SerperCollector:

    BASE_URL = "https://google.serper.dev/search"
    PAGE_SIZE = 10
    MAX_PAGES = 3
    MAX_QUERIES_PER_ENTITY = 20

    HIGH_VALUE_DOMAINS = [
        "cafemutual.com", "moneycontrol.com", "livemint.com",
        "economictimes.indiatimes.com", "business-standard.com",
        "financialexpress.com", "outlookmoney.com", "yourstory.com",
        "entrackr.com", "inc42.com", "valuepickr.com", "reddit.com",
        "quora.com",
    ]

    LOW_VALUE_DOMAINS = [
        "glassdoor.", "ambitionbox.", "cutshort.", "wellfound.com",
        "naukri.com", "linkedin.com/jobs", "linkedin.com/in/", "indeed.com",
        "iimjobs.com", "instahyre.com",
    ]

    def __init__(self):
        self.stats = {
            "source": "serper",
            "entities": defaultdict(lambda: {
                "queries": 0,
                "api_results": 0,
                "kept": 0,
                "skipped_duplicate_in_run": 0,
                "skipped_short": 0,
                "skipped_own_domain": 0,
                "errors": 0,
                "error_samples": [],
                "by_quality": Counter(),
                "by_platform": Counter(),
                "top_publications": Counter(),
            })
        }

    def collect_entity(self, entity: dict) -> list[dict]:
        """
        Runs all queries for one entity.
        entity: one dict from ENTITIES list.
        Returns list of mention dicts.
        """
        key = os.environ.get("SERPER_API_KEY")
        if not key:
            print("[Serper] No API key — skipping")
            return []

        results = []
        seen = set()
        entity_name = entity["name"]
        exclude_domains = set(entity.get("own_domains", []))
        if entity.get("exclude_domain"):
            exclude_domains.add(entity["exclude_domain"])

        queries = self._build_queries(entity)
        # First-party queries: site:ownwebsite and LinkedIn company — run without
        # own-domain exclusion so the company's own announcements are captured
        fp_queries = self._build_first_party_queries(entity)

        for query in queries + fp_queries:
            is_fp = query in fp_queries
            self.stats["entities"][entity_name]["queries"] += 1
            try:
                for page in range(1, self.MAX_PAGES + 1):
                    payload = {
                        "q": query,
                        "num": self.PAGE_SIZE,
                        "page": page,
                        "gl": "in",
                        "hl": "en",
                    }
                    # First-party queries: restrict to last week (qdr:w) so results are
                    # recent even when Serper doesn't return an explicit date field.
                    # This aligns with the 7-day window in _build_digests().
                    if is_fp:
                        payload["tbs"] = "qdr:w"
                    r = requests.post(
                        self.BASE_URL,
                        headers={
                            "X-API-KEY": key,
                            "Content-Type": "application/json"
                        },
                        json=payload,
                        timeout=12
                    )
                    r.raise_for_status()
                    data = r.json()
                    organic = data.get("organic", [])
                    self.stats["entities"][entity_name]["api_results"] += len(organic)

                    for rank, item in enumerate(organic, start=1):
                        url = item.get("link", "")
                        if not url:
                            continue
                        if url in seen:
                            self.stats["entities"][entity_name]["skipped_duplicate_in_run"] += 1
                            continue
                        # First-party queries: allow own domain, skip unrelated domains
                        if not is_fp and self._is_own_domain(url, exclude_domains):
                            self.stats["entities"][entity_name]["skipped_own_domain"] += 1
                            continue
                        if not self._is_valid_app_url(url, entity):
                            self.stats["entities"][entity_name]["skipped_duplicate_in_run"] += 1
                            continue
                        if self._is_junk_url(url):
                            self.stats["entities"][entity_name]["skipped_duplicate_in_run"] += 1
                            continue

                        title = item.get("title", "")
                        snippet = item.get("snippet", "")
                        raw_text = f"{title}. {snippet}".strip()

                        if len(raw_text.split()) < 8:
                            self.stats["entities"][entity_name]["skipped_short"] += 1
                            continue

                        domain = self._domain(url)
                        platform = detect_platform(url, "serper")
                        quality = self._quality(url)

                        seen.add(url)
                        self.stats["entities"][entity_name]["kept"] += 1
                        self.stats["entities"][entity_name]["by_quality"][quality] += 1
                        self.stats["entities"][entity_name]["by_platform"][platform] += 1
                        self.stats["entities"][entity_name]["top_publications"][domain] += 1

                        results.append({
                            "entity": entity_name,
                            "source": "serper",
                            "source_url": url,
                            "title": title,
                            "raw_text": raw_text,
                            "publication_name": domain,
                            "published_at": self._parse_date(item.get("date")),
                            "platform": platform,
                            "collection_query": query,
                            "search_page": page,
                            "search_rank": rank,
                            "source_quality": quality,
                            "is_first_party": is_fp,
                        })

                time.sleep(0.3)

            except Exception as e:
                self.stats["entities"][entity_name]["errors"] += 1
                samples = self.stats["entities"][entity_name]["error_samples"]
                if len(samples) < 3:
                    samples.append(str(e)[:300])
                print(f"[Serper] Error for '{query}': {e}")

        print(f"[Serper] {entity_name}: {len(results)} results")
        return results

    def diagnostics(self) -> dict:
        return {
            "source": "serper",
            "entities": {
                entity: {
                    **{k: v for k, v in data.items()
                       if k not in {"by_quality", "by_platform", "top_publications"}},
                    "by_quality": dict(data["by_quality"]),
                    "by_platform": dict(data["by_platform"]),
                    "top_publications": data["top_publications"].most_common(10),
                }
                for entity, data in self.stats["entities"].items()
            }
        }

    def _build_queries(self, entity: dict) -> list[str]:
        name = entity["name"]
        aliases = entity.get("aliases", [])
        query_terms = entity.get("query_terms", [])

        queries = list(entity.get("queries", []))
        base_names = [name] + aliases[:2]

        templates = [
            '"{brand}"',
            '"{brand}" review',
            '"{brand}" complaints',
            '"{brand}" pricing',
            '"{brand}" alternative',
            '"{brand}" vs Investwell',
            '"{brand}" vs REDVision',
            '"{brand}" vs Compoundexpress',
            '"{brand}" MFD',
            '"{brand}" mutual fund distributor',
            '"{brand}" IFA software',
            '"{brand}" experience',
            '"{brand}" India fintech',
            '"{brand}" site:cafemutual.com',
            '"{brand}" site:moneycontrol.com',
            '"{brand}" site:valueresearchonline.com',
            '"{brand}" site:linkedin.com',
            '"{brand}" site:youtube.com',
            '"{brand}" site:play.google.com',
            '"{brand}" site:apps.apple.com',
            '"{brand}" site:quora.com',
            '"{brand}" site:reddit.com',
            '"{brand}" site:twitter.com',
            '"{brand}" site:facebook.com',
            '"{brand}" app review',
            '"{brand}" software review India',
            '"{brand}" mutual fund software review',
            '"{brand}" IFA platform review',
        ]

        for brand in base_names:
            for template in templates:
                queries.append(template.format(brand=brand))

        for term in query_terms:
            queries.append(f'"{name}" "{term}"')
            queries.append(f'{name} {term} India')

        seen = set()
        unique = []
        for query in queries:
            normalized = " ".join(query.split())
            if normalized.lower() not in seen:
                seen.add(normalized.lower())
                unique.append(normalized)
        return unique[:self.MAX_QUERIES_PER_ENTITY]

    def _build_first_party_queries(self, entity: dict) -> list[str]:
        """
        Queries that target the company's own website and LinkedIn company page.
        These run WITHOUT own-domain exclusion so we capture first-party announcements.
        """
        name = entity["name"]
        own_domains = entity.get("own_domains", [])
        linkedin = entity.get("linkedin_company", "")
        queries = []

        # Company website: surface their own blog/news/product pages via Serper
        for domain in own_domains[:1]:
            queries.append(f"site:{domain}")
            queries.append(f"site:{domain} new OR launch OR feature OR update OR release")

        # LinkedIn company page posts
        if linkedin:
            queries.append(f"site:linkedin.com/company/{linkedin}")
            queries.append(f'"{name}" site:linkedin.com/posts')

        seen = set()
        return [q for q in queries if not (q.lower() in seen or seen.add(q.lower()))]

    def collect_all(self) -> list[dict]:
        """Collect for all entities."""
        from backend.sa.entities import ENTITIES
        all_results = []
        for entity in ENTITIES:
            all_results.extend(self.collect_entity(entity))
        return all_results

    def _domain(self, url: str) -> str:
        try:
            return urlparse(url).netloc.replace("www.", "")
        except Exception:
            return "unknown"

    def _is_own_domain(self, url: str, domains: set[str]) -> bool:
        try:
            netloc = urlparse(url).netloc.lower().replace("www.", "")
        except Exception:
            return False
        return any(netloc == d or netloc.endswith("." + d) for d in domains)

    def _is_junk_url(self, url: str) -> bool:
        """Block URL patterns that are structurally useless regardless of content."""
        u = url.lower()
        # Twitter/X profile pages — no content, just an account listing
        # Actual tweets contain /status/ in the URL
        if ("twitter.com/" in u or "x.com/" in u):
            if "/status/" not in u and "/search?" not in u:
                return True
        return False

    def _is_valid_app_url(self, url: str, entity: dict) -> bool:
        """
        Returns False for two cases:
        1. App Store 'You Might Also Like' / 'Customers Also Bought' sidebar URLs.
        2. Play Store or App Store pages whose app ID does not belong to this entity.
        All non-app-store URLs pass unconditionally.
        """
        url_lower = url.lower()

        # Sidebar / cross-listing pages — never useful
        if "see-all=customers-also-bought" in url_lower:
            return False
        if "see-all=top-free-apps" in url_lower:
            return False

        app_ids = entity.get("app_ids", {})
        play_ids = [pid.lower() for pid in app_ids.get("play_store", [])]
        store_ids = [sid.lower() for sid in app_ids.get("app_store", [])]

        # Play Store app page — validate app ID
        if "play.google.com/store/apps/details" in url_lower and play_ids:
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(url).query)
            pkg = (qs.get("id") or [""])[0].lower()
            return any(pkg == pid for pid in play_ids)

        # App Store app page — validate numeric app ID in URL
        if ("apps.apple.com" in url_lower and "/app/" in url_lower) and store_ids:
            import re
            match = re.search(r'/id(\d+)', url_lower)
            if match:
                return match.group(1) in store_ids
            # URL without explicit id= (e.g. numeric-only path) — let through
            return True

        return True

    def _quality(self, url: str) -> str:
        url_lower = url.lower()
        domain = self._domain(url_lower)
        if any(d in url_lower for d in self.LOW_VALUE_DOMAINS):
            return "low"
        if any(domain == d or domain.endswith("." + d)
               for d in self.HIGH_VALUE_DOMAINS):
            return "high"
        if any(d in domain for d in ("linkedin.com", "facebook.com", "youtube.com",
                                     "play.google.com", "apps.apple.com")):
            return "medium"
        return "medium"

    def _parse_date(self, date_str):
        if not date_str:
            return None
        try:
            from dateutil import parser
            return parser.parse(date_str).isoformat()
        except Exception:
            return None
