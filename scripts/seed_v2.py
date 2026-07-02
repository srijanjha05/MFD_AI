"""
Seed V2: populate rm_records, mfd_accounts, usage_records for the
CE Internal RM Platform with the exact segment distribution required
for EngagementScanner testing.

Run from project root:
    python scripts/seed_v2.py

Idempotent — safe to re-run.
"""

import os
import random
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

random.seed(42)

_url = os.environ["SUPABASE_URL"]
_key = os.environ.get("SUPABASE_SERVICE_KEY") or os.environ["SUPABASE_KEY"]
if "service_role" not in _key:
    print("⚠️  SUPABASE_SERVICE_KEY not set — falling back to anon key (may fail on RLS).")
    print("   Add SUPABASE_SERVICE_KEY to .env (Project Settings → API → service_role secret).")

supabase = create_client(_url, _key)
NOW = datetime.now(timezone.utc)
TODAY = date.today()


def _dt_ago(days: int) -> datetime:
    return NOW - timedelta(days=days)


def _date_from_now(days: int) -> date:
    return TODAY + timedelta(days=days)


def _rand_dt_ago(lo: int, hi: int) -> datetime:
    return _dt_ago(random.randint(lo, hi))


def _rand_date_from_now(lo: int, hi: int) -> date:
    return _date_from_now(random.randint(lo, hi))


# ── RM Records ───────────────────────────────────────────────────────────────

RM_DATA = [
    {
        "employee_id": "CE-RM-001",
        "rm_name": "Rajesh Kapoor",
        "team": "Mumbai Central",
        "manager": "Sales Lead — West",
        "brand_tone": "professional, warm",
        "language_preference": "english",
        "linkedin_handle": "rajesh-kapoor-ce",
        "territory": "Mumbai Central",
        "disclaimer_template": "Compoundexpress | Internal RM Tool",
    },
    {
        "employee_id": "CE-RM-002",
        "rm_name": "Priya Mehta",
        "team": "Mumbai Central",
        "manager": "Sales Lead — West",
        "brand_tone": "professional, warm",
        "language_preference": "english",
        "linkedin_handle": "priya-mehta-ce",
        "territory": "Mumbai Central",
        "disclaimer_template": "Compoundexpress | Internal RM Tool",
    },
    {
        "employee_id": "CE-RM-003",
        "rm_name": "Amit Sharma",
        "team": "Delhi NCR",
        "manager": "Sales Lead — North",
        "brand_tone": "professional, warm",
        "language_preference": "english",
        "linkedin_handle": "amit-sharma-ce",
        "territory": "Delhi NCR",
        "disclaimer_template": "Compoundexpress | Internal RM Tool",
    },
    {
        "employee_id": "CE-RM-004",
        "rm_name": "Sunita Verma",
        "team": "Delhi NCR",
        "manager": "Sales Lead — North",
        "brand_tone": "professional, warm",
        "language_preference": "english",
        "linkedin_handle": "sunita-verma-ce",
        "territory": "Delhi NCR",
        "disclaimer_template": "Compoundexpress | Internal RM Tool",
    },
    {
        "employee_id": "CE-RM-005",
        "rm_name": "Vikram Nair",
        "team": "Bangalore South",
        "manager": "Sales Lead — South",
        "brand_tone": "professional, warm",
        "language_preference": "english",
        "linkedin_handle": "vikram-nair-ce",
        "territory": "Bangalore South",
        "disclaimer_template": "Compoundexpress | Internal RM Tool",
    },
]

supabase.table("rm_records").upsert(RM_DATA, on_conflict="employee_id").execute()

rm_rows = supabase.table("rm_records").select("id, employee_id").execute().data
rm_id_map = {r["employee_id"]: r["id"] for r in rm_rows}


# ── MFD business names — 10 per RM, 50 total ────────────────────────────────

MFD_NAMES = [
    # RM-001
    "Sharma Wealth Advisors",        "Pinnacle Financial Services",
    "Mehta Capital Advisors",        "Summit Investment Partners",
    "Patel Wealth Management",       "Horizon Asset Management",
    "Agarwal Securities",            "Gupta Financial Planners",
    "Verma Investment Solutions",    "Apex Capital Advisors",
    # RM-002
    "Joshi Wealth Consultants",      "Reddy Financial Services",
    "Sterling Capital Management",   "Nair Investment Partners",
    "Catalyst Wealth Advisors",      "Iyer Asset Management",
    "Trivedi Financial Solutions",   "Beacon Capital Services",
    "Kulkarni Wealth Management",    "Sovereign Investment Advisors",
    # RM-003
    "Menon Financial Services",      "Prestige Capital Advisors",
    "Bose Wealth Solutions",         "Nexus Investment Partners",
    "Rao Financial Planning",        "Zenith Capital Management",
    "Desai Wealth Advisors",         "Prime Financial Services",
    "Pillai Investment Solutions",   "Ascent Capital Advisors",
    # RM-004
    "Saxena Wealth Management",      "Foresight Financial Services",
    "Chopra Asset Management",       "True North Investment Partners",
    "Malhotra Capital Advisors",     "Alpha Wealth Advisors",
    "Bhatia Investment Services",    "Prudent Financial Planning",
    "Khanna Capital Solutions",      "Core Alpha Asset Management",
    # RM-005
    "Singh Wealth Partners",         "Wealth Bridge Financial Services",
    "Kapoor Investment Solutions",   "Capital Edge Advisors",
    "Tripathi Wealth Management",    "Sirohi Financial Services",
    "Frontier Capital Advisors",     "BlueStar Wealth Partners",
    "ClearPath Investment Solutions", "Narayanan Wealth Management",
]

