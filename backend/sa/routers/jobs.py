from fastapi import APIRouter, Query, HTTPException

router = APIRouter()


@router.post("/run/collect")
def run_collect():
    """
    Manually trigger full collection for all entities.

    Runs two phases back to back, independently fail-soft:
      1. Runner — Serper, NewsAPI, app reviews, news, RSS, own-site blog.
      2. TrendsCollector — Google Trends search-interest score per entity
         (not a mention source, stored separately in sc_trends_scores).

    NOTE: a Selenium/Playwright-based scraper phase (ScraperRunner —
    Reddit/Quora/G2/Capterra/Valuepickr/Moneycontrol) was wired in here
    2026-07-10 and then removed the same day — it returned 0 results
    (every site either blocked the plain-requests fallback or the browser
    dependencies weren't reliably available) and was deliberately not
    part of this pipeline before that. Don't re-add it without checking
    why it was left unwired in the first place.

    The response shape (result.total_collected/new_after_dedup/classified/
    errors) is unchanged so the existing frontend alert keeps working.
    """
    from backend.sa.pipeline.runner import Runner
    from backend.sa.collectors.trends_collector import TrendsCollector

    result = Runner().run()

    try:
        trends_result = TrendsCollector().collect_and_store()
    except Exception as e:
        print(f"[jobs] TrendsCollector phase failed: {e}")
        trends_result = {"entities_stored": 0, "errors": 1}

    result["errors"] = result.get("errors", 0) + trends_result.get("errors", 0)
    result["trends_result"] = trends_result

    return {"status": "completed", "result": result}


@router.post("/run/collect/{entity_name}")
def run_collect_entity(entity_name: str):
    """
    Collect for one specific entity only.
    Useful for testing or re-running a failed entity.
    """
    from backend.sa.entities import ENTITIES
    entity = next((e for e in ENTITIES if e["name"] == entity_name), None)
    if not entity:
        raise HTTPException(
            status_code=404,
            detail=f"Entity '{entity_name}' not found. "
                   f"Valid entities: {[e['name'] for e in ENTITIES]}"
        )

    from backend.sa.collectors.serper import SerperCollector
    from backend.sa.collectors.newsapi import NewsAPICollector
    from backend.sa.pipeline.dedup import Deduplicator

    serper_collector = SerperCollector()
    newsapi_collector = NewsAPICollector()
    serper = serper_collector.collect_entity(entity)
    newsapi = newsapi_collector.collect_entity(entity)
    all_mentions = serper + newsapi

    deduplicator = Deduplicator()
    new = deduplicator.filter_new(all_mentions)

    return {
        "entity": entity_name,
        "collected": len(all_mentions),
        "new_after_dedup": len(new),
        "collection_diagnostics": {
            "serper": serper_collector.diagnostics(),
            "newsapi": newsapi_collector.diagnostics(),
        },
        "dedup_diagnostics": deduplicator.diagnostics(),
        "message": f"Found {len(new)} new mentions. "
                   f"Run POST /api/jobs/run/collect to classify them."
    }


@router.post("/run/summarise")
def run_summarise():
    """Recompute weekly summaries for all entities."""
    from backend.sa.pipeline.runner import Runner
    results = Runner().recompute_all_summaries()
    return {"status": "completed", "entities_updated": len(results)}


@router.get("/status")
def status():
    from backend.sa.db.client import get_supabase
    supabase = get_supabase()
    res = supabase.table("sc_collection_runs") \
        .select("*") \
        .order("started_at", desc=True) \
        .limit(1) \
        .execute()
    return {"last_run": res.data[0] if res.data else None}
