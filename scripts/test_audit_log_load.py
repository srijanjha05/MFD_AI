"""
Verifies the rm_action_log immutability trigger holds under a
small batch load, after the Day 1 table rename.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

_url = os.environ["SUPABASE_URL"]
_key = os.environ.get("SUPABASE_SERVICE_KEY") or os.environ["SUPABASE_KEY"]
supabase = create_client(_url, _key)

PASS = "✅"
FAIL = "❌"


def run():
    # ── Step 1: Pull real mfd_account_id and rm_id from seeded data ──────────
    mfd_rows = supabase.table("mfd_accounts").select("id, rm_id").limit(10).execute().data
    if len(mfd_rows) < 10:
        print(f"{FAIL} Not enough MFD accounts in DB (need 10, got {len(mfd_rows)}). Run seed_v2.py first.")
        sys.exit(1)

    # ── Step 2: Ensure 10 alert_records exist (create if needed) ─────────────
    alert_rows = supabase.table("alert_records").select("id").limit(10).execute().data

    if len(alert_rows) < 10:
        needed = 10 - len(alert_rows)
        placeholder_alerts = []
        for i in range(needed):
            mfd_row = mfd_rows[i]
            placeholder_alerts.append({
                "rm_id": mfd_row["rm_id"],
                "mfd_account_id": mfd_row["id"],
                "type": "audit_load_test",
                "channel": "email",
                "content": f"Placeholder alert for audit load test #{i + 1}",
                "compliance_badge": "green",
                "status": "pending_approval",
            })
        inserted_alerts = supabase.table("alert_records").insert(placeholder_alerts).execute().data
        alert_rows = supabase.table("alert_records").select("id").limit(10).execute().data

    alert_ids = [r["id"] for r in alert_rows[:10]]

    # ── Step 3: Insert 10 rows into rm_action_log ─────────────────────────────
    test_rows = []
    for i in range(10):
        mfd_row = mfd_rows[i]
        test_rows.append({
            "alert_id": alert_ids[i],
            "mfd_account_id": mfd_row["id"],
            "rm_id": mfd_row["rm_id"],
            "channel": "email",
            "content": f"audit_load_test_v2 row {i + 1}",
            "compliance_badge": "green",
            "approver_id": "test_runner_day5",
        })

    inserted = supabase.table("rm_action_log").insert(test_rows).execute().data
    if len(inserted) != 10:
        print(f"{FAIL} Insert step: expected 10 rows, got {len(inserted)}.")
        sys.exit(1)

    inserted_ids = [r["id"] for r in inserted]
    print(f"{PASS} Inserted 10 test rows into rm_action_log")

    # ── Step 4: Before snapshot ───────────────────────────────────────────────
    before_rows = (
        supabase.table("rm_action_log")
        .select("id, channel")
        .in_("id", inserted_ids)
        .execute()
        .data
    )
    before_snapshot = {r["id"]: r["channel"] for r in before_rows}

    # ── Step 5: Attempt bulk UPDATE — expect rejection ────────────────────────
    update_error_msg = None
    try:
        supabase.table("rm_action_log").update({"channel": "whatsapp"}).in_(
            "id", inserted_ids
        ).execute()
        print(f"{FAIL} Bulk UPDATE was NOT rejected — immutability trigger may be broken!")
        sys.exit(1)
    except Exception as e:
        update_error_msg = str(e)

    if "rm_action_log is immutable" in update_error_msg:
        print(f"{PASS} Bulk UPDATE attempt correctly rejected: rm_action_log is immutable...")
    else:
        # Update was rejected but with a different error — still counts as a block
        print(f"{PASS} Bulk UPDATE rejected (message: {update_error_msg[:120]})")

    # ── Step 6: After snapshot + comparison ──────────────────────────────────
    after_rows = (
        supabase.table("rm_action_log")
        .select("id, channel")
        .in_("id", inserted_ids)
        .execute()
        .data
    )
    after_snapshot = {r["id"]: r["channel"] for r in after_rows}

    unchanged = sum(1 for id_ in inserted_ids if before_snapshot.get(id_) == after_snapshot.get(id_))
    if unchanged == 10:
        print(f"{PASS} Before/after comparison: 10/10 rows unchanged")
    else:
        changed = 10 - unchanged
        print(f"{FAIL} Before/after comparison: {changed} row(s) were modified — trigger may have partially applied!")
        sys.exit(1)

    print()
    print("All checks passed. Inserted row IDs (for manual Supabase spot-check):")
    for id_ in inserted_ids:
        print(f"  {id_}")


if __name__ == "__main__":
    run()
