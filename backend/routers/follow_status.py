from fastapi import APIRouter, HTTPException, Request

from backend.analytics.follow_conversion import FollowConversionTracker
from backend.db.supabase_client import get_supabase

router = APIRouter()

VALID_PLATFORMS = {"linkedin", "instagram", "twitter", "youtube"}


@router.get("/follow-status/{mfd_account_id}")
def get_follow_status(mfd_account_id: str):
    supabase = get_supabase()

    rows = (
        supabase.table("follow_status")
        .select("*")
        .eq("mfd_account_id", mfd_account_id)
        .execute()
        .data
    )
    return rows


@router.patch("/follow-status/{mfd_account_id}/{platform}")
async def update_follow_status(mfd_account_id: str, platform: str, request: Request):
    if platform not in VALID_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"Invalid platform '{platform}'. Valid: {sorted(VALID_PLATFORMS)}")

    body = await request.json()
    if "is_following" not in body:
        raise HTTPException(status_code=400, detail="'is_following' is required")

    supabase = get_supabase()

    res = (
        supabase.table("follow_status")
        .update({"is_following": bool(body["is_following"])})
        .eq("mfd_account_id", mfd_account_id)
        .eq("platform", platform)
        .execute()
    )
    if not res.data:
        raise HTTPException(
            status_code=404,
            detail=f"No follow_status row for mfd_account_id='{mfd_account_id}' platform='{platform}'",
        )

    row = res.data[0]

    if body["is_following"]:
        row["converted"] = FollowConversionTracker().check_conversion(mfd_account_id, platform)

    return row
