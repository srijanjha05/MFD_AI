from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request

from backend.db.supabase_client import get_supabase

router = APIRouter()

APPROVAL_NOTE = (
    "All MFD-facing content requires RM approval. "
    "No auto-approve exceptions exist in V2."
)

PATCHABLE_FIELDS = {
    "dormancy_threshold_days",
    "payment_risk_enabled",
    "transaction_dormancy_threshold_days",
    "feature_adoption_gap_days",
    "competitor_watchlist",
}


def _get_or_create(supabase) -> dict:
    rows = (
        supabase.table("settings")
        .select("*")
        .eq("settings_key", "platform_default")
        .execute()
        .data
    )
    if rows:
        return rows[0]
    return supabase.table("settings").insert({"settings_key": "platform_default"}).execute().data[0]


def _fmt(row: dict) -> dict:
    return {
        "dormancy_threshold_days": row.get("dormancy_threshold_days", [7, 14, 28]),
        "payment_risk_enabled": row.get("payment_risk_enabled", True),
        "transaction_dormancy_threshold_days": row.get("transaction_dormancy_threshold_days", [14, 30]),
        "feature_adoption_gap_days": row.get("feature_adoption_gap_days", 30),
        "competitor_watchlist": row.get("competitor_watchlist", []),
        "auto_approve_locked": row.get("auto_approve_locked", True),
        "approval_note": APPROVAL_NOTE,
    }


@router.get("/settings")
def get_settings():
    return _fmt(_get_or_create(get_supabase()))


@router.patch("/settings")
async def patch_settings(request: Request):
    body = await request.json()

    if "auto_approve_locked" in body:
        raise HTTPException(
            status_code=400,
            detail="auto_approve_locked cannot be modified. V2 requires 100% RM approval with no exceptions.",
        )

    updates = {k: v for k, v in body.items() if k in PATCHABLE_FIELDS}

    supabase = get_supabase()
    _get_or_create(supabase)  # ensure row exists

    if not updates:
        return _fmt(_get_or_create(supabase))

    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    res = (
        supabase.table("settings")
        .update(updates)
        .eq("settings_key", "platform_default")
        .execute()
    )
    return _fmt(res.data[0])
