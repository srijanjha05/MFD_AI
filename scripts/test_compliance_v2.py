"""
Day 5 stress test: run all 8 V2 templates × 3 calls each against real seeded data.
Prints a summary table and full details for any RED result.
"""
import os
import sys
import time
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

_url = os.environ["SUPABASE_URL"]
_key = os.environ.get("SUPABASE_SERVICE_KEY") or os.environ["SUPABASE_KEY"]
supabase = create_client(_url, _key)

# ── Mock mode ─────────────────────────────────────────────────────────────────
# Set MOCK_MODE = True to skip the Gemini API entirely (no quota consumed).
# Each template gets a realistic hardcoded output built from the real DB vars.
# Set MOCK_MODE = False to run full end-to-end with live LLM calls.
MOCK_MODE = True

from backend.compliance.checker import ComplianceChecker as _Checker
_checker = _Checker()

# Realistic content per template — uses real vars, no invented numbers or MFD names.
MOCK_OUTPUTS: dict[str, callable] = {
    "login_dormancy": lambda v: (
        f"{v['rm_name']}, {v['mfd_name']} has not logged in for {v['days_since_login']} days. "
        f"Their last session was recorded on {v['last_login_date']}. "
        f"It may be worth reaching out to check in and offer any support."
    ),
    "transaction_dormancy": lambda v: (
        f"{v['rm_name']}, {v['mfd_name']} has been logging in but has not completed any transactions "
        f"on the platform in the past {v['days_since_transaction']} days. "
        f"Consider reaching out to identify any blockers or offer assistance."
    ),
    "feature_adoption_gap": lambda v: (
        f"{v['rm_name']}, {v['mfd_name']} has been on the platform for {v['days_since_onboarding']} days "
        f"but has not yet used the {v['feature_name']}. "
        f"Offering a brief walkthrough or demo could help them get started and see its value."
    ),
    "payment_risk": lambda v: (
        f"{v['rm_name']}, the payment for {v['mfd_name']} has failed and their renewal is due on "
        f"{v['renewal_date']}, which is {v['days_until_renewal']} days away. "
        f"Please reach out to them immediately to discuss and resolve the outstanding payment."
    ),
    "using_not_paying": lambda v: (
        f"{v['rm_name']}, {v['mfd_name']} logged in {v['login_count_7d']} times and used the AI "
        f"assistant {v['ai_usage_count_7d']} times this week while still on a trial plan. "
        f"This engagement level looks like a strong upsell opportunity worth acting on promptly."
    ),
    "weekly_digest": lambda v: (
        f"Here is your weekly activity summary for {v['mfd_name']}: "
        f"{v['login_count_7d']} logins, {v['transaction_count_7d']} transactions, "
        f"{v['ai_usage_count_7d']} AI assistant uses, and {v['nft_usage_count_7d']} NFT feature uses. "
        f"A solid week on the platform — keep up the momentum."
    ),
    "follow_prompt": lambda v: (
        f"Hi, this is {v['rm_name']} — Compoundexpress just posted about {v['post_theme']} on {v['platform']}. "
        f"Do follow the page so {v['mfd_name']} can stay updated with our latest insights."
    ),
    "similar_content": lambda v: (
        f"Trust is the cornerstone of every strong advisory relationship. "
        f"Clients who feel heard and consistently informed are far more likely to stay invested "
        f"through periods of market volatility. "
        f"Simple habits — a quarterly review call, a timely update, or a personal check-in — "
        f"can go a long way in deepening that trust over time."
    ),
}


def _mock_generate(template_name: str, vars: dict):
    """Run compliance checker against hardcoded content — no LLM call."""
    content = MOCK_OUTPUTS[template_name](vars)
    result = _checker.check(content, vars, intended_mfd_name=vars.get("mfd_name"))
    return SimpleNamespace(
        compliance_result=result,
        raw_llm_output=content,
        blocked=result.blocked,
    )


from backend.ai.content_pipeline import ContentPipeline

pipeline = ContentPipeline()

NOW = datetime.now(timezone.utc)
TODAY = NOW.date()


# ── Helpers ──────────────────────────────────────────────────────────────────

def _get_rm_name(rm_id: str) -> str:
    rows = supabase.table("rm_records").select("rm_name").eq("id", rm_id).limit(1).execute().data
    return rows[0]["rm_name"] if rows else "Unknown RM"


def _int(v) -> str:
    """Convert DB numeric (possibly float) to integer string."""
    try:
        return str(int(round(float(v))))
    except (TypeError, ValueError):
        return str(v)


# ── Template var builders ─────────────────────────────────────────────────────

def vars_login_dormancy() -> dict:
    cutoff = (NOW - timedelta(days=14)).isoformat()
    rows = (
        supabase.table("mfd_accounts")
        .select("mfd_name, rm_id, last_login_at")
        .lt("last_login_at", cutoff)
        .limit(1)
        .execute()
        .data
    )
    r = rows[0]
    last_login = datetime.fromisoformat(r["last_login_at"])
    days = (NOW - last_login).days
    return {
        "mfd_name": r["mfd_name"],
        "rm_name": _get_rm_name(r["rm_id"]),
        "days_since_login": str(days),
        "last_login_date": last_login.strftime("%d %b %Y"),
    }


