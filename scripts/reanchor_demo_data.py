"""
Reanchor demo data: fix stale seed dates so Dashboard/Health Map/Calendar
read as if the platform has been live for ~2 weeks relative to today,
instead of being frozen on whatever day the seed scripts last ran.

What it does, in order:
  1. Re-runs scripts/seed_v2.py (already computes every date relative to
     datetime.now()/date.today() with a fixed random.seed(42), so re-running
     it reproduces the exact same distribution — only dates shift forward).
  2. Shifts competitor_developments.detected_date using the same
     (summary -> days_ago) pairs already defined in seed_competitors.py's
     COMPETITORS list (that script only inserts, it never updates existing
     rows' dates, so this can't be fixed by re-running it).
  3. Clears derived/analytics rows that were computed against the
     pre-reanchor account state and are now numerically inconsistent:
     alert_outcomes, follow_prompt_conversions, digest_records,
     platform_digest_records, and alert_records with status in
     (pending_approval, rejected) that aren't referenced by rm_action_log
     (that FK-locked set — Day 5 audit_load_test residue — is left alone,
     same as the existing client-side filtering on Dashboard).

Explicitly NOT touched: rm_action_log (append-only audit trail, DB-enforced,
and genuine history — not synthetic seed data), dispatched alert_records,
and the SA Competitive Intelligence module (backend/sa/) which pulls from
real external sources rather than the synthetic seed.

After running this, regenerate fresh alerts/digests against the reanchored
data via the existing job endpoints:
    POST /api/jobs/run/daily_engagement_scan
    POST /api/jobs/run/weekly_intelligence_digest

Run from project root:
    python scripts/reanchor_demo_data.py

Reusable — safe to run again next time the demo data goes stale.
"""

import os
import subprocess
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
from supabase import create_client

from scripts.seed_competitors import COMPETITORS

load_dotenv()

_url = os.environ["SUPABASE_URL"]
_key = os.environ.get("SUPABASE_SERVICE_KEY") or os.environ["SUPABASE_KEY"]
if "service_role" not in _key:
    print("⚠️  SUPABASE_SERVICE_KEY not set — falling back to anon key (may fail on RLS).")

supabase = create_client(_url, _key)
TODAY = date.today()


def step1_reanchor_accounts():
    print("\n=== Step 1: reanchoring mfd_accounts / usage_records / follow_status ===")
    result = subprocess.run(
        [sys.executable, os.path.join(os.path.dirname(__file__), "seed_v2.py")],
        cwd=os.path.join(os.path.dirname(__file__), ".."),
    )
    if result.returncode != 0:
        raise RuntimeError("seed_v2.py failed — aborting reanchor")


def step2_reanchor_competitor_dates():
    print("\n=== Step 2: reanchoring competitor_developments.detected_date ===")
    updated = 0
    missing = []
    for _development_type, summary, days_ago, _slug, _numbers in [
        dev for spec in COMPETITORS for dev in spec["developments"]
    ]:
        new_date = (TODAY - timedelta(days=days_ago)).isoformat()
        result = (
            supabase.table("competitor_developments")
            .update({"detected_date": new_date})
            .eq("summary", summary)
            .execute()
        )
        if result.data:
            updated += 1
        else:
            missing.append(summary)

    print(f"✅ Reanchored {updated} competitor_developments rows")
    if missing:
        print(f"⚠️  {len(missing)} developments not found in DB (summary mismatch): {missing}")


def step3_clear_stale_derived_rows():
    print("\n=== Step 3: clearing stale derived/analytics rows ===")

    for table in ["alert_outcomes", "follow_prompt_conversions", "digest_records", "platform_digest_records"]:
        rows = supabase.table(table).select("id").execute().data
        ids = [r["id"] for r in rows]
        if ids:
            supabase.table(table).delete().in_("id", ids).execute()
        print(f"✅ Cleared {len(ids)} rows from {table}")

    locked_ids = {
        r["alert_id"]
        for r in supabase.table("rm_action_log").select("alert_id").execute().data
        if r.get("alert_id")
    }

    stale = (
        supabase.table("alert_records")
        .select("id")
        .in_("status", ["pending_approval", "rejected"])
        .execute()
        .data
    )
    to_delete = [r["id"] for r in stale if r["id"] not in locked_ids]
    skipped = len(stale) - len(to_delete)

    if to_delete:
        # Delete in batches to stay under any URL/payload limits.
        for i in range(0, len(to_delete), 200):
            batch = to_delete[i : i + 200]
            supabase.table("alert_records").delete().in_("id", batch).execute()

    print(f"✅ Cleared {len(to_delete)} stale alert_records (pending_approval/rejected)")
    print(f"   Skipped {skipped} FK-locked rows referenced by rm_action_log (left untouched)")


def main():
    print(f"Reanchoring demo data relative to today: {TODAY}")
    step1_reanchor_accounts()
    step2_reanchor_competitor_dates()
    step3_clear_stale_derived_rows()
    print("\n✅ Reanchor complete.")
    print("Next: with the backend running, POST /api/jobs/run/daily_engagement_scan")
    print("      and POST /api/jobs/run/weekly_intelligence_digest to regenerate")
    print("      fresh alerts + digests against the reanchored data.")


if __name__ == "__main__":
    main()
