from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request

from backend.channels.router import ChannelRouter
from backend.compliance.checker import ComplianceChecker
from backend.db.supabase_client import get_supabase

router = APIRouter()
_checker = ComplianceChecker()


@router.get("/alerts")
def list_alerts(
    rm_id: str | None = None,
    status: str | None = None,
    type: str | None = None,
    mfd_account_id: str | None = None,
):
    supabase = get_supabase()

    query = supabase.table("alert_records").select("*").order("created_at", desc=True)
    if rm_id:
        query = query.eq("rm_id", rm_id)
    if status:
        query = query.eq("status", status)
    if type:
        query = query.eq("type", type)
    if mfd_account_id:
        query = query.eq("mfd_account_id", mfd_account_id)

    alerts = query.execute().data

    mfd_account_ids = list({a["mfd_account_id"] for a in alerts})
    mfd_accounts_by_id = {}
    if mfd_account_ids:
        mfd_accounts = (
            supabase.table("mfd_accounts")
            .select("id,mfd_name")
            .in_("id", mfd_account_ids)
            .execute()
            .data
        )
        mfd_accounts_by_id = {m["id"]: m["mfd_name"] for m in mfd_accounts}

    for alert in alerts:
        alert["mfd_name"] = mfd_accounts_by_id.get(alert["mfd_account_id"])

    return alerts


@router.post("/alerts/manual")
async def create_manual_alert(request: Request):
    body = await request.json()
    mfd_account_id = body.get("mfd_account_id")
    content = body.get("content")
    channel = body.get("channel")

    if not mfd_account_id or not content or not channel:
        raise HTTPException(
            status_code=400,
            detail="'mfd_account_id', 'content', and 'channel' are all required",
        )

    supabase = get_supabase()

    mfd_account_res = supabase.table("mfd_accounts").select("*").eq("id", mfd_account_id).execute()
    if not mfd_account_res.data:
        raise HTTPException(status_code=404, detail=f"MFD account '{mfd_account_id}' not found")
    mfd_account = mfd_account_res.data[0]

    rm_res = supabase.table("rm_records").select("rm_name").eq("id", mfd_account["rm_id"]).execute()
    rm_name = rm_res.data[0]["rm_name"] if rm_res.data else "Your Compoundexpress RM"

    result = _checker.check(
        content,
        {"mfd_name": mfd_account["mfd_name"], "rm_name": rm_name},
        intended_mfd_name=mfd_account["mfd_name"],
    )
    if result.blocked:
        raise HTTPException(
            status_code=400,
            detail=f"Content failed compliance check: {result.reasons}",
        )

    row = supabase.table("alert_records").insert({
        "rm_id": mfd_account["rm_id"],
        "mfd_account_id": mfd_account_id,
        "type": "manual_outreach",
        "channel": channel,
        "content": result.final_content,
        "compliance_badge": result.badge,
        "status": "pending_approval",
        "priority": 2,
        "purpose": "mfd_facing",
    }).execute()

    return row.data[0]


@router.post("/alerts/{alert_id}/approve")
def approve_alert(alert_id: str):
    supabase = get_supabase()

    alert_res = supabase.table("alert_records").select("*").eq("id", alert_id).execute()
    if not alert_res.data:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")
    alert = alert_res.data[0]

    mfd_account_res = (
        supabase.table("mfd_accounts").select("*").eq("id", alert["mfd_account_id"]).execute()
    )
    if not mfd_account_res.data:
        raise HTTPException(status_code=404, detail=f"MFD account '{alert['mfd_account_id']}' not found")
    mfd_account = mfd_account_res.data[0]

    if alert["status"] == "dispatched":
        raise HTTPException(status_code=409, detail="Alert already dispatched")

    alert["approved_by"] = "demo_rm"
    dispatch_result = ChannelRouter().dispatch(alert, mfd_account)

    supabase.table("alert_records").update({
        "status": "dispatched",
        "approved_by": "demo_rm",
        "approved_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", alert_id).execute()

    return {"alert_id": alert_id, "dispatch_result": dispatch_result, "status": "dispatched"}


@router.patch("/alerts/{alert_id}")
async def edit_alert(alert_id: str, request: Request):
    body = await request.json()
    content = body.get("content")
    if not content:
        raise HTTPException(status_code=400, detail="'content' is required")

    supabase = get_supabase()

    alert_res = supabase.table("alert_records").select("*").eq("id", alert_id).execute()
    if not alert_res.data:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")
    alert = alert_res.data[0]

    if alert["status"] != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot edit alert with status '{alert['status']}' — only pending_approval alerts can be edited",
        )

    res = (
        supabase.table("alert_records")
        .update({"content": content})
        .eq("id", alert_id)
        .execute()
    )
    return res.data[0]


@router.post("/alerts/{alert_id}/reject")
def reject_alert(alert_id: str):
    supabase = get_supabase()

    res = supabase.table("alert_records").update({"status": "rejected"}).eq("id", alert_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail=f"Alert '{alert_id}' not found")

    return {"alert_id": alert_id, "status": "rejected"}
