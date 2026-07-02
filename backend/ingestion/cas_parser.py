"""
CAS (Consolidated Account Statement) CSV parser and ingestion logic.
"""

import csv

from backend.db.supabase_client import get_supabase

REQUIRED_FIELDS = [
    "folio_number",
    "client_name",
    "pan",
    "fund_name",
    "invested_amount",
    "current_value",
]

NUMERIC_FIELDS = ["invested_amount", "current_value", "nav", "xirr", "sip_amount", "goal_target", "goal_current_percent"]
INT_FIELDS = ["sip_date"]
DATE_FIELDS = ["investment_date", "mandate_expiry", "kyc_expiry"]


def _clean_value(value):
    if value is None:
        return None
    value = value.strip()
    return value if value != "" else None


def parse_cas_csv(file_path: str) -> list[dict]:
    """Read a CAS-style CSV and return a list of clean dicts matching the DB schema."""
    records = []

    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row_num, row in enumerate(reader, start=2):
            cleaned = {key: _clean_value(value) for key, value in row.items()}

            missing = [field for field in REQUIRED_FIELDS if not cleaned.get(field)]
            if missing:
                raise ValueError(f"Row {row_num}: missing required field(s): {', '.join(missing)}")

            record = dict(cleaned)

            for field in NUMERIC_FIELDS:
                raw = cleaned.get(field)
                if raw is None:
                    record[field] = None
                    continue
                try:
                    record[field] = float(raw)
                except ValueError:
                    raise ValueError(f"Row {row_num}: field '{field}' must be numeric, got '{raw}'")

            for field in INT_FIELDS:
                raw = cleaned.get(field)
                if raw is None:
                    record[field] = None
                    continue
                try:
                    record[field] = int(float(raw))
                except ValueError:
                    raise ValueError(f"Row {row_num}: field '{field}' must be an integer, got '{raw}'")

            for field in DATE_FIELDS:
                record[field] = cleaned.get(field)

            record["sip_status"] = cleaned.get("sip_status") or "none"

            records.append(record)

    return records


def ingest_cas_data(records: list[dict], mfd_id: str) -> dict:
    """Upsert clients (on PAN) and portfolios (on client_id + folio_number)."""
    supabase = get_supabase()

    clients_upserted = 0
    portfolios_upserted = 0

    for record in records:
        client_data = {
            "mfd_id": mfd_id,
            "name": record["client_name"],
            "mobile": record.get("mobile"),
            "email": record.get("email"),
            "pan": record["pan"],
        }

        supabase.table("clients").upsert(client_data, on_conflict="pan").execute()
        clients_upserted += 1

        client_row = (
            supabase.table("clients")
            .select("id")
            .eq("pan", record["pan"])
            .single()
            .execute()
        )
        client_id = client_row.data["id"]

        portfolio_data = {
            "client_id": client_id,
            "folio_number": record["folio_number"],
            "fund_name": record["fund_name"],
            "amc": record.get("amc"),
            "category": record.get("category"),
            "invested_amount": record["invested_amount"],
            "current_value": record["current_value"],
            "nav": record.get("nav"),
            "xirr": record.get("xirr"),
            "sip_status": record["sip_status"],
            "sip_amount": record.get("sip_amount"),
            "sip_date": record.get("sip_date"),
            "investment_date": record.get("investment_date"),
            "goal_name": record.get("goal_name"),
            "goal_target": record.get("goal_target"),
            "goal_current_percent": record.get("goal_current_percent"),
            "mandate_expiry": record.get("mandate_expiry"),
            "kyc_expiry": record.get("kyc_expiry"),
        }

        supabase.table("portfolios").upsert(portfolio_data, on_conflict="client_id,folio_number").execute()
        portfolios_upserted += 1

    return {"clients_upserted": clients_upserted, "portfolios_upserted": portfolios_upserted}
