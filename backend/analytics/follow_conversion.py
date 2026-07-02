from datetime import datetime, timezone

from backend.db.supabase_client import get_supabase

PLATFORMS = ["linkedin", "instagram", "twitter", "youtube"]


class FollowConversionTracker:
    def __init__(self):
        self.supabase = get_supabase()

    def register_follow_prompt(self, alert: dict) -> None:
        platform = alert["metadata"]["target_platform"]

        follow_rows = (
            self.supabase.table("follow_status")
            .select("is_following")
            .eq("mfd_account_id", alert["mfd_account_id"])
            .eq("platform", platform)
            .execute()
            .data
        )
        if follow_rows and follow_rows[0]["is_following"]:
            return

        self.supabase.table("follow_prompt_conversions").upsert(
            {
                "alert_id": alert["id"],
                "mfd_account_id": alert["mfd_account_id"],
                "platform": platform,
                "prompt_dispatched_at": datetime.now(timezone.utc).isoformat(),
                "converted": False,
            },
            on_conflict="alert_id,platform",
        ).execute()

    def check_conversion(self, mfd_account_id: str, platform: str) -> bool:
        rows = (
            self.supabase.table("follow_prompt_conversions")
            .select("*")
            .eq("mfd_account_id", mfd_account_id)
            .eq("platform", platform)
            .eq("converted", False)
            .order("prompt_dispatched_at", desc=True)
            .limit(1)
            .execute()
            .data
        )
        if not rows:
            return False

        prompt = rows[0]
        now = datetime.now(timezone.utc)
        prompt_dispatched_at = datetime.fromisoformat(prompt["prompt_dispatched_at"])
        days_to_convert = (now - prompt_dispatched_at).days

        self.supabase.table("follow_prompt_conversions").update({
            "converted": True,
            "converted_at": now.isoformat(),
            "days_to_convert": days_to_convert,
        }).eq("id", prompt["id"]).execute()

        return True

    def get_conversion_stats(self) -> dict:
        rows = self.supabase.table("follow_prompt_conversions").select("*").execute().data

        total_sent = len(rows)
        converted_rows = [r for r in rows if r["converted"]]
        total_converted = len(converted_rows)
        conversion_rate_pct = round(total_converted / total_sent * 100, 2) if total_sent else 0.0

        days = [r["days_to_convert"] for r in converted_rows if r.get("days_to_convert") is not None]
        avg_days_to_convert = round(sum(days) / len(days), 2) if days else None

        by_platform = {}
        for platform in PLATFORMS:
            platform_rows = [r for r in rows if r["platform"] == platform]
            sent = len(platform_rows)
            converted = sum(1 for r in platform_rows if r["converted"])
            by_platform[platform] = {
                "sent": sent,
                "converted": converted,
                "rate_pct": round(converted / sent * 100, 2) if sent else 0.0,
            }

        return {
            "total_prompts_sent": total_sent,
            "total_converted": total_converted,
            "conversion_rate_pct": conversion_rate_pct,
            "avg_days_to_convert": avg_days_to_convert,
            "by_platform": by_platform,
        }

    def get_recent_conversions(self, limit: int = 10) -> list[dict]:
        rows = (
            self.supabase.table("follow_prompt_conversions")
            .select("*")
            .eq("converted", True)
            .order("converted_at", desc=True)
            .limit(limit)
            .execute()
            .data
        )
        if not rows:
            return rows

        mfd_ids = list({r["mfd_account_id"] for r in rows})
        alert_ids = list({r["alert_id"] for r in rows})

        mfd_map = {
            m["id"]: m
            for m in self.supabase.table("mfd_accounts").select("id,mfd_name").in_("id", mfd_ids).execute().data
        }
        alert_map = {
            a["id"]: a
            for a in self.supabase.table("alert_records").select("id,metadata").in_("id", alert_ids).execute().data
        }

        for r in rows:
            r["mfd_name"] = mfd_map.get(r["mfd_account_id"], {}).get("mfd_name")
            r["metadata"] = alert_map.get(r["alert_id"], {}).get("metadata")

        return rows
