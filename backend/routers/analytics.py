from fastapi import APIRouter, HTTPException, Request

from backend.analytics.alert_outcomes import AlertOutcomeTracker
from backend.analytics.follow_conversion import FollowConversionTracker
from backend.analytics.responsiveness import RMResponsivenessTracker

router = APIRouter()
_responsiveness = RMResponsivenessTracker()
_outcomes = AlertOutcomeTracker()
_conversions = FollowConversionTracker()


@router.get("/analytics/responsiveness")
def get_responsiveness():
    _responsiveness.compute_for_all_rms()
    return _responsiveness.get_all_stats()


@router.get("/analytics/responsiveness/{rm_id}")
def get_responsiveness_for_rm(rm_id: str):
    return _responsiveness.compute_for_rm(rm_id)


@router.get("/analytics/outcomes")
def get_outcome_stats():
    return _outcomes.get_outcome_stats()


@router.post("/analytics/outcomes/{alert_id}/mark")
async def mark_outcome(alert_id: str, request: Request):
    body = await request.json()
    outcome = body.get("outcome")
    if outcome not in ("successful", "unsuccessful"):
        raise HTTPException(status_code=400, detail="'outcome' must be 'successful' or 'unsuccessful'")

    try:
        return _outcomes.mark_outcome_manually(alert_id, outcome, body.get("notes"))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/analytics/outcomes/check")
def check_outcomes():
    return _outcomes.check_outcomes()


@router.get("/analytics/conversions")
def get_conversion_stats():
    return _conversions.get_conversion_stats()


@router.get("/analytics/conversions/recent")
def get_recent_conversions(limit: int = 10):
    return _conversions.get_recent_conversions(limit=limit)
