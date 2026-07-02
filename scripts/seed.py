"""
Seed the database with realistic mock data for local/dev testing.

Run from the project root (mfd-ai-platform/):
    python scripts/seed.py

Idempotent: uses upsert on unique columns (arn, pan, (client_id, folio_number))
so re-running this script does not create duplicates.
"""

import os
import random
import string
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.db.supabase_client import get_supabase  # noqa: E402

random.seed(42)

FIRST_NAMES = [
    "Rajesh", "Priya", "Amit", "Sunita", "Vikram", "Anjali", "Rohan", "Kavita",
    "Suresh", "Neha", "Arjun", "Pooja", "Deepak", "Meera", "Sanjay", "Ritu",
    "Manoj", "Shalini", "Ajay", "Swati", "Ramesh", "Divya", "Vikas", "Anita",
    "Rahul", "Sneha", "Karan", "Nisha", "Vijay", "Rekha", "Ashok", "Pallavi",
    "Naveen", "Geeta", "Sandeep", "Asha", "Mahesh", "Komal", "Prakash", "Lata",
    "Gaurav", "Shweta", "Vinod", "Priyanka", "Manish", "Seema", "Arvind",
    "Bhavna", "Yogesh", "Jyoti",
]

LAST_NAMES = [
    "Sharma", "Verma", "Gupta", "Kapoor", "Mehta", "Singh", "Patel", "Reddy",
    "Nair", "Iyer", "Joshi", "Chopra", "Malhotra", "Agarwal", "Bose", "Rao",
    "Desai", "Pillai", "Saxena", "Bhatia", "Kulkarni", "Menon", "Trivedi",
    "Chauhan", "Khanna",
]

EMAIL_DOMAINS = ["gmail.com", "yahoo.com", "outlook.com", "rediffmail.com"]

# fund_name -> (amc, category)
FUNDS = {
    "HDFC Mid Cap Opportunities Fund": ("HDFC Mutual Fund", "Equity - Mid Cap"),
    "SBI Bluechip Fund": ("SBI Mutual Fund", "Equity - Large Cap"),
    "Mirae Asset Large Cap Fund": ("Mirae Asset Mutual Fund", "Equity - Large Cap"),
    "Axis Long Term Equity Fund": ("Axis Mutual Fund", "Equity - ELSS"),
    "ICICI Prudential Technology Fund": ("ICICI Prudential Mutual Fund", "Equity - Sectoral/Technology"),
    "Kotak Flexi Cap Fund": ("Kotak Mahindra Mutual Fund", "Equity - Flexi Cap"),
    "Parag Parikh Flexi Cap Fund": ("PPFAS Mutual Fund", "Equity - Flexi Cap"),
    "Nippon India Small Cap Fund": ("Nippon India Mutual Fund", "Equity - Small Cap"),
    "DSP Tax Saver Fund": ("DSP Mutual Fund", "Equity - ELSS"),
    "Canara Robeco Equity Hybrid Fund": ("Canara Robeco Mutual Fund", "Hybrid - Equity Oriented"),
}
FUND_NAMES = list(FUNDS.keys())

GOAL_NAMES = ["Retirement", "Child Education", "Home Purchase", "Wealth Creation", "Emergency Fund"]

MFD_ARN = "ARN-12345"

TODAY = date.today()


def random_pan(used: set) -> str:
    while True:
        letters = "".join(random.choices(string.ascii_uppercase, k=5))
        digits = "".join(random.choices(string.digits, k=4))
        last_letter = random.choice(string.ascii_uppercase)
        pan = f"{letters}{digits}{last_letter}"
        if pan not in used:
            used.add(pan)
            return pan


def random_mobile(used: set) -> str:
    while True:
        mobile = random.choice("89") + "".join(random.choices(string.digits, k=9))
        if mobile not in used:
            used.add(mobile)
            return mobile


def random_dob() -> str:
    age = random.randint(28, 58)
    birth_year = TODAY.year - age
    birth_month = random.randint(1, 12)
    birth_day = random.randint(1, 28)
    return date(birth_year, birth_month, birth_day).isoformat()


def random_date_between(start_days_offset: int, end_days_offset: int) -> str:
    """Return an ISO date between TODAY+start_days_offset and TODAY+end_days_offset."""
    offset = random.randint(start_days_offset, end_days_offset)
    return (TODAY + timedelta(days=offset)).isoformat()


