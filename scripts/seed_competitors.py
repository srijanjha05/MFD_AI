"""
Seed Competitor Intelligence: populate competitor_records and
competitor_developments with mock monitoring data shaped exactly like
what Google News RSS / Reddit API / NewsAPI / Serper would produce, so
swapping in a real feed later is a one-line change, not a rewrite.

Run from project root:
    python scripts/seed_competitors.py

Idempotent — safe to re-run. Upserts competitor_records on competitor_name
(requires migration 015_competitor_name_unique.sql applied), and dedupes
competitor_developments on (competitor_id, summary).
"""

import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

_url = os.environ["SUPABASE_URL"]
_key = os.environ.get("SUPABASE_SERVICE_KEY") or os.environ["SUPABASE_KEY"]
if "service_role" not in _key:
    print("⚠️  SUPABASE_SERVICE_KEY not set — falling back to anon key (may fail on RLS).")
    print("   Add SUPABASE_SERVICE_KEY to .env (Project Settings → API → service_role secret).")

supabase = create_client(_url, _key)
TODAY = date.today()


def _days_ago(n: int) -> str:
    return (TODAY - timedelta(days=n)).isoformat()


COMPETITORS = [
    {
        "competitor_name": "WealthDesk",
        "category": "MFD SaaS Platform",
        "tracked_channels": [
            {"platform": "linkedin", "url": "https://linkedin.com/company/wealthdesk"},
            {"platform": "google_news", "query": "WealthDesk mutual fund"},
            {"platform": "reddit", "query": "WealthDesk site:reddit.com"},
        ],
        "last_known_feature_set": "Portfolio analytics, SIP management, client onboarding",
        "pricing_notes": "Subscription-based, ~₹2,000-5,000/month per MFD",
        "price_min": 2000, "price_max": 5000, "pricing_model": "subscription", "pricing_period": "month",
        "developments": [
            ("feature_launch", "Launched AI-powered client risk profiling tool", 120, "mock-wealthdesk-001", {}),
            ("partnership", "Announced integration with BSE StarMF for real-time NAV updates", 95, "mock-wealthdesk-002", {}),
            ("pricing_change", "Introduced new Enterprise tier at ₹8,000/month", 70, "mock-wealthdesk-003",
                {"mentioned_amount": 8000, "mentioned_amount_unit": None, "pricing_period": "month"}),
            ("feature_launch", "Released WhatsApp bot for SIP reminders", 45, "mock-wealthdesk-004", {}),
            ("funding", "Raised Series A funding of ₹15 crore", 30, "mock-wealthdesk-005",
                {"mentioned_amount": 15, "mentioned_amount_unit": "crore", "funding_round": "Series A"}),
            ("feature_launch", "Launched mobile app for iOS and Android", 14, "mock-wealthdesk-006", {}),
            ("leadership_change", "New CTO appointed from ex-Zerodha engineering team", 7, "mock-wealthdesk-007", {}),
        ],
    },
    {
        "competitor_name": "MFDConnect",
        "category": "MFD CRM and Distribution Platform",
        "tracked_channels": [
            {"platform": "linkedin", "url": "https://linkedin.com/company/mfdconnect"},
            {"platform": "google_news", "query": "MFDConnect MFD platform India"},
        ],
        "last_known_feature_set": "CRM, WhatsApp automation, compliance reporting",
        "pricing_notes": "Freemium model with paid tiers",
        "price_min": None, "price_max": None, "pricing_model": "freemium", "pricing_period": None,
        "developments": [
            ("feature_launch", "Released bulk SIP processing for large MFD books", 150, "mock-mfdconnect-001", {}),
            ("partnership", "Partnered with CAMS for direct portfolio data feed", 110, "mock-mfdconnect-002", {}),
            ("feature_launch", "Added Instagram content scheduler for MFDs", 80, "mock-mfdconnect-003", {}),
            ("pricing_change", "Removed free tier, minimum plan now ₹1,200/month", 55, "mock-mfdconnect-004",
                {"mentioned_amount": 1200, "mentioned_amount_unit": None, "pricing_period": "month"}),
            ("other", "Rebranded platform interface with new UI", 25, "mock-mfdconnect-005", {}),
            ("feature_launch", "Launched compliance checklist automation module", 8, "mock-mfdconnect-006", {}),
        ],
    },
    {
        "competitor_name": "FinEdge",
        "category": "Wealth Management Tech Platform",
        "tracked_channels": [
            {"platform": "linkedin", "url": "https://linkedin.com/company/finedge-india"},
            {"platform": "google_news", "query": "FinEdge wealth management India"},
            {"platform": "newsapi", "query": "FinEdge fintech"},
        ],
        "last_known_feature_set": "Goal-based investing, advisor dashboard, NFO tracking",
        "pricing_notes": "Enterprise pricing, direct sales",
        "price_min": None, "price_max": None, "pricing_model": "enterprise", "pricing_period": None,
        "developments": [
            ("funding", "Raised ₹40 crore Series B led by a fintech-focused VC", 170, "mock-finedge-001",
                {"mentioned_amount": 40, "mentioned_amount_unit": "crore", "funding_round": "Series B"}),
            ("feature_launch", "Launched NFO alert system with personalised recommendations", 130, "mock-finedge-002", {}),
            ("partnership", "Signed MoU with 3 major AMCs for co-branded content", 100, "mock-finedge-003", {}),
            ("feature_launch", "Released AI chatbot for investor queries", 75, "mock-finedge-004", {}),
            ("leadership_change", "Founder appointed to AMFI advisory committee", 50, "mock-finedge-005", {}),
            ("feature_launch", "Launched goal-tracking dashboard with milestone alerts", 35, "mock-finedge-006", {}),
            ("pricing_change", "Introduced pay-per-MFD model for enterprise clients", 18, "mock-finedge-007", {}),
            ("partnership", "Integrated with KFintech for real-time transaction data", 5, "mock-finedge-008", {}),
        ],
    },
    {
        "competitor_name": "AdvisorKhoj",
        "category": "MFD Research and Analytics Platform",
        "tracked_channels": [
            {"platform": "google_news", "query": "AdvisorKhoj mutual fund distributor"},
            {"platform": "reddit", "query": "AdvisorKhoj"},
        ],
        "last_known_feature_set": "Fund research, performance analytics, distributor tools",
        "pricing_notes": "Subscription model, ₹1,500-3,000/month",
        "price_min": 1500, "price_max": 3000, "pricing_model": "subscription", "pricing_period": "month",
        "developments": [
            ("feature_launch", "Added fund comparison tool with 10-year historical data", 160, "mock-advisorkhoj-001", {}),
            ("other", "Published annual MFD industry report 2025", 120, "mock-advisorkhoj-002", {}),
            ("feature_launch", "Launched distributor performance benchmarking tool", 85, "mock-advisorkhoj-003", {}),
            ("partnership", "Data partnership with Morningstar India", 60, "mock-advisorkhoj-004", {}),
            ("feature_launch", "Released tax harvesting calculator for MFD clients", 30, "mock-advisorkhoj-005", {}),
            ("other", "Hosted first national MFD conference, 500+ attendees", 10, "mock-advisorkhoj-006", {}),
        ],
    },
]


