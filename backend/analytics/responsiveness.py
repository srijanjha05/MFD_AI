from datetime import datetime

from backend.db.supabase_client import get_supabase


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


class RMResponsivenessTracker:
    def __init__(self):
        self.supabase = get_supabase()

    def compute_for_rm(self, rm_id: str) -> dict:
        alerts = (
            self.supabase.table("alert_records")
            .select("status,created_at,approved_at")
            .eq("rm_id", rm_id)
            .execute()
            .data
        )

        total_received = len(alerts)
        actioned = [a for a in alerts if a["status"] == "dispatched"]
        rejected = [a for a in alerts if a["status"] == "rejected"]
        pending = [a for a in alerts if a["status"] == "pending_approval"]

        action_minutes = [
            (_parse(a["approved_at"]) - _parse(a["created_at"])).total_seconds() / 60
            for a in actioned
            if a.get("approved_at") and a.get("created_at")
        ]
        avg_time_to_action_minutes = round(sum(action_minutes) / len(action_minutes), 2) if action_minutes else None

        responded = len(actioned) + len(rejected)
        response_rate_pct = round(responded / total_received * 100, 2) if total_received else 0.0

        result = {
            "rm_id": rm_id,
            "total_alerts_received": total_received,
            "total_alerts_actioned": len(actioned),
            "total_alerts_rejected": len(rejected),
            "total_alerts_pending": len(pending),
            "avg_time_to_action_minutes": avg_time_to_action_minutes,
            "response_rate_pct": response_rate_pct,
        }

        self.supabase.table("rm_responsiveness_stats").upsert(
            {**result, "last_computed_at": datetime.now().isoformat()},
            on_conflict="rm_id",
        ).execute()

        return result

    def compute_for_all_rms(self) -> list[dict]:
        rm_ids = [r["id"] for r in self.supabase.table("rm_records").select("id").execute().data]
        return [self.compute_for_rm(rm_id) for rm_id in rm_ids]

    def get_stats_for_rm(self, rm_id: str) -> dict | None:
        rows = (
            self.supabase.table("rm_responsiveness_stats")
            .select("*")
            .eq("rm_id", rm_id)
            .execute()
            .data
        )
        return rows[0] if rows else None

    def get_all_stats(self) -> list[dict]:
        stats = self.supabase.table("rm_responsiveness_stats").select("*").execute().data

        rm_ids = list({s["rm_id"] for s in stats})
        rm_map = {}
        if rm_ids:
            rm_rows = (
                self.supabase.table("rm_records")
                .select("id,rm_name,team,territory")
                .in_("id", rm_ids)
                .execute()
                .data
            )
            rm_map = {r["id"]: r for r in rm_rows}

        for s in stats:
            rm = rm_map.get(s["rm_id"], {})
            s["rm_name"] = rm.get("rm_name")
            s["team"] = rm.get("team")
            s["territory"] = rm.get("territory")

        stats.sort(key=lambda s: s["response_rate_pct"] if s["response_rate_pct"] is not None else 0)
        return stats