def build_clients():
    """Build the 50 client dicts and return them along with their sip_status assignments."""
    used_pans = set()
    used_mobiles = set()

    clients = []

    # Distribution: 20 conservative/email, 20 moderate/whatsapp, 10 aggressive/whatsapp
    risk_channel_plan = (
        [("conservative", "email")] * 20
        + [("moderate", "whatsapp")] * 20
        + [("aggressive", "whatsapp")] * 10
    )

    for i, (risk_profile, channel) in enumerate(risk_channel_plan):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        name = f"{first} {last}"
        pan = random_pan(used_pans)
        mobile = random_mobile(used_mobiles)
        email = f"{first.lower()}.{last.lower()}{i}@{random.choice(EMAIL_DOMAINS)}"

        clients.append({
            "name": name,
            "date_of_birth": random_dob(),
            "mobile": mobile,
            "email": email,
            "pan": pan,
            "language_preference": "english",
            "risk_profile": risk_profile,
            "preferred_channel": channel,
            "opted_out": False,
            "engagement_score": random.randint(30, 90),
            "onboarding_step": random.randint(0, 7),
        })

    return clients


def build_portfolio(client_pan: str, sip_status: str, index: int) -> dict:
    invested_amount = round(random.uniform(50000, 500000), 2)
    multiplier = random.uniform(0.85, 1.45)
    current_value = round(invested_amount * multiplier, 2)
    xirr = round(random.uniform(8.0, 22.0), 2)
    nav = round(random.uniform(10.0, 800.0), 4)
    investment_date = random_date_between(-1825, -365)
    fund_name = random.choice(FUND_NAMES)
    amc, category = FUNDS[fund_name]

    portfolio = {
        "fund_name": fund_name,
        "amc": amc,
        "category": category,
        "folio_number": f"F{100000 + index}",
        "invested_amount": invested_amount,
        "current_value": current_value,
        "xirr": xirr,
        "nav": nav,
        "sip_status": sip_status,
        "sip_amount": None,
        "sip_date": None,
        "investment_date": investment_date,
        "goal_name": random.choice(GOAL_NAMES),
        "goal_target": round(random.uniform(500000, 5000000), 2),
        "goal_current_percent": round(random.uniform(10.0, 95.0), 2),
        "mandate_expiry": random_date_between(30, 730),
        "kyc_expiry": random_date_between(60, 1095),
    }

    if sip_status in ("active", "lapsed", "bounced"):
        portfolio["sip_amount"] = round(random.uniform(2000, 10000), 2)
        portfolio["sip_date"] = random.randint(1, 28)

    return portfolio


def main():
    supabase = get_supabase()

    # 1. Upsert MFD record
    mfd_data = {
        "arn": MFD_ARN,
        "name": "Rajesh Kapoor",
        "city": "Mumbai",
        "brand_tone": "professional, warm, trustworthy",
        "language_preference": "english",
        "sebi_registration": "INA000012345",
        "disclaimer_template": (
            "Mutual fund investments are subject to market risks. "
            "Please read all scheme-related documents carefully. ARN-12345"
        ),
    }
    supabase.table("mfd_records").upsert(mfd_data, on_conflict="arn").execute()
    mfd_row = supabase.table("mfd_records").select("id").eq("arn", MFD_ARN).single().execute()
    mfd_id = mfd_row.data["id"]

    # 2. Build and upsert 50 clients
    clients = build_clients()
    for c in clients:
        c["mfd_id"] = mfd_id

    supabase.table("clients").upsert(clients, on_conflict="pan").execute()

    pans = [c["pan"] for c in clients]
    client_rows = (
        supabase.table("clients")
        .select("id,pan")
        .in_("pan", pans)
        .execute()
    )
    pan_to_client_id = {row["pan"]: row["id"] for row in client_rows.data}

    # 3. Build sip_status assignment: 10 active, 5 lapsed, 5 bounced, 30 none
    sip_plan = (
        ["active"] * 10
        + ["lapsed"] * 5
        + ["bounced"] * 5
        + ["none"] * 30
    )
    random.shuffle(sip_plan)

    portfolios = []
    for i, (c, sip_status) in enumerate(zip(clients, sip_plan)):
        portfolio = build_portfolio(c["pan"], sip_status, i)
        portfolio["client_id"] = pan_to_client_id[c["pan"]]
        portfolios.append(portfolio)

    supabase.table("portfolios").upsert(portfolios, on_conflict="client_id,folio_number").execute()

    # Summary counts
    sip_counts = {
        "active": sip_plan.count("active"),
        "lapsed": sip_plan.count("lapsed"),
        "bounced": sip_plan.count("bounced"),
        "none": sip_plan.count("none"),
    }

    print("✅ Seeded 1 MFD")
    print(f"✅ Seeded {len(clients)} clients")
    print(f"✅ Seeded {len(portfolios)} portfolios")
    print(f"   - SIP active: {sip_counts['active']}")
    print(f"   - SIP lapsed: {sip_counts['lapsed']}")
    print(f"   - SIP bounced: {sip_counts['bounced']}")
    print(f"   - SIP none: {sip_counts['none']}")

    return supabase, clients, pan_to_client_id