def seed_competitor(spec: dict) -> str:
    row = (
        supabase.table("competitor_records")
        .upsert(
            {
                "competitor_name": spec["competitor_name"],
                "category": spec["category"],
                "tracked_channels": spec["tracked_channels"],
                "last_known_feature_set": spec["last_known_feature_set"],
                "pricing_notes": spec["pricing_notes"],
                "price_min": spec.get("price_min"),
                "price_max": spec.get("price_max"),
                "pricing_model": spec.get("pricing_model"),
                "pricing_period": spec.get("pricing_period"),
            },
            on_conflict="competitor_name",
        )
        .execute()
        .data[0]
    )
    return row["id"]


def seed_developments(competitor_id: str, competitor_name: str, developments: list) -> int:
    existing_summaries = {
        d["summary"]
        for d in supabase.table("competitor_developments")
        .select("summary")
        .eq("competitor_id", competitor_id)
        .execute()
        .data
    }

    inserted = 0
    for development_type, summary, days_ago, slug, numbers in developments:
        if summary in existing_summaries:
            continue
        supabase.table("competitor_developments").insert(
            {
                "competitor_id": competitor_id,
                "development_type": development_type,
                "summary": summary,
                "source_url": f"https://news.google.com/articles/{slug}",
                "relevance_score": 0,
                "detected_date": _days_ago(days_ago),
                "mentioned_amount": numbers.get("mentioned_amount"),
                "mentioned_amount_unit": numbers.get("mentioned_amount_unit"),
                "funding_round": numbers.get("funding_round"),
                "pricing_period": numbers.get("pricing_period"),
            }
        ).execute()
        inserted += 1

    return inserted


def main():
    competitor_counts = {}

    for spec in COMPETITORS:
        competitor_id = seed_competitor(spec)
        seed_developments(competitor_id, spec["competitor_name"], spec["developments"])
        total = (
            supabase.table("competitor_developments")
            .select("id", count="exact")
            .eq("competitor_id", competitor_id)
            .execute()
            .count
        )
        competitor_counts[spec["competitor_name"]] = total

    total_developments = sum(competitor_counts.values())

    print(f"✅ Seeded {len(COMPETITORS)} competitors")
    print(f"✅ Seeded {total_developments} competitor developments")
    for name, count in competitor_counts.items():
        print(f"   - {name}: {count} developments")


if __name__ == "__main__":
    main()
