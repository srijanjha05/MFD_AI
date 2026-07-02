import time
import random
from urllib.parse import quote_plus

from backend.sa.scraper_parsers.fetcher import SmartFetcher
from backend.sa.scraper_parsers.google import parse_google_results
from backend.sa.scraper_parsers.reddit import parse_reddit_results
from backend.sa.scraper_parsers.quora import parse_quora_results
from backend.sa.scraper_parsers.valuepickr_selenium import parse_valuepickr_html_results
from backend.sa.scraper_parsers.moneycontrol import parse_moneycontrol_results
from backend.sa.scraper_parsers.new_reddit import parse_new_reddit_results
from backend.sa.scraper_parsers.g2 import parse_g2_results
from backend.sa.scraper_parsers.capterra import parse_capterra_results
from backend.sa.platform_utils import detect_platform

NOISE_SIGNALS = [
    "hiring", "apply now", "job opening", "vacancy",
    "we are looking for", "join our team",
]


class ScraperCollector:
    """
    Second collection method, additive to SerperCollector/NewsAPICollector.
    Scrapes public pages with SmartFetcher for each entity already defined
    in entities.py.
    """

    def __init__(self):
        self.fetcher = None
        self.stats = {
            "blocked_or_empty": 0,
            "by_source": {},
            "source_fetches": {},
            "avg_load_time_ms_by_source": {},
        }

    def collect_entity(self, entity: dict) -> list[dict]:
        entity_name = entity["name"]
        results = []
        seen = set()
        if self.fetcher is None:
            self.fetcher = SmartFetcher()

        targets = [
            (f"https://www.google.com/search?q={quote_plus(entity_name + ' MFD software India')}&hl=en",
             "google", "body", 1.5, parse_google_results),
            (f"https://old.reddit.com/search?q={quote_plus(entity_name + ' mutual fund')}"
             f"&restrict_sr=false", "reddit", "div.search-result",
             1.5, parse_reddit_results),
            (f"https://www.reddit.com/search/?q={quote_plus(entity_name + ' MFD software')}"
             f"&sort=relevance", "new_reddit", "div[data-testid='search-results']",
             3.0, parse_new_reddit_results),
            (f"https://www.quora.com/search?q={quote_plus(entity_name + ' mutual fund software')}",
             "quora", "body", 2.5, parse_quora_results),
            (f"https://www.g2.com/search?query={quote_plus(entity_name)}",
             "g2", "body", 2.0, parse_g2_results),
            (f"https://www.capterra.com/search/?query={quote_plus(entity_name)}",
             "capterra", "body", 2.0, parse_capterra_results),
            (f"https://forum.valuepickr.com/search?q={quote_plus(entity_name)}",
             "valuepickr", "div.search-results", 2.0,
             parse_valuepickr_html_results),
            (f"https://www.moneycontrol.com/news/business/companies/?search={quote_plus(entity_name)}",
             "moneycontrol", "body", 2.5,
             parse_moneycontrol_results),
        ]

        for url, method, wait_for, extra_wait, parser in targets:
            time.sleep(random.uniform(3.0, 6.0))
            result = self.fetcher.fetch(
                url,
                source_type=method,
                wait_for=wait_for,
                extra_wait=extra_wait,
            )
            html = result["html"]
            fetch_method = result["method"]
            load_time_ms = result["load_time_ms"]

            source_stats = self.stats["source_fetches"].setdefault(
                method, {"content": 0, "blocked_or_empty": 0, "load_times": []}
            )
            if load_time_ms:
                source_stats["load_times"].append(load_time_ms)

            if not html:
                print(f"[Scraper] {entity_name}/{method}: blocked or empty")
                self.stats["blocked_or_empty"] += 1
                source_stats["blocked_or_empty"] += 1
                continue
            source_stats["content"] += 1

            parsed = parser(html, entity_name)
            for item in parsed:
                source_url = item.get("source_url", "")
                if not source_url or source_url in seen:
                    continue

                text = (item.get("raw_text", "") + " " + item.get("title", "")).lower()
                if any(s in text for s in NOISE_SIGNALS):
                    continue

                seen.add(source_url)
                self.stats["by_source"][method] = (
                    self.stats["by_source"].get(method, 0) + 1
                )
                results.append({
                    "entity": entity_name,
                    "source": "scraper",
                    "source_url": source_url,
                    "title": item.get("title", ""),
                    "raw_text": item["raw_text"],
                    "publication_name": item.get("publication_name", method),
                    "published_at": None,
                    "platform": detect_platform(source_url, "scraper"),
                    "scrape_method": item.get("scrape_method", method),
                    "fetch_method": fetch_method,
                    "page_load_time_ms": load_time_ms,
                })

        print(f"[Scraper] {entity_name}: {len(results)} results")
        return results

    def collect_all(self) -> list[dict]:
        from backend.sa.entities import ENTITIES
        all_results = []
        self.fetcher = SmartFetcher()
        try:
            for entity in ENTITIES:
                all_results.extend(self.collect_entity(entity))
        finally:
            self.fetcher.close()

        for source, data in self.stats["source_fetches"].items():
            load_times = data.get("load_times") or []
            if load_times:
                self.stats["avg_load_time_ms_by_source"][source] = round(
                    sum(load_times) / len(load_times)
                )
        return all_results
