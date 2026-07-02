import os
from datetime import datetime, date, timedelta, timezone
from collections import Counter
from dotenv import load_dotenv

load_dotenv()

from backend.sa.db.client import get_supabase
from backend.sa.collectors.serper import SerperCollector
from backend.sa.collectors.newsapi import NewsAPICollector
from backend.sa.collectors.app_reviews import AppReviewsCollector
from backend.sa.collectors.news_collector import NewsCollector
from backend.sa.collectors.rss_collector import RSSCollector
from backend.sa.collectors.website_collector import WebsiteCollector
from backend.sa.pipeline.dedup import Deduplicator
from backend.sa.pipeline.classifier import GeminiClassifier
from backend.sa.entities import ENTITY_NAMES


class Runner:

    def run(self) -> dict:
        """
        Full pipeline for all 5 entities:
        collect -> deduplicate -> store raw -> classify -> store classified -> summarise
        """
        supabase = get_supabase()
        started_at = datetime.now(timezone.utc)

        summary = {
            "total_collected": 0,
            "new_after_dedup": 0,
            "classified": 0,
            "irrelevant_skipped": 0,
            "collection_diagnostics": {},
            "dedup_diagnostics": {},
            "classification_diagnostics": {},
            "errors": 0,
            "entities_processed": {name: 0 for name in ENTITY_NAMES}
        }

        run_res = supabase.table("sc_collection_runs").insert({
            "started_at": started_at.isoformat(),
            "status": "running"
        }).execute()
        run_id = run_res.data[0]["id"] if run_res.data else None

        try:
            print("[Runner] Collecting from Serper...")
            serper_collector = SerperCollector()
            serper_mentions = serper_collector.collect_all()

            print("[Runner] Collecting from NewsAPI...")
            newsapi_collector = NewsAPICollector()
            newsapi_mentions = newsapi_collector.collect_all()

            print("[Runner] Collecting app store reviews...")
            app_reviews_collector = AppReviewsCollector()
            app_review_mentions = app_reviews_collector.collect_all()

            print("[Runner] Collecting news & product updates...")
            news_collector = NewsCollector()
            news_mentions = news_collector.collect_all()

            print("[Runner] Collecting RSS feeds...")
            rss_collector = RSSCollector()
            rss_mentions = rss_collector.collect_all()

            print("[Runner] Scraping company websites...")
            website_collector = WebsiteCollector()
            website_mentions = website_collector.collect_all()

            all_mentions = (serper_mentions + newsapi_mentions + app_review_mentions
                            + news_mentions + rss_mentions + website_mentions)
            summary["total_collected"] = len(all_mentions)
            summary["collection_diagnostics"] = {
                "serper": serper_collector.diagnostics(),
                "newsapi": newsapi_collector.diagnostics(),
                "app_reviews": app_reviews_collector.diagnostics(),
                "news": news_collector.diagnostics(),
                "rss": rss_collector.diagnostics(),
                "website": website_collector.diagnostics(),
            }
            print(f"[Runner] Total collected: {len(all_mentions)}")

            if not all_mentions:
                self._finish(supabase, run_id, summary, started_at, "completed")
                return summary

            deduplicator = Deduplicator()
            new = deduplicator.filter_new(all_mentions)
            summary["dedup_diagnostics"] = deduplicator.diagnostics()
            summary["new_after_dedup"] = len(new)

            if not new:
                print("[Runner] No new mentions after dedup")
                self._finish(supabase, run_id, summary, started_at, "completed")
                return summary

            print(f"[Runner] Storing {len(new)} raw mentions...")
            raw_ids = {}

            for m in new:
                try:
                    res = supabase.table("sc_raw_mentions").insert({
                        "entity": m["entity"],
                        "source": m["source"],
                        "source_url": m["source_url"],
                        "title": m.get("title"),
                        "raw_text": m["raw_text"],
                        "publication_name": m.get("publication_name"),
                        "published_at": m.get("published_at"),
                        "platform": m.get("platform"),
                        "is_classified": False
                    }).execute()
                    if res.data:
                        raw_ids[m["source_url"]] = res.data[0]["id"]
                except Exception as e:
                    if "unique" not in str(e).lower():
                        summary["errors"] += 1
                        print(f"[Runner] Insert raw error: {e}")

            to_classify = [m for m in new if m["source_url"] in raw_ids]

            if not to_classify:
                self._finish(supabase, run_id, summary, started_at, "completed")
                return summary

            print(f"[Runner] Classifying {len(to_classify)} mentions...")
            classifier = GeminiClassifier()
            pairs = classifier.classify_batch(to_classify)
            summary["classification_diagnostics"] = classifier.diagnostics()

            for mention, classification in pairs:
                raw_id = raw_ids.get(mention["source_url"])
                if not raw_id:
                    continue

                if not classification.get("relevant", True):
                    summary["irrelevant_skipped"] += 1
                    print(f"[Runner] Skipping irrelevant match for "
                          f"{mention['entity']}: {mention.get('title', '')[:60]}")
                    supabase.table("sc_raw_mentions").update(
                        {"is_classified": True}
                    ).eq("id", raw_id).execute()
                    continue

                try:
                    supabase.table("sc_sentiment_records").insert({
                        "raw_mention_id": raw_id,
                        "entity": mention["entity"],
                        "source": mention["source"],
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
                    print(f"[Runner] Classification insert error: {e}")

            print("[Runner] Recomputing weekly summaries...")
            try:
                self.recompute_all_summaries(supabase)
            except Exception as e:
                print(f"[Runner] Summary error (non-fatal): {e}")

            self._finish(supabase, run_id, summary, started_at, "completed")
            print(f"[Runner] Complete: {summary}")
            return summary

        except Exception as e:
            print(f"[Runner] Fatal error: {e}")
            summary["errors"] += 1
            self._finish(supabase, run_id, summary, started_at, "failed")
            return summary

    def recompute_all_summaries(self, supabase=None) -> list[dict]:
        """Recomputes weekly summary for every entity."""
        if supabase is None:
            supabase = get_supabase()
        results = []
        for entity_name in ENTITY_NAMES:
            try:
                result = self.recompute_summary_for_entity(entity_name, supabase)
                if result:
                    results.append(result)
            except Exception as e:
                print(f"[Runner] Summary failed for {entity_name}: {e}")
        return results

    def recompute_summary_for_entity(self, entity_name: str,
                                      supabase=None) -> dict:
        """Recomputes weekly summary for one entity."""
        if supabase is None:
            supabase = get_supabase()

        today = date.today()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)

        res = supabase.table("sc_sentiment_records") \
            .select("*") \
            .eq("entity", entity_name) \
            .gte("classified_at", week_start.isoformat()) \
            .execute()

        records = res.data or []

        if not records:
            print(f"[Runner] No records for {entity_name} this week")
            return {}

        total = len(records)
        counts = Counter(r["sentiment"] for r in records)
        aspects = Counter(r.get("aspect", "general") for r in records)
        phrases = Counter(
            r.get("key_phrase", "").strip()
            for r in records if r.get("key_phrase", "").strip()
        )
        sources = Counter(r.get("source", "") for r in records)

        top_aspects = [{"aspect": a, "count": c}
                       for a, c in aspects.most_common(3)]
        top_phrases = [{"phrase": p, "count": c}
                       for p, c in phrases.most_common(5)]

        narrative = self._narrative(
            entity_name, total,
            counts["positive"], counts["negative"],
            [i["phrase"] for i in top_phrases[:3]],
            week_start.strftime("%d %b"), week_end.strftime("%d %b %Y")
        )

        data = {
            "entity": entity_name,
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "total_mentions": total,
            "positive_count": counts["positive"],
            "negative_count": counts["negative"],
            "neutral_count": counts["neutral"],
            "mixed_count": counts["mixed"],
            "positive_pct": round(counts["positive"] / total * 100, 2),
            "negative_pct": round(counts["negative"] / total * 100, 2),
            "neutral_pct": round(counts["neutral"] / total * 100, 2),
            "mixed_pct": round(counts["mixed"] / total * 100, 2),
            "top_aspects": top_aspects,
            "top_key_phrases": top_phrases,
            "sources_breakdown": dict(sources),
            "ai_narrative": narrative,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }

        supabase.table("sc_weekly_summaries").upsert(
            data, on_conflict="entity,week_start"
        ).execute()

        print(f"[Runner] Summary for {entity_name}: "
              f"{total} mentions, {round(counts['positive'] / total * 100)}% positive")
        return data

    def _narrative(self, entity, total, pos, neg,
                    phrases, week_start, week_end) -> str:
        """2-sentence AI narrative via Groq. Falls back to template on error."""
        try:
            import requests
            key = os.environ.get("GROQ_API_KEY")

            phrase_text = (", ".join(f'"{p}"' for p in phrases)
                           if phrases else "no recurring phrases")
            pos_pct = round(pos / total * 100) if total else 0
            neg_pct = round(neg / total * 100) if total else 0

            prompt = f"""Write exactly 2 sentences summarising online sentiment for {entity} during {week_start}-{week_end}.

Data (use only these numbers, do not invent):
- Total mentions: {total}
- Positive: {pos_pct}%
- Negative: {neg_pct}%
- Most discussed phrases: {phrase_text}

Internal audience. Neutral, factual tone. No recommendations. Exactly 2 sentences."""

            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "max_tokens": 100
                },
                timeout=20
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()

        except Exception as e:
            print(f"[Runner] Narrative error for {entity}: {e}")
            pos_pct = round(pos / total * 100) if total else 0
            neg_pct = round(neg / total * 100) if total else 0
            return (f"{entity} received {total} online mentions "
                    f"this week ({week_start}-{week_end}). "
                    f"Sentiment was {pos_pct}% positive "
                    f"and {neg_pct}% negative.")

    def _finish(self, supabase, run_id, summary, started_at, status):
        if not run_id:
            return
        try:
            completed_at = datetime.now(timezone.utc)
            supabase.table("sc_collection_runs").update({
                "completed_at": completed_at.isoformat(),
                "status": status,
                "entities_processed": summary.get("entities_processed", {}),
                "total_collected": summary.get("total_collected", 0),
                "new_after_dedup": summary.get("new_after_dedup", 0),
                "classified": summary.get("classified", 0),
                "errors": summary.get("errors", 0),
                "duration_seconds": round(
                    (completed_at - started_at).total_seconds(), 2
                )
            }).eq("id", run_id).execute()
        except Exception as e:
            print(f"[Runner] Run log update failed: {e}")
