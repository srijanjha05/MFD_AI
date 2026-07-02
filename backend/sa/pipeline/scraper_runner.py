from datetime import datetime, timezone

from backend.sa.db.client import get_supabase
from backend.sa.collectors.scraper import ScraperCollector
from backend.sa.pipeline.dedup import Deduplicator
from backend.sa.pipeline.classifier import GeminiClassifier
from backend.sa.pipeline.runner import Runner
from backend.sa.entities import ENTITY_NAMES


class ScraperRunner:
    """
    Second collection pipeline, additive to Runner (which handles
    Serper + NewsAPI). Same shape — collect, dedup, store raw, classify,
    store classified, recompute summaries — but driven by ScraperCollector
    (Reddit + Quora HTML scraping) and tagged source='scraper'.

    Shares Deduplicator, GeminiClassifier, and Runner.recompute_all_summaries
    with the existing pipeline rather than reimplementing them, so scraped
    mentions get folded into the same weekly summaries as API mentions.
    """

    def run(self) -> dict:
        supabase = get_supabase()
        started_at = datetime.now(timezone.utc)

        summary = {
            "total_scraped": 0,
            "new_after_dedup": 0,
            "classified": 0,
            "irrelevant_skipped": 0,
            "blocked_or_empty": 0,
            "by_source": {},
            "source_fetches": {},
            "avg_load_time_ms_by_source": {},
            "errors": 0,
            "entities_processed": {name: 0 for name in ENTITY_NAMES}
        }

        run_res = supabase.table("sc_collection_runs").insert({
            "started_at": started_at.isoformat(),
            "status": "running"
        }).execute()
        run_id = run_res.data[0]["id"] if run_res.data else None

        try:
            print("[ScraperRunner] Scraping with SmartFetcher...")
            collector = ScraperCollector()
            scraped = collector.collect_all()
            summary.update({
                "blocked_or_empty": collector.stats.get("blocked_or_empty", 0),
                "by_source": collector.stats.get("by_source", {}),
                "source_fetches": collector.stats.get("source_fetches", {}),
                "avg_load_time_ms_by_source": (
                    collector.stats.get("avg_load_time_ms_by_source", {})
                ),
            })
            summary["total_scraped"] = len(scraped)
            print(f"[ScraperRunner] Total scraped: {len(scraped)}")

            if not scraped:
                self._finish(supabase, run_id, summary, started_at, "completed")
                return summary

            new = Deduplicator().filter_new(scraped)
            summary["new_after_dedup"] = len(new)

            if not new:
                self._finish(supabase, run_id, summary, started_at, "completed")
                return summary

            print(f"[ScraperRunner] Storing {len(new)} raw mentions...")
            raw_ids = {}
            for m in new:
                try:
                    res = supabase.table("sc_raw_mentions").insert({
                        "entity": m["entity"],
                        "source": "scraper",
                        "source_url": m["source_url"],
                        "title": m.get("title"),
                        "raw_text": m["raw_text"],
                        "publication_name": m.get("publication_name"),
                        "published_at": m.get("published_at"),
                        "platform": m.get("platform"),
                        "scrape_method": m.get("scrape_method"),
                        "fetch_method": m.get("fetch_method", "selenium"),
                        "page_load_time_ms": m.get("page_load_time_ms", 0),
                        "is_classified": False
                    }).execute()
                    if res.data:
                        raw_ids[m["source_url"]] = res.data[0]["id"]
                except Exception as e:
                    if "unique" not in str(e).lower():
                        summary["errors"] += 1
                        print(f"[ScraperRunner] Insert raw error: {e}")

            to_classify = [m for m in new if m["source_url"] in raw_ids]
            if not to_classify:
                self._finish(supabase, run_id, summary, started_at, "completed")
                return summary

            print(f"[ScraperRunner] Classifying {len(to_classify)} mentions...")
            classifier = GeminiClassifier()
            pairs = classifier.classify_batch(to_classify)

            for mention, classification in pairs:
                raw_id = raw_ids.get(mention["source_url"])
                if not raw_id:
                    continue

                if not classification.get("relevant", True):
                    summary["irrelevant_skipped"] += 1
                    supabase.table("sc_raw_mentions").update(
                        {"is_classified": True}
                    ).eq("id", raw_id).execute()
                    continue

                try:
                    supabase.table("sc_sentiment_records").insert({
                        "raw_mention_id": raw_id,
                        "entity": mention["entity"],
                        "source": "scraper",
                        "title": mention.get("title"),
                        "raw_text": mention["raw_text"],
                        "publication_name": mention.get("publication_name"),
                        "published_at": mention.get("published_at"),
                        "platform": mention.get("platform"),
                        "sentiment": classification["sentiment"],
                        "aspect": classification.get("aspect", "general"),
                        "intensity": classification.get("intensity", "mild"),
                        "key_phrase": classification.get("key_phrase", ""),
                        "confidence": classification.get("confidence", "low"),
                        "relevance_score": classification.get("relevance_score", 0)
                    }).execute()

                    supabase.table("sc_raw_mentions").update(
                        {"is_classified": True}
                    ).eq("id", raw_id).execute()

                    summary["classified"] += 1
                    summary["entities_processed"][mention["entity"]] = \
                        summary["entities_processed"].get(mention["entity"], 0) + 1

                except Exception as e:
                    summary["errors"] += 1
                    print(f"[ScraperRunner] Classification insert error: {e}")

            print("[ScraperRunner] Recomputing weekly summaries...")
            try:
                Runner().recompute_all_summaries(supabase)
            except Exception as e:
                print(f"[ScraperRunner] Summary error (non-fatal): {e}")

            self._finish(supabase, run_id, summary, started_at, "completed")
            print(f"[ScraperRunner] Complete: {summary}")
            return summary

        except Exception as e:
            print(f"[ScraperRunner] Fatal error: {e}")
            summary["errors"] += 1
            self._finish(supabase, run_id, summary, started_at, "failed")
            return summary

    def _finish(self, supabase, run_id, summary, started_at, status):
        if not run_id:
            return
        try:
            completed_at = datetime.now(timezone.utc)
            supabase.table("sc_collection_runs").update({
                "completed_at": completed_at.isoformat(),
                "status": status,
                "entities_processed": summary.get("entities_processed", {}),
                "total_collected": summary.get("total_scraped", 0),
                "new_after_dedup": summary.get("new_after_dedup", 0),
                "classified": summary.get("classified", 0),
                "errors": summary.get("errors", 0),
                "duration_seconds": round(
                    (completed_at - started_at).total_seconds(), 2
                )
            }).eq("id", run_id).execute()
        except Exception as e:
            print(f"[ScraperRunner] Run log update failed: {e}")
