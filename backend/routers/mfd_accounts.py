from fastapi import APIRouter, HTTPException, Request

from backend.analytics.engagement_score import (
    compute_engagement_score,
    health_status,
    recommend_next_action,
)
from backend.db.supabase_client import get_supabase

router = APIRouter()


def _attach_usage(accounts: list[dict]) -> list[dict]:
    if not accounts:
        return accounts

    supabase = get_supabase()
    account_ids = [a["id"] for a in accounts]

    usage_res = (
        supabase.table("usage_records")
        .select("*")
        .in_("client_id", account_ids)
        .execute()
    )
    usage_map = {u["client_id"]: u for u in usage_res.data}

    for a in accounts:
        a["usage"] = usage_map.get(a["id"])

    return accounts


@router.post("/mfd-accounts")
async def create_mfd_account(request: Request):
    body = await request.json()

    required = ["mfd_name", "email", "mobile", "rm_id", "subscription_tier", "subscription_status", "preferred_channel"]
    missing = [f for f in required if not body.get(f)]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required fields: {', '.join(missing)}")

    supabase = get_supabase()

    account_row = {
        "mfd_name": body["mfd_name"],
        "email": body["email"],
        "mobile": body["mobile"],
        "rm_id": body["rm_id"],
        "subscription_tier": body["subscription_tier"],
        "subscription_status": body["subscription_status"],
        "preferred_channel": body["preferred_channel"],
    }
    if body.get("onboarding_started_at"):
        account_row["onboarding_started_at"] = body["onboarding_started_at"]

    account = supabase.table("mfd_accounts").insert(account_row).execute().data[0]

    supabase.table("usage_records").insert({
        "client_id": account["id"],
        "feature_used": "platform",
        "platform_module": "core",
        "login_count_7d": 0,
        "login_count_14d": 0,
        "login_count_28d": 0,
        "transaction_count_7d": 0,
        "ai_usage_count_7d": 0,
        "nft_usage_count_7d": 0,
        "has_used_ai_assistant": False,
        "has_used_nft_feature": False,
        "top_ai_search_queries": [],
    }).execute()

    return account


@router.get("/mfd-accounts")
def list_mfd_accounts(rm_id: str | None = None):
    supabase = get_supabase()

    query = supabase.table("mfd_accounts").select("*")
    if rm_id:
        query = query.eq("rm_id", rm_id)

    res = query.execute()
    return _attach_usage(res.data)


@router.get("/mfd-accounts/health-map")
def health_map(rm_id: str | None = None):
    supabase = get_supabase()

    query = supabase.table("mfd_accounts").select("*")
    if rm_id:
        query = query.eq("rm_id", rm_id)
    accounts = query.execute().data

    accounts = _attach_usage(accounts)

    for account in accounts:
        score = compute_engagement_score(account, account.get("usage"))
        account["engagement_score"] = score
        account["health_status"] = health_status(score)

    return accounts


@router.get("/mfd-accounts/{account_id}")
def get_mfd_account(account_id: str):
    supabase = get_supabase()

    res = (
        supabase.table("mfd_accounts")
        .select("*")
        .eq("id", account_id)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail="MFD account not found")

    account = res.data[0]

    usage_res = (
        supabase.table("usage_records")
        .select("*")
        .eq("client_id", account_id)
        .execute()
    )
    account["usage"] = usage_res.data[0] if usage_res.data else None

    rm_res = (
        supabase.table("rm_records")
        .select("rm_name")
        .eq("id", account["rm_id"])
        .execute()
    )
    account["rm_name"] = rm_res.data[0]["rm_name"] if rm_res.data else None

    score = compute_engagement_score(account, account.get("usage"))
    account["engagement_score"] = score
    account["health_status"] = health_status(score)
    account["next_action"] = recommend_next_action(account, account.get("usage"), score)

    return account