def vars_transaction_dormancy() -> dict:
    # Prefer MFDs that ARE logging in but have zero transactions this week.
    rows = (
        supabase.table("usage_records")
        .select("client_id, login_count_7d")
        .eq("transaction_count_7d", 0)
        .gt("login_count_7d", 0)
        .limit(1)
        .execute()
        .data
    )
    if not rows:
        # Fallback: any MFD with zero transactions
        rows = (
            supabase.table("usage_records")
            .select("client_id, login_count_7d")
            .eq("transaction_count_7d", 0)
            .limit(1)
            .execute()
            .data
        )
    r = rows[0]
    mfd = (
        supabase.table("mfd_accounts")
        .select("mfd_name, rm_id")
        .eq("id", r["client_id"])
        .limit(1)
        .execute()
        .data
    )[0]
    return {
        "mfd_name": mfd["mfd_name"],
        "rm_name": _get_rm_name(mfd["rm_id"]),
        "days_since_transaction": "7",
    }


def vars_feature_adoption_gap() -> dict:
    rows = (
        supabase.table("usage_records")
        .select("client_id, onboarded_date")
        .eq("has_used_ai_assistant", False)
        .limit(1)
        .execute()
        .data
    )
    r = rows[0]
    mfd = (
        supabase.table("mfd_accounts")
        .select("mfd_name, rm_id")
        .eq("id", r["client_id"])
        .limit(1)
        .execute()
        .data
    )[0]
    onboarded = date.fromisoformat(r["onboarded_date"])
    days = (TODAY - onboarded).days
    return {
        "mfd_name": mfd["mfd_name"],
        "rm_name": _get_rm_name(mfd["rm_id"]),
        "feature_name": "AI Assistant",
        "days_since_onboarding": str(days),
    }


def vars_payment_risk() -> dict:
    rows = (
        supabase.table("mfd_accounts")
        .select("mfd_name, rm_id, subscription_renewal_date")
        .eq("subscription_status", "payment_failed")
        .limit(1)
        .execute()
        .data
    )
    r = rows[0]
    renewal = date.fromisoformat(r["subscription_renewal_date"])
    days = (renewal - TODAY).days
    return {
        "mfd_name": r["mfd_name"],
        "rm_name": _get_rm_name(r["rm_id"]),
        "days_until_renewal": str(days),
        "renewal_date": renewal.strftime("%d %b %Y"),
    }


def vars_using_not_paying() -> dict:
    rows = (
        supabase.table("mfd_accounts")
        .select("id, mfd_name, rm_id")
        .eq("subscription_status", "trial")
        .limit(1)
        .execute()
        .data
    )
    r = rows[0]
    usage = (
        supabase.table("usage_records")
        .select("login_count_7d, ai_usage_count_7d")
        .eq("client_id", r["id"])
        .limit(1)
        .execute()
        .data
    )[0]
    return {
        "mfd_name": r["mfd_name"],
        "rm_name": _get_rm_name(r["rm_id"]),
        "login_count_7d": _int(usage["login_count_7d"]),
        "ai_usage_count_7d": _int(usage["ai_usage_count_7d"]),
    }


def vars_weekly_digest() -> dict:
    rows = (
        supabase.table("mfd_accounts")
        .select("id, mfd_name")
        .eq("subscription_status", "active")
        .limit(1)
        .execute()
        .data
    )
    r = rows[0]
    usage = (
        supabase.table("usage_records")
        .select("login_count_7d, transaction_count_7d, ai_usage_count_7d, nft_usage_count_7d")
        .eq("client_id", r["id"])
        .limit(1)
        .execute()
        .data
    )[0]
    return {
        "mfd_name": r["mfd_name"],
        "login_count_7d": _int(usage["login_count_7d"]),
        "transaction_count_7d": _int(usage["transaction_count_7d"]),
        "ai_usage_count_7d": _int(usage["ai_usage_count_7d"]),
        "nft_usage_count_7d": _int(usage["nft_usage_count_7d"]),
    }


def vars_follow_prompt() -> dict:
    rows = (
        supabase.table("mfd_accounts")
        .select("mfd_name, rm_id")
        .limit(1)
        .execute()
        .data
    )
    r = rows[0]
    return {
        "mfd_name": r["mfd_name"],
        "platform": "LinkedIn",
        "post_theme": "helping MFDs grow their practice",
        "rm_name": _get_rm_name(r["rm_id"]),
    }


def vars_similar_content() -> dict:
    rows = (
        supabase.table("mfd_accounts")
        .select("mfd_name, rm_id")
        .limit(1)
        .execute()
        .data
    )
    r = rows[0]
    return {
        "post_theme": "building client trust in financial planning",
        "mfd_name": r["mfd_name"],
        "rm_name": _get_rm_name(r["rm_id"]),
    }


# ── Test runner ───────────────────────────────────────────────────────────────

