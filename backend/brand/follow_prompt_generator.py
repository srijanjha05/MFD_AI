import logging
import os
import time

from backend.ai.content_pipeline import ContentPipeline
from backend.brand.company_post_feed import CompanyPostFeed
from backend.db.supabase_client import get_supabase

logger = logging.getLogger(__name__)

# See backend/scheduler.py — same reasoning, only Gemini needs the throttle.
THROTTLE_SECONDS = 6.5 if os.environ.get("LLM_PROVIDER", "gemini") == "gemini" else 1.5

PLATFORM_LABELS = {
    "linkedin": "LinkedIn",
    "instagram": "Instagram",
    "twitter": "Twitter/X",
    "youtube": "YouTube",
}

POST_SUMMARY_TRUNCATE_LENGTH = 100


class FollowPromptGenerator:
    def __init__(self):
        self.pipeline = ContentPipeline()
        self.supabase = get_supabase()
        self.feed = CompanyPostFeed()

    def run(self, post: dict | None = None) -> dict:
        if post is None:
            unprocessed = self.feed.get_unprocessed()
            if not unprocessed:
                return {
                    "post_id": None,
                    "platform": None,
                    "post_theme": None,
                    "drafted": 0,
                    "skipped_already_following": 0,
                    "blocked": 0,
                    "total_eligible": 0,
                }
            post = unprocessed[0]

        platform = post["platform"]
        targets = self._get_target_mfds(platform)

        already_drafted_ids = self._already_drafted_mfd_ids(post["id"])

        drafted = 0
        skipped_already_drafted = 0
        blocked = 0
        calls_made = 0

        for i, mfd in enumerate(targets):
            if mfd["id"] in already_drafted_ids:
                skipped_already_drafted += 1
                continue

            if calls_made > 0:
                time.sleep(THROTTLE_SECONDS)
            calls_made += 1

            if self._generate_for_mfd(mfd, post):
                drafted += 1
            else:
                blocked += 1

            if (i + 1) % 10 == 0:
                print(f"[FollowPromptGenerator] {i + 1}/{len(targets)} drafts generated...")

        self.feed.mark_processed(post["id"])

        skipped_already_following = self._count_already_following(platform)
        total_accounts = self.supabase.table("mfd_accounts").select("id", count="exact").execute().count or 0

        return {
            "post_id": post["id"],
            "platform": platform,
            "post_theme": post["post_theme"],
            "drafted": drafted,
            "skipped_already_following": skipped_already_following,
            "blocked": blocked,
            "total_eligible": total_accounts,
        }

    def _count_already_following(self, platform: str) -> int:
        res = (
            self.supabase.table("follow_status")
            .select("id", count="exact")
            .eq("platform", platform)
            .eq("is_following", True)
            .execute()
        )
        return res.count or 0

    def _already_drafted_mfd_ids(self, post_id: str) -> set:
        rows = (
            self.supabase.table("alert_records")
            .select("mfd_account_id")
            .eq("type", "follow_prompt")
            .eq("company_post_id", post_id)
            .execute()
            .data
        )
        return {r["mfd_account_id"] for r in rows}

    def _get_target_mfds(self, platform: str) -> list[dict]:
        following_rows = (
            self.supabase.table("follow_status")
            .select("mfd_account_id")
            .eq("platform", platform)
            .eq("is_following", True)
            .execute()
            .data
        )
        already_following_ids = {r["mfd_account_id"] for r in following_rows}

        accounts = self.supabase.table("mfd_accounts").select("*").execute().data
        targets = [a for a in accounts if a["id"] not in already_following_ids]

        rm_ids = list({a["rm_id"] for a in targets})
        rm_names = {}
        if rm_ids:
            rm_rows = (
                self.supabase.table("rm_records")
                .select("id,rm_name")
                .in_("id", rm_ids)
                .execute()
                .data
            )
            rm_names = {r["id"]: r["rm_name"] for r in rm_rows}

        for a in targets:
            a["rm_name"] = rm_names.get(a["rm_id"], "Your Compoundexpress RM")

        return targets

    def _generate_for_mfd(self, mfd: dict, post: dict) -> bool:
        platform = post["platform"]
        vars = {
            "mfd_name": mfd["mfd_name"],
            "rm_name": mfd["rm_name"],
            "platform": platform,
            "platform_label": PLATFORM_LABELS.get(platform, platform),
            "post_theme": post["post_theme"],
            "post_summary": post["post_summary"][:POST_SUMMARY_TRUNCATE_LENGTH],
        }

        try:
            draft = self.pipeline.generate("follow_prompt", vars)
        except RuntimeError as e:
            logger.warning(
                "[FollowPromptGenerator] ERROR generating follow_prompt for %s: %s",
                mfd["mfd_name"], e,
            )
            return False

        if draft.blocked:
            logger.warning(
                "[FollowPromptGenerator] BLOCKED follow_prompt for %s: %s",
                mfd["mfd_name"], draft.compliance_result.reasons,
            )
            return False

        self.supabase.table("alert_records").insert({
            "rm_id": mfd["rm_id"],
            "mfd_account_id": mfd["id"],
            "company_post_id": post["id"],
            "type": "follow_prompt",
            "purpose": "mfd_facing",
            "requires_customisation": False,
            "channel": mfd["preferred_channel"],
            "content": draft.final_content,
            "compliance_badge": draft.compliance_result.badge,
            "status": "pending_approval",
            "metadata": {"target_platform": platform, "post_theme": post["post_theme"]},
        }).execute()
        return True