# ============================================================
# Day 5: Trigger test cases
#
# Picks 4 of the 50 seeded clients (by their position in the
# clients list, which is deterministic under random.seed(42))
# and overwrites specific portfolio/client fields so that
# TriggerScanner is guaranteed to detect exactly one of each
# of: SIP_BOUNCE, MANDATE_EXPIRY_30, SIP_ANNIVERSARY, KYC_EXPIRY_30.
#
# Other fields on these portfolios are reset to "safe" values
# so they don't accidentally trip extra trigger conditions, and
# onboarding_step is moved off 7 so NOMINATION_NUDGE can't fire.
# ============================================================

CLIENT_A_INDEX = 0  # SIP bounce
CLIENT_B_INDEX = 1  # Mandate expiry in 30 days
CLIENT_C_INDEX = 2  # SIP anniversary today
CLIENT_D_INDEX = 3  # KYC expiry in 28 days

SAFE_FAR_DATE_OFFSET = 500  # days — far outside any trigger tolerance window


def seed_trigger_test_cases(supabase, clients, pan_to_client_id):
    today = date.today()
    safe_future = (today + timedelta(days=SAFE_FAR_DATE_OFFSET)).isoformat()

    client_a = clients[CLIENT_A_INDEX]
    client_b = clients[CLIENT_B_INDEX]
    client_c = clients[CLIENT_C_INDEX]
    client_d = clients[CLIENT_D_INDEX]

    def folio_for(index: int) -> str:
        return f"F{100000 + index}"

    # Client A — SIP bounce
    supabase.table("portfolios").update({
        "sip_status": "bounced",
        "sip_amount": 5000,
        "sip_date": today.day,
        "mandate_expiry": safe_future,
        "kyc_expiry": safe_future,
    }).eq("client_id", pan_to_client_id[client_a["pan"]]).eq(
        "folio_number", folio_for(CLIENT_A_INDEX)
    ).execute()

    # Client B — mandate expiry in 30 days
    mandate_expiry_30 = (today + timedelta(days=30)).isoformat()
    safe_investment_date = (today - timedelta(days=400)).isoformat()
    supabase.table("portfolios").update({
        "sip_status": "active",
        "mandate_expiry": mandate_expiry_30,
        "kyc_expiry": safe_future,
        "investment_date": safe_investment_date,
    }).eq("client_id", pan_to_client_id[client_b["pan"]]).eq(
        "folio_number", folio_for(CLIENT_B_INDEX)
    ).execute()

    # Client C — SIP anniversary today
    anniversary_date = today.replace(year=today.year - 1).isoformat()
    supabase.table("portfolios").update({
        "investment_date": anniversary_date,
        "sip_status": "active",
        "xirr": 14.2,
        "current_value": 124800,
        "invested_amount": 108000,
        "mandate_expiry": safe_future,
        "kyc_expiry": safe_future,
    }).eq("client_id", pan_to_client_id[client_c["pan"]]).eq(
        "folio_number", folio_for(CLIENT_C_INDEX)
    ).execute()

    # Client D — KYC expiry in 28 days
    kyc_expiry_28 = (today + timedelta(days=28)).isoformat()
    supabase.table("portfolios").update({
        "kyc_expiry": kyc_expiry_28,
        "sip_status": "none",
        "mandate_expiry": safe_future,
    }).eq("client_id", pan_to_client_id[client_d["pan"]]).eq(
        "folio_number", folio_for(CLIENT_D_INDEX)
    ).execute()

    # Make sure none of the 4 test clients can trip NOMINATION_NUDGE
    test_client_ids = [
        pan_to_client_id[client_a["pan"]],
        pan_to_client_id[client_b["pan"]],
        pan_to_client_id[client_c["pan"]],
        pan_to_client_id[client_d["pan"]],
    ]
    for client_id in test_client_ids:
        supabase.table("clients").update({"onboarding_step": 5}).eq("id", client_id).execute()

    # Neutralize every other client (including any from earlier ingestion
    # testing) so they can't accidentally trip any Day 5 trigger conditions
    # (random mandate/KYC dates, other bounced SIPs, or onboarding_step == 7
    # with current_value > 100000).
    all_client_ids = [row["id"] for row in supabase.table("clients").select("id").execute().data]
    other_client_ids = [cid for cid in all_client_ids if cid not in test_client_ids]

    supabase.table("portfolios").update({
        "mandate_expiry": safe_future,
        "kyc_expiry": safe_future,
    }).in_("client_id", other_client_ids).execute()

    supabase.table("portfolios").update({
        "sip_status": "lapsed",
    }).eq("sip_status", "bounced").in_("client_id", other_client_ids).execute()

    supabase.table("clients").update({
        "onboarding_step": 6,
    }).eq("onboarding_step", 7).in_("id", other_client_ids).execute()

    print("✅ Trigger test cases seeded:")
    print(f"   - Client A (bounce): {client_a['name']}")
    print(f"   - Client B (mandate 30d): {client_b['name']}")
    print(f"   - Client C (anniversary): {client_c['name']}")
    print(f"   - Client D (KYC 28d): {client_d['name']}")


