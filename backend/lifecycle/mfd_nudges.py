import logging
import os
import time
from datetime import date, datetime, timedelta, timezone

from backend.ai.content_pipeline import ContentPipeline
from backend.db.supabase_client import get_supabase

logger = logging.getLogger(__name__)

PLATFORM_NAME = "Compoundexpress"

# See backend/scheduler.py — same reasoning, only Gemini needs the throttle.
THROTTLE_SECONDS = 6.5 if os.environ.get("LLM_PROVIDER", "gemini") == "gemini" else 1.5


class MFDLifecycleManager:
    ONBOARDING_SCHEDULE = {
        1: "onboarding_day1",
        7: "onboarding_day7",
        14: "onboarding_day14",
        30: "onboarding_day30",
    }
    ONBOARDING_STEP_FOR_DAY = {1: 1, 7: 2, 14: 3, 30: 4}

    RENEWAL_WINDOWS = [30, 14, 7]
    RENEWAL_TOLERANCE = 1

    def __init__(self):
        self.pipeline = ContentPipeline()
        self.supabase = get_supabase()

    REENGAGEMENT_TYPES = ["reengagement_7", "reengagement_14", "reengagement_28"]

    def already_has_recent_reengagement_alert(self, mfd_account_id: str) -> bool:
        """
        True if this MFD already has a reengagement alert that's either still
        pending_approval, or was dispatched within the last 7 days — prevents
        a fresh duplicate draft from being generated every single day a
        dormant MFD stays dormant.
        """
        pending = (
            self.supabase.table("alert_records")
            .select("id", count="exact")
            .eq("mfd_account_id", mfd_account_id)
            .in_("type", self.REENGAGEMENT_TYPES)
            .eq("status", "pending_approval")
            .execute()
        )
        if (pending.count or 0) > 0:
            return True

        seven_days_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
        recent = (
            self.supabase.table("alert_records")
            .select("id", count="exact")
            .eq("mfd_account_id", mfd_account_id)
            .in_("type", self.REENGAGEMENT_TYPES)
            .eq("status", "dispatched")
            .gte("approved_at", seven_days_ago)
            .execute()
        )
        return (recent.count or 0) > 0

    def _rm_name_map(self) -> dict:
        rows = self.supabase.table("rm_records").select("id,rm_name").execute().data
        return {r["id"]: r["rm_name"] for r in rows}

    def _usage_map(self, mfd_ids: list) -> dict:
        if not mfd_ids:
            return {}
        rows = (
            self.supabase.table("usage_records")
            .select("*")
            .in_("client_id", mfd_ids)
            .execute()
            .data
        )
        return {r["client_id"]: r for r in rows}

    def _queue_alert(self, mfd_account: dict, template_name: str, vars: dict) -> bool:
        try:
            draft = self.pipeline.generate(template_name, vars)
        except RuntimeError as e:
            logger.warning(
                "[MFDLifecycleManager] ERROR generating %s for %s: %s",
                template_name, mfd_account["mfd_name"], e,
            )
            return False

        if draft.blocked:
            logger.warning(
                "[MFDLifecycleManager] BLOCKED %s for %s: %s",
                template_name, mfd_account["mfd_name"], draft.compliance_result.reasons,
            )
            return False

        self.supabase.table("alert_records").insert({
            "rm_id": mfd_account["rm_id"],
            "mfd_account_id": mfd_account["id"],
            "type": template_name,
            "channel": mfd_account["preferred_channel"],
            "content": draft.final_content,
            "compliance_badge": draft.compliance_result.badge,
            # All onboarding/renewal templates are written as RM-to-MFD
            # outreach (see RM_SYSTEM_INSTRUCTION), so they're mfd_facing —
            # not the column's rm_internal default.
            "purpose": "mfd_facing",
            "status": "pending_approval",
            # Same prompt vars used to write the message, persisted so the
            # real numbers behind the nudge aren't lost once the LLM call
            # returns — see migration 018.
            "trigger_metrics": vars,
        }).execute()
        return True

    def _feature_to_highlight(self, usage: dict) -> str:
        if not usage.get("has_used_ai_assistant"):
            return "AI Assistant"
        if not usage.get("has_used_nft_feature"):
            return "NFT Feature"
        return "Transaction Dashboard"

    def _onboarding_vars(self, template_name: str, account: dict, usage: dict, rm_name: str) -> dict:
        base = {"mfd_name": account["mfd_name"], "rm_name": rm_name}

        if template_name == "onboarding_day1":
            return {**base, "platform_name": PLATFORM_NAME}
        if template_name == "onboarding_day7":
            return {
                **base,
                "login_count_7d": usage.get("login_count_7d") or 0,
                "feature_name_to_highlight": self._feature_to_highlight(usage),
            }
        if template_name == "onboarding_day14":
            return {
                **base,
                "login_count_7d": usage.get("login_count_7d") or 0,
                "ai_usage_count_7d": usage.get("ai_usage_count_7d") or 0,
                "nft_usage_count_7d": usage.get("nft_usage_count_7d") or 0,
            }
        if template_name == "onboarding_day30":
            return {
                **base,
                "login_count_7d": usage.get("login_count_7d") or 0,
                "transaction_count_7d": usage.get("transaction_count_7d") or 0,
                "ai_usage_count_7d": usage.get("ai_usage_count_7d") or 0,
            }
        raise ValueError(f"Unknown onboarding template '{template_name}'")

    def run_onboarding_checks(self) -> int:
        accounts = (
            self.supabase.table("mfd_accounts")
            .select("*")
            .not_.is_("onboarding_started_at", "null")
            .lt("onboarding_step", 4)
            .execute()
            .data
        )
        if not accounts:
            return 0

        rm_names = self._rm_name_map()
        usage_map = self._usage_map([a["id"] for a in accounts])
        now = datetime.now(timezone.utc)

        queued = 0
        calls_made = 0
        for account in accounts:
            onboarding_started_at = datetime.fromisoformat(account["onboarding_started_at"])
            if onboarding_started_at.tzinfo is None:
                onboarding_started_at = onboarding_started_at.replace(tzinfo=timezone.utc)
            days_since_onboarding = (now - onboarding_started_at).days

            current_step = account.get("onboarding_step") or 0
            usage = usage_map.get(account["id"]) or {}
            rm_name = rm_names.get(account["rm_id"], "Your Compoundexpress RM")

            # Only ever consider the single next not-yet-passed step per run —
            # if it's not due yet, no later step can be due either (schedule
            # is ascending), so there's nothing more to check for this account.
            for day_threshold in sorted(self.ONBOARDING_SCHEDULE.keys()):
                next_step_number = self.ONBOARDING_STEP_FOR_DAY[day_threshold]
                if current_step >= next_step_number:
                    continue  # this step was already queued in a prior run

                # ONBOARDING_SCHEDULE keys are calendar-day labels ("Day 1" =
                # the day onboarding starts), not a count of fully-elapsed
                # days — so the gate is day_threshold - 1. Otherwise a brand
                # new MFD signed up moments ago could never satisfy "Day 1"
                # until nearly 24 hours later, which defeats the point of an
                # immediate welcome touch.
                if days_since_onboarding >= day_threshold - 1:
                    template_name = self.ONBOARDING_SCHEDULE[day_threshold]
                    nudge_vars = self._onboarding_vars(template_name, account, usage, rm_name)
                    if calls_made > 0:
                        time.sleep(THROTTLE_SECONDS)
                    calls_made += 1
                    if self._queue_alert(account, template_name, nudge_vars):
                        self.supabase.table("mfd_accounts").update({
                            "onboarding_step": next_step_number,
                            "last_nudge_type": template_name,
                            "last_nudge_sent_at": now.isoformat(),
                        }).eq("id", account["id"]).execute()
                        queued += 1
                break

        return queued

    def _in_renewal_window(self, days_until_renewal: int) -> bool:
        return any(abs(days_until_renewal - w) <= self.RENEWAL_TOLERANCE for w in self.RENEWAL_WINDOWS)

    def run_renewal_checks(self) -> int:
        accounts = (
            self.supabase.table("mfd_accounts")
            .select("*")
            .not_.is_("subscription_renewal_date", "null")
            .in_("subscription_status", ["active", "trial"])
            .execute()
            .data
        )
        if not accounts:
            return 0

        rm_names = self._rm_name_map()
        usage_map = self._usage_map([a["id"] for a in accounts])
        today = date.today()

        queued = 0
        calls_made = 0
        for account in accounts:
            renewal_date = date.fromisoformat(account["subscription_renewal_date"])
            days_until_renewal = (renewal_date - today).days

            if not self._in_renewal_window(days_until_renewal):
                continue

            usage = usage_map.get(account["id"]) or {}
            rm_name = rm_names.get(account["rm_id"], "Your Compoundexpress RM")
            login_7d = usage.get("login_count_7d") or 0
            ai_7d = usage.get("ai_usage_count_7d") or 0

            base = {
                "mfd_name": account["mfd_name"],
                "rm_name": rm_name,
                "renewal_date": renewal_date.strftime("%d %b %Y"),
                "days_until_renewal": days_until_renewal,
            }

            if login_7d >= 5 and ai_7d >= 3:
                template_name = "renewal_confident"
                nudge_vars = {**base, "login_count_7d": login_7d, "ai_usage_count_7d": ai_7d}
            else:
                template_name = "renewal_reconnect"
                nudge_vars = base

            if calls_made > 0:
                time.sleep(THROTTLE_SECONDS)
            calls_made += 1
            if self._queue_alert(account, template_name, nudge_vars):
                queued += 1

        return queued
