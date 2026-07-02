import logging
from datetime import date, datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.ai.content_pipeline import ContentPipeline
from backend.alerts.trigger_scanner import TriggerEvent
from backend.db.supabase_client import get_supabase

logger = logging.getLogger(__name__)

router = APIRouter()

_pipeline = ContentPipeline()


class SIPBounceWebhook(BaseModel):
    folio_number: str
    event_type: str
    bounce_date: str
    sip_amount: float
    reason: str


@router.post("/webhooks/sip-bounce")
def sip_bounce_webhook(payload: SIPBounceWebhook):
    supabase = get_supabase()

    res = (
        supabase.table("portfolios")
        .select("*, clients(*, mfd_records(*))")
        .eq("folio_number", payload.folio_number)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail=f"No portfolio found for folio_number '{payload.folio_number}'")

    portfolio = res.data[0]
    client = portfolio["clients"]
    mfd = client["mfd_records"]

    # Update the portfolio with the bounced SIP details
    # sip_date is stored as the day-of-month (INTEGER), matching seed.py's convention.
    bounce_day = date.fromisoformat(payload.bounce_date).day

    supabase.table("portfolios").update({
        "sip_status": "bounced",
        "sip_amount": payload.sip_amount,
        "sip_date": bounce_day,
    }).eq("folio_number", payload.folio_number).execute()

    relevant_data = {
        "client_name": client["name"],
        "fund_name": portfolio["fund_name"],
        "sip_amount": payload.sip_amount,
        "sip_date": payload.bounce_date,
        "arn": mfd["arn"],
        "mfd_name": mfd["name"],
    }

    trigger = TriggerEvent(
        client_id=client["id"],
        client_name=client["name"],
        mfd_id=client["mfd_id"],
        trigger_type="SIP_BOUNCE",
        priority=1,
        relevant_data=relevant_data,
        detected_at=datetime.now(timezone.utc).isoformat(),
    )
    logger.info("[webhook] SIP_BOUNCE trigger created for %s (folio %s)", trigger.client_name, payload.folio_number)

    draft = _pipeline.generate("sip_bounce", relevant_data)

    campaign_created = False
    if not draft.blocked:
        supabase.table("campaigns").insert({
            "mfd_id": client["mfd_id"],
            "client_id": client["id"],
            "type": "sip_bounce",
            "channel": client["preferred_channel"],
            "content": draft.final_content,
            "compliance_badge": draft.compliance_result.badge,
            "status": "pending_approval",
        }).execute()
        campaign_created = True
    else:
        logger.warning(
            "[webhook] SIP_BOUNCE content blocked for %s: %s",
            trigger.client_name, draft.compliance_result.reasons,
        )

    return {
        "status": "processed",
        "folio_number": payload.folio_number,
        "campaign_created": campaign_created,
        "compliance_badge": draft.compliance_result.badge,
    }