# ============================================================
# Day 6: Goal milestone + drawdown test cases
#
# Picks 7 more of the 50 seeded clients (indices 4-10, distinct
# from Day 5's indices 0-3) and overwrites portfolio fields so the
# TriggerScanner is guaranteed to detect exactly:
#   - 5x GOAL_MILESTONE_75 (goal_current_percent == 75.0)
#   - 2x DRAWDOWN_WARNING (current_value == invested_amount * 0.8)
#
# All other fields on these portfolios are reset to "safe" values
# so they don't accidentally trip other trigger conditions
# (mandate/KYC expiry, SIP anniversary/bounce, nomination nudge,
# goal-at-risk).
# ============================================================

GOAL_MILESTONE_INDICES = [4, 5, 6, 7, 8]
DRAWDOWN_INDICES = [9, 10]

SAFE_INVESTMENT_DATE_OFFSET = 200  # days ago — won't match today's SIP anniversary


def seed_goal_and_drawdown_test_cases(supabase, clients, pan_to_client_id):
    today = date.today()
    safe_future = (today + timedelta(days=SAFE_FAR_DATE_OFFSET)).isoformat()
    safe_investment_date = (today - timedelta(days=SAFE_INVESTMENT_DATE_OFFSET)).isoformat()

    def folio_for(index: int) -> str:
        return f"F{100000 + index}"

    common_safe_fields = {
        "mandate_expiry": safe_future,
        "kyc_expiry": safe_future,
        "investment_date": safe_investment_date,
        "sip_status": "active",
    }

    goal_milestone_names = []
    for index in GOAL_MILESTONE_INDICES:
        client = clients[index]
        client_id = pan_to_client_id[client["pan"]]
        goal_target = 1000000

        supabase.table("portfolios").update({
            **common_safe_fields,
            "goal_name": "Retirement",
            "goal_target": goal_target,
            "goal_current_percent": 75.0,
            "current_value": goal_target * 0.75,
            "invested_amount": 500000,
        }).eq("client_id", client_id).eq("folio_number", folio_for(index)).execute()

        supabase.table("clients").update({"onboarding_step": 5}).eq("id", client_id).execute()
        goal_milestone_names.append(client["name"])

    drawdown_names = []
    for index in DRAWDOWN_INDICES:
        client = clients[index]
        client_id = pan_to_client_id[client["pan"]]

        supabase.table("portfolios").update({
            **common_safe_fields,
            "goal_name": "Wealth Creation",
            "goal_target": 1000000,
            "goal_current_percent": 40.0,
            "invested_amount": 200000,
            "current_value": 160000,
            "xirr": -5.0,
        }).eq("client_id", client_id).eq("folio_number", folio_for(index)).execute()

        supabase.table("clients").update({"onboarding_step": 5}).eq("id", client_id).execute()
        drawdown_names.append(client["name"])

    print("✅ Goal + drawdown test cases seeded:")
    print(f"   - Goal milestone 75% (5 clients): {', '.join(goal_milestone_names)}")
    print(f"   - Drawdown warning (2 clients): {', '.join(drawdown_names)}")


if __name__ == "__main__":
    _supabase, _clients, _pan_to_client_id = main()
    seed_trigger_test_cases(_supabase, _clients, _pan_to_client_id)
    seed_goal_and_drawdown_test_cases(_supabase, _clients, _pan_to_client_id)
