from collections import Counter

from fastapi import APIRouter, Query
from backend.sa.db.client import get_supabase
from backend.sa.entities import ENTITY_NAMES
from backend.sa.pipeline.scraper_runner import ScraperRunner

router = APIRouter()


@router.post("/run")
def run_scrape():
    """
    Triggers the second collection method: scrapes Reddit + Quora for all
    6 entities, dedupes, classifies, and stores under source='scraper' in
    the same sc_raw_mentions/sc_sentiment_records tables used by the
    existing Serper/NewsAPI pipeline. Additive only — does not touch
    existing collection runs or data.
    """
    result = ScraperRunner().run()
    return {"status": "completed", "result": result}


@router.get("/compare")
def compare_sources():
    """
    Compares sentiment from the existing API collection (Serper+NewsAPI)
    against the new scraper collection (Reddit+Quora) for each entity,
    all-time (not just this week) since scraped volume is still small.
    Shows whether the two collection methods agree on overall sentiment.
    """
    supabase = get_supabase()
    comparison = []

    for entity_name in ENTITY_NAMES:
        row = {"entity": entity_name}

        for label, sources in [("api", ["serper", "newsapi"]), ("scraper", ["scraper"])]:
            res = supabase.table("sc_sentiment_records") \
                .select("sentiment") \
                .eq("entity", entity_name) \
                .in_("source", sources) \
                .execute()
            records = res.data or []
            total = len(records)
            counts = Counter(r["sentiment"] for r in records)

            row[label] = {
                "total": total,
                "positive_pct": round(counts["positive"] / total * 100, 1) if total else 0,
                "negative_pct": round(counts["negative"] / total * 100, 1) if total else 0,
                "neutral_pct": round(counts["neutral"] / total * 100, 1) if total else 0,
                "mixed_pct": round(counts["mixed"] / total * 100, 1) if total else 0,
            }

        def dominant(bucket):
            if bucket["total"] == 0:
                return "no_data"
            return max(
                ["positive", "negative", "neutral", "mixed"],
                key=lambda s: bucket.get(f"{s}_pct", 0)
            )

        api_dom = dominant(row["api"])
        scraper_dom = dominant(row["scraper"])
        row["api_dominant_sentiment"] = api_dom
        row["scraper_dominant_sentiment"] = scraper_dom
        row["methods_agree"] = (
            api_dom == scraper_dom and api_dom != "no_data"
        )

        comparison.append(row)

    return {"comparison": comparison}


@router.get("/mentions")
def scraper_mentions(
    entity: str = Query(None),
    sentiment: str = Query(None),
    platform: str = Query(None),
    hide_domain: str = Query(None),
    hide_first_party: bool = Query(False),
    limit: int = Query(100, le=100),
    offset: int = Query(0),
):
    """
    Scraper-only mentions endpoint. Adds scrape_method/fetch_method metadata
    from sc_raw_mentions without changing the main sentiment API contract.
    """
    from backend.sa.first_party import is_first_party

    supabase = get_supabase()
    q = supabase.table("sc_sentiment_records") \
        .select("*") \
        .eq("source", "scraper") \
        .order("classified_at", desc=True)

    if entity:
        q = q.eq("entity", entity)
    if sentiment:
        q = q.eq("sentiment", sentiment)
    if platform:
        q = q.eq("platform", platform)

    res = q.execute()
    records = res.data or []

    raw_ids = [r["raw_mention_id"] for r in records if r.get("raw_mention_id")]
    raw_by_id = {}
    if raw_ids:
        raw_res = supabase.table("sc_raw_mentions") \
            .select("id,source_url,collected_at,scrape_method,fetch_method,page_load_time_ms") \
            .in_("id", raw_ids) \
            .execute()
        raw_by_id = {r["id"]: r for r in (raw_res.data or [])}

    for r in records:
        raw = raw_by_id.get(r.get("raw_mention_id"), {})
        r["source_url"] = raw.get("source_url")
        r["collected_at"] = raw.get("collected_at")
        r["scrape_method"] = raw.get("scrape_method")
        r["fetch_method"] = raw.get("fetch_method")
        r["page_load_time_ms"] = raw.get("page_load_time_ms")
        r["is_first_party"] = is_first_party(r["source_url"], r.get("entity"))

    if hide_domain:
        needle = hide_domain.lower().strip()
        records = [
            r for r in records
            if needle not in (r.get("source_url") or "").lower()
        ]
    if hide_first_party:
        records = [r for r in records if not r["is_first_party"]]

    records = records[offset:offset + limit]
    return {"mentions": records, "count": len(records)}