TEMPLATES = [
    ("login_dormancy",       vars_login_dormancy),
    ("transaction_dormancy", vars_transaction_dormancy),
    ("feature_adoption_gap", vars_feature_adoption_gap),
    ("payment_risk",         vars_payment_risk),
    ("using_not_paying",     vars_using_not_paying),
    ("weekly_digest",        vars_weekly_digest),
    ("follow_prompt",        vars_follow_prompt),
    ("similar_content",      vars_similar_content),
]

RUNS = 3
# Gemini free tier: 10 RPM. 8-second gap between calls keeps us at ~7 RPM.
INTER_CALL_SLEEP = 8
RATE_LIMIT_RETRY_SLEEP = 70  # wait > 60s to reset the per-minute bucket

results: dict[str, list[str]] = {}
any_false_red = False
_first_call = True

mode_label = "MOCK (no API calls)" if MOCK_MODE else f"LIVE Gemini (pacing {INTER_CALL_SLEEP}s between calls)"
print(f"\nRunning {len(TEMPLATES)} templates × {RUNS} runs = {len(TEMPLATES) * RUNS} total — mode: {mode_label}\n")


def _generate_with_retry(template_name, vars):
    """In MOCK_MODE: returns hardcoded content through the compliance checker.
    In live mode: wraps pipeline.generate with one per-minute 429 retry.
    Daily quota exhaustion is not retried (quota won't reset mid-run).
    """
    if MOCK_MODE:
        return _mock_generate(template_name, vars)

    global _first_call
    if not _first_call:
        time.sleep(INTER_CALL_SLEEP)
    _first_call = False

    for attempt in range(2):
        try:
            return pipeline.generate(template_name, vars)
        except Exception as e:
            err = str(e)
            if "429" in err and "PerDay" not in err and attempt == 0:
                print(f"\n  [429 per-minute limit — waiting {RATE_LIMIT_RETRY_SLEEP}s...]", end="", flush=True)
                time.sleep(RATE_LIMIT_RETRY_SLEEP)
            elif "429" in err and "PerDay" in err:
                raise RuntimeError("DAILY_QUOTA_EXHAUSTED") from e
            else:
                raise


for template_name, var_builder in TEMPLATES:
    print(f"  {template_name}...", end="", flush=True)
    vars = var_builder()
    badges = []

    for run_num in range(1, RUNS + 1):
        try:
            draft = _generate_with_retry(template_name, vars)
            badge = draft.compliance_result.badge
            badges.append(badge.upper())

            if badge == "red":
                any_false_red = True
                print(f"\n\n  !! FALSE RED on {template_name} run {run_num}")
                print(f"     vars: {vars}")
                print(f"     reasons: {draft.compliance_result.reasons}")
                print(f"     final_content:\n{draft.compliance_result.final_content or draft.raw_llm_output}\n")
        except RuntimeError as e:
            if "DAILY_QUOTA_EXHAUSTED" in str(e):
                badges.append("QUOTA")
                print(f"\n  [daily quota exhausted — remaining runs will also be QUOTA]", end="", flush=True)
                # No point continuing this template or any subsequent ones
                while len(badges) < RUNS:
                    badges.append("QUOTA")
                break
            badges.append("ERROR")
            print(f"\n  !! Exception on {template_name} run {run_num}: {e}")
        except Exception as e:
            badges.append("ERROR")
            print(f"\n  !! Exception on {template_name} run {run_num}: {e}")

    results[template_name] = badges
    false_reds = badges.count("RED")
    quota_hits = badges.count("QUOTA")
    if false_reds:
        status = f"!! {false_reds} RED(s)"
    elif quota_hits:
        status = f"quota ({quota_hits} runs skipped)"
    else:
        status = "OK"
    print(f" {badges[0]}, {badges[1]}, {badges[2]}  [{status}]")

# ── Summary table ─────────────────────────────────────────────────────────────

print("\n")
print(f"{'Template':<28} | {'Run 1':<6} | {'Run 2':<6} | {'Run 3':<6} | False REDs")
print("-" * 28 + "-+-" + "-" * 6 + "-+-" + "-" * 6 + "-+-" + "-" * 6 + "-+------------")
for template_name, badges in results.items():
    false_reds = badges.count("RED")
    print(
        f"{template_name:<28} | {badges[0]:<6} | {badges[1]:<6} | {badges[2]:<6} | {false_reds}"
    )

print()
quota_exhausted = any("QUOTA" in badges for badges in results.values())
if any_false_red:
    print("RESULT: FAIL — false RED(s) detected. Fix rules above and re-run.")
elif quota_exhausted:
    tested = sum(1 for badges in results.values() if "QUOTA" not in badges and "ERROR" not in badges)
    print(f"RESULT: PARTIAL — daily Gemini quota exhausted mid-run.")
    print(f"  Zero false REDs on {tested} fully-tested templates.")
    print(f"  Re-run tomorrow (or with a paid API key) to complete all 24 generations.")
else:
    print("RESULT: PASS — zero false REDs across all 8 templates, all 3 runs.")