AI_SEARCH_POOL = [
    "XIRR calculation", "SIP top-up rules", "tax saving funds",
    "NFT minting steps", "compliance checklist", "client onboarding flow",
    "fund comparison tool", "goal tracking dashboard",
]
CHANNELS = ["email", "whatsapp"]
EMAIL_DOMAINS = ["gmail.com", "outlook.com", "rediffmail.com", "yahoo.com"]

RM_KEYS = ["CE-RM-001", "CE-RM-002", "CE-RM-003", "CE-RM-004", "CE-RM-005"]

# Within each RM's block of 10:
# index 0-1 → dormant-14    (14-27 days since last login, active)
# index 2   → dormant-28    (28-60 days since last login, active)
# index 3   → payment_risk  (payment_failed, last login <7 days, renewal <7 days)
# index 4   → trial         (trial tier, last login <2 days)
# index 5-9 → healthy       (active, varied tier, last login <13 days)

mfd_rows = []
usage_rows = []

for rm_idx, rm_key in enumerate(RM_KEYS):
    rm_id = rm_id_map[rm_key]
    block_names = MFD_NAMES[rm_idx * 10 : rm_idx * 10 + 10]

    for local_idx, mfd_name in enumerate(block_names):
        global_idx = rm_idx * 10 + local_idx
        mfd_code = f"MFD-{global_idx + 1:05d}"

        slug = "".join(c for c in mfd_name.lower() if c.isalpha())[:10]
        email = f"contact@{slug}.{random.choice(EMAIL_DOMAINS)}"
        mobile = f"9{random.randint(100000000, 999999999)}"

        onboarding_started = _rand_dt_ago(30, 730)

        # Per-segment values
        if local_idx < 2:
            last_login = _rand_dt_ago(14, 27)
            sub_status = "active"
            sub_tier = random.choice(["basic", "pro"])
            renewal_date = _rand_date_from_now(30, 180)
            ai_used = random.choice([True, False])
            nft_used = random.choice([True, False])
            usage = {
                "login_count_7d": 0,
                "login_count_14d": random.randint(0, 1),
                "login_count_28d": random.randint(2, 4),
                "transaction_count_7d": 0,
                "ai_usage_count_7d": 0,
                "nft_usage_count_7d": 0,
                "has_used_ai_assistant": ai_used,
                "has_used_nft_feature": nft_used,
                "feature_adoption_score": random.randint(20, 55),
                "support_tickets_count": random.randint(0, 3),
                "top_ai_search_queries": (
                    random.sample(AI_SEARCH_POOL, random.randint(1, 3)) if ai_used else []
                ),
            }

        elif local_idx == 2:
            last_login = _rand_dt_ago(28, 60)
            sub_status = "active"
            sub_tier = random.choice(["basic", "pro"])
            renewal_date = _rand_date_from_now(30, 180)
            ai_used = random.choice([True, False])
            nft_used = random.choice([True, False])
            usage = {
                "login_count_7d": 0,
                "login_count_14d": 0,
                "login_count_28d": random.randint(0, 1),
                "transaction_count_7d": 0,
                "ai_usage_count_7d": 0,
                "nft_usage_count_7d": 0,
                "has_used_ai_assistant": ai_used,
                "has_used_nft_feature": nft_used,
                "feature_adoption_score": random.randint(10, 40),
                "support_tickets_count": random.randint(0, 2),
                "top_ai_search_queries": (
                    random.sample(AI_SEARCH_POOL, random.randint(1, 2)) if ai_used else []
                ),
            }

        elif local_idx == 3:
            last_login = _rand_dt_ago(0, 7)
            sub_status = "payment_failed"
            sub_tier = random.choice(["basic", "pro"])
            renewal_date = _rand_date_from_now(1, 7)
            ai_used = random.choice([True, False])
            nft_used = random.choice([True, False])
            lc7 = random.randint(3, 8)
            usage = {
                "login_count_7d": lc7,
                "login_count_14d": lc7 + random.randint(2, 5),
                "login_count_28d": lc7 + random.randint(6, 12),
                "transaction_count_7d": random.randint(1, 5),
                "ai_usage_count_7d": random.randint(1, 8),
                "nft_usage_count_7d": random.randint(0, 4),
                "has_used_ai_assistant": ai_used,
                "has_used_nft_feature": nft_used,
                "feature_adoption_score": random.randint(40, 75),
                "support_tickets_count": random.randint(0, 3),
                "top_ai_search_queries": (
                    random.sample(AI_SEARCH_POOL, random.randint(1, 3)) if ai_used else []
                ),
            }

        elif local_idx == 4:
            last_login = _rand_dt_ago(0, 2)
            sub_status = "trial"
            sub_tier = "trial"
            renewal_date = _rand_date_from_now(7, 30)
            lc7 = random.randint(8, 15)
            usage = {
                "login_count_7d": lc7,
                "login_count_14d": lc7 + random.randint(3, 8),
                "login_count_28d": lc7 + random.randint(10, 20),
                "transaction_count_7d": random.randint(5, 10),
                "ai_usage_count_7d": random.randint(10, 25),
                "nft_usage_count_7d": random.randint(5, 15),
                "has_used_ai_assistant": True,
                "has_used_nft_feature": True,
                "feature_adoption_score": random.randint(80, 95),
                "support_tickets_count": random.randint(0, 2),
                "top_ai_search_queries": random.sample(AI_SEARCH_POOL, random.randint(2, 3)),
            }

        else:
            last_login = _rand_dt_ago(0, 13)
            sub_status = "active"
            sub_tier = random.choice(["basic", "pro", "enterprise"])
            renewal_date = _rand_date_from_now(10, 180)
            onboarding_started = _rand_dt_ago(30, 730)
            ai_used = random.choice([True, False])
            nft_used = random.choice([True, False])
            lc7 = random.randint(1, 10)
            lc14 = lc7 + random.randint(1, 5)
            lc28 = lc14 + random.randint(1, 8)
            usage = {
                "login_count_7d": lc7,
                "login_count_14d": lc14,
                "login_count_28d": lc28,
                "transaction_count_7d": random.randint(0, 8),
                "ai_usage_count_7d": random.randint(0, 10) if ai_used else 0,
                "nft_usage_count_7d": random.randint(0, 5) if nft_used else 0,
                "has_used_ai_assistant": ai_used,
                "has_used_nft_feature": nft_used,
                "feature_adoption_score": random.randint(30, 90),
                "support_tickets_count": random.randint(0, 3),
                "top_ai_search_queries": (
                    random.sample(AI_SEARCH_POOL, random.randint(0, 3)) if ai_used else []
                ),
            }

        mfd_rows.append({
            "rm_id": rm_id,
            "mfd_name": mfd_name,
            "mfd_code": mfd_code,
            "mobile": mobile,
            "email": email,
            "language_preference": "english",
            "preferred_channel": random.choice(CHANNELS),
            "opted_out": False,
            "engagement_score": random.randint(20, 90),
            "onboarding_step": random.randint(0, 4),
            "onboarding_started_at": onboarding_started.isoformat(),
            "subscription_tier": sub_tier,
            "subscription_status": sub_status,
            "last_login_at": last_login.isoformat(),
            "subscription_renewal_date": renewal_date.isoformat(),
        })

        usage_rows.append((mfd_code, onboarding_started, usage))


