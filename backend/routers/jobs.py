from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from backend.alerts.engagement_scanner import EngagementScanner
from backend.alerts.trigger_scanner import TriggerScanner
from backend.scheduler import (
    competitor_scan_job,
    daily_engagement_scan,
    weekly_digest_job,
    weekly_intelligence_digest,
)

router = APIRouter()

JOBS = {
    "daily_engagement_scan": daily_engagement_scan,
    "weekly_digest_job": weekly_digest_job,
    "competitor_scan_job": competitor_scan_job,
    "weekly_intelligence_digest": weekly_intelligence_digest,
}


@router.post("/jobs/run/{job_name}")
def run_job(job_name: str):
    job_fn = JOBS.get(job_name)

    if job_fn is None:
        raise HTTPException(
            status_code=404,
            detail=f"Job '{job_name}' not found. Valid jobs: {', '.join(JOBS.keys())}",
        )

    job_fn()

    return {
        "job": job_name,
        "status": "completed",
        "ran_at": datetime.now(timezone.utc).isoformat(),
        "message": "Job completed. Check server logs for details.",
    }


@router.get("/jobs/engagement/preview")
def preview_engagement():
    scanner = EngagementScanner()
    events = scanner.scan()
    return {
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "total_events": len(events),
        "events": [
            {
                "mfd_name": e.mfd_name,
                "trigger_type": e.trigger_type,
                "priority": e.priority,
                "relevant_data": e.relevant_data,
            }
            for e in events
        ],
    }


@router.get("/jobs/triggers/preview")
def preview_triggers():
    # NOTE: This endpoint is broken until Day 7-8 rebuild TriggerScanner as
    # EngagementScanner pointing at the new mfd_accounts/usage_records tables.
    scanner = TriggerScanner()
    triggers = scanner.scan()

    return {
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "total_triggers": len(triggers),
        "triggers": [
            {
                "client_name": t.client_name,
                "trigger_type": t.trigger_type,
                "priority": t.priority,
                "relevant_data": t.relevant_data,
            }
            for t in triggers
        ],
    }
