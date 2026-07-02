"""
RSS collector — targeted Indian MFD/fintech publications.
Each feed is fetched once; articles are filtered for entity mentions.
No API key required for any of these sources.
"""
import time
import requests
import feedparser
from datetime import datetime, timezone
from collections import defaultdict
from backend.sa.platform_utils import detect_platform

# High-value Indian MFD / fintech publications with RSS feeds
RSS_FEEDS = [
    ("cafemutual.com",          "https://cafemutual.com/rss/"),
    ("economictimes.com",       "https://economictimes.indiatimes.com/markets/mutual-funds/rssfeeds/0.cms"),
    ("livemint.com",            "https://www.livemint.com/rss/markets"),
    ("valueresearchonline.com", "https://www.valueresearchonline.com/rss/news.asp"),
    ("moneycontrol.com",        "https://www.moneycontrol.com/rss/marketreports.xml"),
    ("yourstory.com",           "https://yourstory.com/feed"),
    ("inc42.com",               "https://inc42.com/feed/"),
    ("financialexpress.com",    "https://www.financialexpress.com/market/mutual-fund/feed/"),
    ("businessstandard.com",    "https://www.business-standard.com/rss/markets-106.rss"),
    ("outlookmoney.com",        "https://www.outlookmoney.com/rss"),
]


class RSSCollector:

    def __init__(self):
        self.stats = defaultdict(lambda: {"matched": 0, "feeds_ok": 0, "feeds_failed": 0})
        self._feed_cache: dict[str, list] = {}   # url → parsed entries, fetched once

    def collect_all(self) -> list[dict]:
        from backend.sa.entities import ENTITIES

        # Pre-fetch all feeds once
        print("[RSS] Fetching feeds...")
        for pub_name, feed_url in RSS_FEEDS:
            if feed_url in self._feed_cache:
                continue
            try:
                r = requests.get(
                    feed_url, timeout=12,
                    headers={"User-Agent": "Mozilla/5.0"},
                    verify=False,
                )
                r.raise_for_status()
                parsed = feedparser.parse(r.content)
                self._feed_cache[feed_url] = parsed.entries or []
                ok = len(parsed.entries)
                print(f"[RSS] {pub_name}: {ok} entries")
            except Exception as e:
                self._feed_cache[feed_url] = []
                print(f"[RSS] {pub_name}: failed — {e}")
            time.sleep(0.4)

        results = []
        seen = set()
        for entity in ENTITIES:
            for item in self._match_entity(entity):
                if item["source_url"] not in seen:
                    seen.add(item["source_url"])
                    results.append(item)
                    self.stats[entity["name"]]["matched"] += 1

        print(f"[RSS] Total matched: {len(results)}")
        return results

    def diagnostics(self) -> dict:
        return dict(self.stats)

    # ------------------------------------------------------------------ #

    def _match_entity(self, entity: dict) -> list[dict]:
        name = entity["name"]
        aliases = [a.lower() for a in entity.get("aliases", [])]
        keywords = [name.lower()] + aliases + [
            kw.lower() for kw in entity.get("query_terms", [])
        ]

        results = []
        for pub_name, feed_url in RSS_FEEDS:
            for entry in self._feed_cache.get(feed_url, []):
                title = entry.get("title", "")
                summary = entry.get("summary", "") or entry.get("description", "")
                combined = (title + " " + summary).lower()

                if not any(kw in combined for kw in keywords):
                    continue

                link = entry.get("link", "")
                if not link:
                    continue

                raw_text = f"{title}. {summary}".strip()
                if len(raw_text.split()) < 6:
                    continue

                published_at = self._parse_date(entry)

                results.append({
                    "entity": name,
                    "source": "news",
                    "source_url": link,
                    "title": title,
                    "raw_text": raw_text,
                    "publication_name": pub_name,
                    "published_at": published_at,
                    "platform": detect_platform(link, "news"),
                    "content_type": "news",
                })

        return results

    def _parse_date(self, entry) -> str | None:
        for field in ("published_parsed", "updated_parsed"):
            t = entry.get(field)
            if t:
                try:
                    return datetime(*t[:6], tzinfo=timezone.utc).isoformat()
                except Exception:
                    pass
        for field in ("published", "updated"):
            s = entry.get(field)
            if s:
                try:
                    from dateutil import parser as dp
                    return dp.parse(s).isoformat()
                except Exception:
                    pass
        return None