# Upsert mfd_accounts
supabase.table("mfd_accounts").upsert(mfd_rows, on_conflict="mfd_code").execute()

# Fetch IDs keyed by mfd_code
mfd_id_map = {
    r["mfd_code"]: r["id"]
    for r in supabase.table("mfd_accounts").select("id, mfd_code").execute().data
}

# Upsert usage_records (1 per MFD, conflict on client_id + usage_record_ref)
usage_inserts = []
for mfd_code, onboarding_started, u in usage_rows:
    client_id = mfd_id_map[mfd_code]
    usage_record_ref = f"UR-{mfd_code}"
    usage_inserts.append({
        "client_id": client_id,
        "usage_record_ref": usage_record_ref,
        "onboarded_date": onboarding_started.date().isoformat(),
        "platform_engagement_status": "active",
        "feature_used": "platform",
        "platform_module": "core",
        **u,
    })

supabase.table("usage_records").upsert(
    usage_inserts, on_conflict="client_id,usage_record_ref"
).execute()


# ── Verification summary ──────────────────────────────────────────────────────

print("✅ Seeded 5 RMs")
print("✅ Seeded 50 MFD accounts + 50 usage records")
print("   - Login dormant 14+ days: 10")
print("   - Login dormant 28+ days: 5")
print("   - Payment risk: 5")
print("   - High engagement, not paying: 5")
print("   - Healthy/varied: 25")


