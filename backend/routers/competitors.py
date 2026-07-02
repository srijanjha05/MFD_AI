from fastapi import APIRouter, HTTPException, Request

from backend.competitor.watchlist import CompetitorWatchlist
from backend.db.supabase_client import get_supabase

router = APIRouter()
_watchlist = CompetitorWatchlist()


@router.get("/competitors/all-developments")
def get_all_developments(
    limit: int = 100,
    development_type: str | None = None,
    min_score: int | None = None,
):
    supabase = get_supabase()

    competitors = supabase.table("competitor_records").select("id,competitor_name").execute().data
    names_by_id = {c["id"]: c["competitor_name"] for c in competitors}

    query = supabase.table("competitor_developments").select("*").order("relevance_score", desc=True).limit(limit)
    if development_type:
        query = query.eq("development_type", development_type)
    if min_score is not None:
        query = query.gte("relevance_score", min_score)

    developments = query.execute().data
    for development in developments:
        development["competitor_name"] = names_by_id.get(development["competitor_id"], "Unknown")

    return developments


@router.get("/competitors/digest/latest")
def get_latest_digest():
    supabase = get_supabase()

    rows = (
        supabase.table("digest_records")
        .select("*")
        .eq("digest_type", "competitor_weekly")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
        .data
    )
    if not rows:
        return {
            "digest": None,
            "message": "No digest generated yet — run POST /jobs/run/weekly_intelligence_digest to generate one",
        }

    return rows[0]


@router.get("/competitors/digest/history")
def get_digest_history():
    supabase = get_supabase()

    return (
        supabase.table("digest_records")
        .select("*")
        .order("created_at", desc=True)
        .execute()
        .data
    )


@router.get("/competitors")
def list_competitors():
    competitors = _watchlist.get_all()

    for competitor in competitors:
        developments = _watchlist.get_developments(competitor["id"], limit=1000)
        competitor["development_count"] = len(developments)
        competitor["latest_development"] = developments[0] if developments else None

    return competitors


@router.get("/competitors/{competitor_id}")
def get_competitor(competitor_id: str):
    competitor = _watchlist.get_by_id(competitor_id)
    if not competitor:
        raise HTTPException(status_code=404, detail=f"Competitor '{competitor_id}' not found")
    return competitor


@router.get("/competitors/{competitor_id}/developments")
def get_competitor_developments(
    competitor_id: str,
    development_type: str | None = None,
    limit: int = 20,
):
    return _watchlist.get_developments(competitor_id, development_type=development_type, limit=limit)


@router.post("/competitors")
async def create_competitor(request: Request):
    body = await request.json()

    required = ["competitor_name", "category", "tracked_channels"]
    missing = [f for f in required if not body.get(f)]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required fields: {', '.join(missing)}")

    return _watchlist.add_competitor(
        competitor_name=body["competitor_name"],
        category=body["category"],
        tracked_channels=body["tracked_channels"],
        last_known_feature_set=body.get("last_known_feature_set"),
        pricing_notes=body.get("pricing_notes"),
        price_min=body.get("price_min"),
        price_max=body.get("price_max"),
        pricing_model=body.get("pricing_model"),
        pricing_period=body.get("pricing_period"),
    )


@router.delete("/competitors/{competitor_id}")
def delete_competitor(competitor_id: str):
    competitor = _watchlist.get_by_id(competitor_id)
    if not competitor:
        raise HTTPException(status_code=404, detail=f"Competitor '{competitor_id}' not found")

    _watchlist.remove_competitor(competitor_id)
    return {"deleted": True, "competitor_name": competitor["competitor_name"]}


@router.post("/competitors/{competitor_id}/developments")
async def create_competitor_development(competitor_id: str, request: Request):
    competitor = _watchlist.get_by_id(competitor_id)
    if not competitor:
        raise HTTPException(status_code=404, detail=f"Competitor '{competitor_id}' not found")

    body = await request.json()
    if not body.get("development_type") or not body.get("summary"):
        raise HTTPException(status_code=400, detail="'development_type' and 'summary' are required")

    return _watchlist.add_development(
        competitor_id=competitor_id,
        development_type=body["development_type"],
        summary=body["summary"],
        source_url=body.get("source_url"),
        detected_date=body.get("detected_date"),
        mentioned_amount=body.get("mentioned_amount"),
        mentioned_amount_unit=body.get("mentioned_amount_unit"),
        funding_round=body.get("funding_round"),
        pricing_period=body.get("pricing_period"),
    )
