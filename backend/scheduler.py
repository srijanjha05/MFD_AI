import logging
import os
import time
from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from backend.alerts.content_generator import AlertContentGenerator
from backend.alerts.engagement_scanner import EngagementScanner
from backend.brand.company_post_feed import CompanyPostFeed
from backend.brand.follow_prompt_generator import FollowPromptGenerator
from backend.brand.similar_content_generator import SimilarContentGenerator
from backend.db.supabase_client import get_supabase
from backend.lifecycle.mfd_nudges import MFDLifecycleManager

logger = logging.getLogger(__name__)

# The 6.5s gap was calibrated for Gemini's free-tier 10 requests/minute cap —
# Groq's free tier is far more generous, so skip the artificial throttle there.
THROTTLE_SECONDS = 6.5 if os.environ.get("LLM_PROVIDER", "gemini") == "gemini" else 1.5

scheduler = BackgroundScheduler(timezone="UTC")


REENGAGEMENT_TRIGGER_TYPES = {"LOGIN_DORMANT_7", "LOGIN_DORMANT_14", "LOGIN_DORMANT_28"}


def daily_engagement_scan():
    print(f"[daily_engagement_scan] Started at {datetime.now().isoformat()}")
    scanner = EngagementScanner()
    all_events = scanner.scan()
    print(f"[daily_engagement_scan] Found {len(all_events)} events")
    for event in all_events:
        extra = ""
        if event.trigger_type == "PAYMENT_RISK":
            extra = f" (renewal in {event.relevant_data.get('days_until_renewal')} days)"
        elif event.trigger_type == "USING_NOT_PAYING":
            extra = f" (logins={event.relevant_data.get('login_count_7d')}, ai_uses={event.relevant_data.get('ai_usage_count_7d')})"
        print(f"  → {event.trigger_type} for {event.mfd_name} (RM: {event.rm_name}, priority {event.priority}){extra}")

    supabase = get_supabase()
    lifecycle = MFDLifecycleManager()

    # Dedup guard for every other trigger type — PAYMENT_RISK,
    # TRANSACTION_DORMANT_*, FEATURE_ADOPTION_GAP, USING_NOT_PAYING had no
    # guard at all before this: every scheduler run re-queued a fresh
    # duplicate for an account that still had one pending, since the
    # underlying condition (e.g. payment still failed) doesn't go away on
    # its own. Fetched once up front (not per-event) to avoid an N+1 query.
    existing_pending = (
        supabase.table("alert_records")
        .select("mfd_account_id,type")
        .eq("status", "pending_approval")
        .execute()
        .data
    )
    pending_pairs = {(r["mfd_account_id"], r["type"]) for r in existing_pending}

    # Dedup guard — don't generate a fresh reengagement draft for an MFD that
    # already has one pending or recently dispatched.
    events_to_process = []
    skipped_reengagement = 0
    skipped_duplicate = 0
    for event in all_events:
        if event.trigger_type in REENGAGEMENT_TRIGGER_TYPES:
            if lifecycle.already_has_recent_reengagement_alert(event.mfd_account_id):
                skipped_reengagement += 1
                continue
            events_to_process.append(event)
            continue

        entry = AlertContentGenerator.TEMPLATE_MAP.get(event.trigger_type)
        if entry and (event.mfd_account_id, entry["template"]) in pending_pairs:
            skipped_duplicate += 1
            continue
        events_to_process.append(event)

    generator = AlertContentGenerator()
    created = 0
    blocked = 0
    errored = 0

    # Gemini free tier caps at 10 requests/minute — throttle to stay under it
    # rather than burst through quota and error out on most events.
    for i, event in enumerate(events_to_process):
        if i > 0:
            time.sleep(THROTTLE_SECONDS)
        try:
            draft = generator.generate(event)
        except RuntimeError as e:
            print(f"[daily_engagement_scan] ERROR generating content for "
                  f"{event.trigger_type} ({event.mfd_name}): {e}")
            errored += 1
            continue
        if draft is None:
            continue
        if draft.blocked:
            print(f"[daily_engagement_scan] BLOCKED ({draft.compliance_result.badge}): "
                  f"{event.trigger_type} for {event.mfd_name} — {draft.compliance_result.reasons}")
            blocked += 1
            continue

        mfd_account = (
            supabase.table("mfd_accounts")
            .select("preferred_channel")
            .eq("id", event.mfd_account_id)
            .limit(1)
            .execute()
            .data
        )
        preferred_channel = mfd_account[0]["preferred_channel"] if mfd_account else None

        entry = AlertContentGenerator.TEMPLATE_MAP[event.trigger_type]

        supabase.table("alert_records").insert({
            "rm_id": event.rm_id,
            "mfd_account_id": event.mfd_account_id,
            "type": entry["template"],
            "channel": preferred_channel,
            "content": draft.final_content,
            "compliance_badge": draft.compliance_result.badge,
            "status": "pending_approval",
            "priority": event.priority,
            "purpose": entry["purpose"],
            "requires_customisation": event.trigger_type == "LOGIN_DORMANT_28",
            # The real numbers (days_since_login, login_count_7d, etc.) that
            # fired this trigger — see migration 018. Without this, the only
            # record of why an alert exists is the AI-written prose.
            "trigger_metrics": event.relevant_data,
        }).execute()
        created += 1
        print(f"[daily_engagement_scan] Queued ({draft.compliance_result.badge}): "
              f"{event.trigger_type} for {event.mfd_name}")

    print(f"[daily_engagement_scan] Completed. Created: {created}, Blocked: {blocked}, Errored: {errored}")
    print(f"[daily_engagement_scan] Reengagement: {skipped_reengagement} skipped (already alerted)")
    print(f"[daily_engagement_scan] Duplicates: {skipped_duplicate} skipped (already pending)")

    onboarding_count = lifecycle.run_onboarding_checks()
    renewal_count = lifecycle.run_renewal_checks()
    print(f"[daily_engagement_scan] Lifecycle: {onboarding_count} onboarding nudges, {renewal_count} renewal alerts queued")

    # Brand amplification: process any unprocessed company posts
    feed = CompanyPostFeed()
    unprocessed = feed.get_unprocessed()
    if unprocessed:
        follow_gen = FollowPromptGenerator()
        similar_gen = SimilarContentGenerator()
        for post in unprocessed:
            follow_result = follow_gen.run(post=post)
            similar_result = similar_gen.run(post=post)
            print(f"[daily_engagement_scan] Follow-prompts: {follow_result['drafted']} drafted, "
                  f"{follow_result['skipped_already_following']} skipped")
            print(f"[daily_engagement_scan] Similar-content: {similar_result['drafted']} drafted, "
                  f"{similar_result['blocked']} blocked")
    else:
        print("[daily_engagement_scan] Brand amplification: no new company posts to process")