# ── Transaction dormancy top-up ───────────────────────────────────────────────

def seed_transaction_dormancy_cases():
    """
    Adjusts 7 healthy MFD accounts to guarantee testable transaction dormancy cases.
    These accounts are still actively logging in (last_login_at < 5 days ago)
    but have not transacted for 14-60 days — the distinct signal EngagementScanner targets.

    Accounts chosen by index from the healthy pool (local_idx 5-9 per RM block)
    to avoid overlap with dormant/payment-risk/trial segments.
    """
    # 4 MFDs: transaction dormant 14-29 days
    tx_dormant_14 = [
        ("MFD-00006", "Horizon Asset Management",   14),
        ("MFD-00007", "Agarwal Securities",         17),
        ("MFD-00008", "Gupta Financial Planners",   21),
        ("MFD-00009", "Verma Investment Solutions", 25),
    ]
    # 3 MFDs: transaction dormant 30+ days
    tx_dormant_30 = [
        ("MFD-00010", "Apex Capital Advisors",       30),
        ("MFD-00016", "Iyer Asset Management",       45),
        ("MFD-00017", "Trivedi Financial Solutions", 60),
    ]

    mfd_rows = supabase.table("mfd_accounts").select("id,mfd_code").execute().data
    mfd_id_map = {r["mfd_code"]: r["id"] for r in mfd_rows}

    names_14 = []
    names_30 = []

    for i, (mfd_code, mfd_name, days_since_tx) in enumerate(tx_dormant_14):
        client_id = mfd_id_map[mfd_code]
        last_login = _dt_ago(i + 1)  # 1,2,3,4 days ago — well within active range
        last_tx_date = TODAY - timedelta(days=days_since_tx)
        supabase.table("mfd_accounts").update(
            {"last_login_at": last_login.isoformat()}
        ).eq("mfd_code", mfd_code).execute()
        supabase.table("usage_records").update(
            {"last_transaction_date": last_tx_date.isoformat()}
        ).eq("client_id", client_id).execute()
        names_14.append(mfd_name)

    for i, (mfd_code, mfd_name, days_since_tx) in enumerate(tx_dormant_30):
        client_id = mfd_id_map[mfd_code]
        last_login = _dt_ago(i + 1)  # 1,2,3 days ago
        last_tx_date = TODAY - timedelta(days=days_since_tx)
        supabase.table("mfd_accounts").update(
            {"last_login_at": last_login.isoformat()}
        ).eq("mfd_code", mfd_code).execute()
        supabase.table("usage_records").update(
            {"last_transaction_date": last_tx_date.isoformat()}
        ).eq("client_id", client_id).execute()
        names_30.append(mfd_name)

    print("✅ Transaction dormancy test cases seeded:")
    print(f"   - Transaction dormant 14-29 days (4 MFDs): {', '.join(names_14)}")
    print(f"   - Transaction dormant 30+ days (3 MFDs): {', '.join(names_30)}")


def seed_follow_status():
    """
    Seeds follow_status rows for all 50 mfd_accounts across 4 platforms.
    Uses UPSERT on (mfd_account_id, platform) unique constraint.
    Distribution:
      - Most MFDs: is_following = false on all 4 platforms (40 MFDs)
      - 5 MFDs: is_following = true on linkedin only (simulates some already follow)
      - 5 MFDs: is_following = true on instagram only
    This gives Day 15's follow-prompt generator something to filter against.
    """
    PLATFORMS = ["linkedin", "instagram", "twitter", "youtube"]

    mfd_rows = supabase.table("mfd_accounts").select("id,mfd_code").order("mfd_code").execute().data
    mfd_ids = [r["id"] for r in mfd_rows]

    linkedin_followers = set(mfd_ids[0:5])
    instagram_followers = set(mfd_ids[5:10])

    rows = []
    for mfd_id in mfd_ids:
        for platform in PLATFORMS:
            is_following = (
                (platform == "linkedin" and mfd_id in linkedin_followers)
                or (platform == "instagram" and mfd_id in instagram_followers)
            )
            rows.append({
                "mfd_account_id": mfd_id,
                "platform": platform,
                "is_following": is_following,
            })

    supabase.table("follow_status").upsert(rows, on_conflict="mfd_account_id,platform").execute()

    print("✅ Seeded follow_status:")
    print(f"   - {len(rows)} rows total ({len(mfd_ids)} MFDs × {len(PLATFORMS)} platforms)")
    print(f"   - Already following linkedin: {len(linkedin_followers)} MFDs")
    print(f"   - Already following instagram: {len(instagram_followers)} MFDs")
    print("   - Already following twitter: 0 MFDs")
    print("   - Already following youtube: 0 MFDs")


seed_transaction_dormancy_cases()
seed_follow_status()
