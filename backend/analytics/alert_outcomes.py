from datetime import datetime, timedelta, timezone

from backend.db.supabase_client import get_supabase

OUTCOME_CHECK_WINDOW_DAYS = 14


class AlertOutcomeTracker:
    REENGAGEMENT_TYPES = {"reengagement_7", "reengagement_14", "reengagement_28"}

    def __init__(self):
        self.supabase = get_supabase()

    def register_dispatched_alert(self, alert: dict) -> None:
        dispatched_at = datetime.now(timezone.utc).isoformat()

        row = {
            "alert_id": alert["id"],
            "mfd_account_id": alert["mfd_account_id"],
            "alert_type": alert["type"],
            "dispatched_at": dispatched_at,
        }

        if alert["type"] in self.REENGAGEMENT_TYPES:
            usage_rows = (
                self.supabase.table("usage_records")
                .select("login_count_7d")
                .eq("client_id", alert["mfd_account_id"])
                .execute()
                .data
            )
            mfd_rows = (
                self.supabase.table("mfd_accounts")
                .select("last_login_at")
                .eq("id", alert["mfd_account_id"])
                .execute()
                .data
            )
            row["outcome"] = "pending"
            row["baseline_login_count_7d"] = usage_rows[0]["login_count_7d"] if usage_rows else None
            row["baseline_last_login_at"] = mfd_rows[0]["last_login_at"] if mfd_rows else None
        else:
            row["outcome"] = "not_applicable"

        self.supabase.table("alert_outcomes").upsert(row, on_conflict="alert_id").execute()

    def check_outcomes(self) -> dict:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=OUTCOME_CHECK_WINDOW_DAYS)).isoformat()

        pending = (
            self.supabase.table("alert_outcomes")
            .select("*")
            .eq("outcome", "pending")
            .lt("dispatched_at", cutoff)
            .execute()
            .data
        )

        successful = 0
        unsuccessful = 0
        now = datetime.now(timezone.utc).isoformat()

        for outcome in pending:
            mfd_rows = (
                self.supabase.table("mfd_accounts")
                .select("last_login_at")
                .eq("id", outcome["mfd_account_id"])
                .execute()
                .data
            )
            current_last_login_at = mfd_rows[0]["last_login_at"] if mfd_rows else None

            baseline = outcome.get("baseline_last_login_at")
            logged_in_after_nudge = bool(current_last_login_at) and (
                not baseline or current_last_login_at > baseline
            )

            new_outcome = "successful" if logged_in_after_nudge else "unsuccessful"
            if new_outcome == "successful":
                successful += 1
            else:
                unsuccessful += 1

            self.supabase.table("alert_outcomes").update({
                "outcome": new_outcome,
                "post_last_login_at": current_last_login_at,
                "outcome_detected_at": now,
            }).eq("id", outcome["id"]).execute()

        return {"checked": len(pending), "successful": successful, "unsuccessful": unsuccessful}

    def mark_outcome_manually(self, alert_id: str, outcome: str, notes: str | None = None) -> dict:
        if outcome not in ("successful", "unsuccessful"):
            raise ValueError("outcome must be 'successful' or 'unsuccessful'")

        update = {
            "outcome": outcome,
            "outcome_detected_at": datetime.now(timezone.utc).isoformat(),
        }
        if notes is not None:
            update["notes"] = notes

        res = (
            self.supabase.table("alert_outcomes")
            .update(update)
            .eq("alert_id", alert_id)
            .execute()
        )
        if not res.data:
            raise ValueError(f"No alert_outcomes row for alert_id='{alert_id}'")

        return res.data[0]

    def get_outcome_stats(self) -> dict:
        outcomes = self.supabase.table("alert_outcomes").select("outcome").execute().data

        counts = {"successful": 0, "unsuccessful": 0, "pending": 0, "not_applicable": 0}
        for o in outcomes:
            if o["outcome"] in counts:
                counts[o["outcome"]] += 1

        denom = counts["successful"] + counts["unsuccessful"]
        success_rate_pct = round(counts["successful"] / denom * 100, 2) if denom else 0.0

        return {
            "total_tracked": len(outcomes),
            "successful": counts["successful"],
            "unsuccessful": counts["unsuccessful"],
            "pending": counts["pending"],
            "not_applicable": counts["not_applicable"],
            "success_rate_pct": success_rate_pct,
        }