def weekly_digest_job():
    """
    Runs every Monday at 7am IST (01:30 UTC).
    Will generate the per-MFD weekly_digest content (template built Day 3)
    for every active MFD account, queued for RM approval.
    STUBBED today: logs 'Weekly digest generation not yet wired — stub only' until a later prompt.
    """
    logger.info("[weekly_digest_job] Started at %s", datetime.now(timezone.utc).isoformat())
    logger.info("[weekly_digest_job] Weekly digest generation not yet wired — stub only")
    logger.info("[weekly_digest_job] Completed.")


def competitor_scan_job():
    """
    Runs daily at 8am IST (02:30 UTC).
    Will scan the competitor_watchlist from settings and check for
    new competitor_developments (built Day 17-18).
    STUBBED today: logs 'Competitor scanning not yet built — stub only' until Day 17.
    """
    logger.info("[competitor_scan_job] Started at %s", datetime.now(timezone.utc).isoformat())
    logger.info("[competitor_scan_job] Competitor scanning not yet built — stub only")
    logger.info("[competitor_scan_job] Completed.")


def weekly_intelligence_digest():
    """
    Runs every Monday at 9am IST (03:30 UTC).
    Scores all competitor_developments and compiles the top-10 competitor
    weekly digest (built Day 18), then generates the per-RM Platform
    Intelligence Digest — top AI search queries and feature adoption shifts
    (built Day 20).
    """
    print(f"[weekly_intelligence_digest] Started at {datetime.now(timezone.utc).isoformat()}")
    from backend.competitor.digest_generator import CompetitorDigestGenerator

    comp_generator = CompetitorDigestGenerator()
    comp_digest = comp_generator.generate_weekly_digest()
    print(f"[weekly_intelligence_digest] Competitor digest: "
          f"{len(comp_digest['content']['top_developments'])} developments")

    from backend.digest.platform_intelligence import PlatformIntelligenceDigest

    platform_gen = PlatformIntelligenceDigest()
    results = platform_gen.run_for_all_rms()
    for r in results:
        print(f"[weekly_intelligence_digest] RM digest: {r['rm_name']} — "
              f"{r['query_count']} queries, "
              f"{len(r['adoption_shifts']['newly_adopted_ai'])} new AI adopters")

    print(f"[weekly_intelligence_digest] Completed. {len(results)} RM digests generated.")


def sa_daily_collection():
    print(f"[SA Scheduler] Starting daily collection...")
    from backend.sa.pipeline.runner import Runner
    from backend.sa.collectors.trends_collector import TrendsCollector

    Runner().run()

    try:
        TrendsCollector().collect_and_store()
    except Exception as e:
        print(f"[SA Scheduler] TrendsCollector phase failed: {e}")


def sa_weekly_summary():
    print(f"[SA Scheduler] Recomputing weekly summaries...")
    from backend.sa.pipeline.runner import Runner
    Runner().recompute_all_summaries()


def start_scheduler():
    scheduler.add_job(
        daily_engagement_scan,
        CronTrigger(hour=0, minute=30),
        id="daily_engagement_scan",
        name="daily_engagement_scan",
    )
    scheduler.add_job(
        weekly_digest_job,
        CronTrigger(day_of_week="mon", hour=1, minute=30),
        id="weekly_digest_job",
        name="weekly_digest_job",
    )
    scheduler.add_job(
        competitor_scan_job,
        CronTrigger(hour=2, minute=30),
        id="competitor_scan_job",
        name="competitor_scan_job",
    )
    scheduler.add_job(
        weekly_intelligence_digest,
        CronTrigger(day_of_week="mon", hour=3, minute=30),
        id="weekly_intelligence_digest",
        name="weekly_intelligence_digest",
    )

    # SA Competitive Intelligence — daily collection and weekly summary
    scheduler.add_job(
        sa_daily_collection,
        CronTrigger(hour=5, minute=0),
        id="sa_daily_collection",
        name="SA Daily Collection (all entities)",
    )
    scheduler.add_job(
        sa_weekly_summary,
        CronTrigger(day_of_week="mon", hour=5, minute=30),
        id="sa_weekly_summary",
        name="SA Weekly Summary Recompute",
    )

    scheduler.start()
    logger.info("Scheduler started")
    for job in scheduler.get_jobs():
        logger.info("Job '%s' scheduled: %s", job.id, job.trigger)


def shutdown_scheduler():
    scheduler.shutdown()
