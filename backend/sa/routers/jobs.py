from fastapi import APIRouter, Query, HTTPException

router = APIRouter()


@router.post("/run/collect")
def run_collect():
    """Manually trigger full collection for all 5 entities."""
    from backend.sa.pipeline.runner import Runner
    result = Runner().run()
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
