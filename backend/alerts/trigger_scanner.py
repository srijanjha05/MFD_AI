import logging
from dataclasses import dataclass
from datetime import date, datetime, timezone

from backend.core.settings_helper import (
    is_blackout_date,
    is_channel_enabled,
    is_frequency_cap_reached,
)
from backend.db.supabase_client import get_supabase

logger = logging.getLogger(__name__)

# Date-based triggers fire when the relevant date is this many days
# (inclusive) away from the target offset, e.g. MANDATE_EXPIRY_30 fires
# for mandate_expiry between today+28 and today+32.
TOLERANCE_DAYS = 2


@dataclass
class TriggerEvent:
    client_id: str
    client_name: str
    mfd_id: str
    trigger_type: str
    priority: int
    relevant_data: dict
    detected_at: str


def _days_until(target: date, today: date) -> int:
    return (target - today).days


def _matches(days_until: int, target_days: int) -> bool:
    return abs(days_until - target_days) <= TOLERANCE_DAYS


class TriggerScanner:
    def __init__(self):
        self.supabase = get_supabase()

    def scan(self) -> list["TriggerEvent"]:
        today = date.today()
        now_iso = datetime.now(timezone.utc).isoformat()

        rows = (
            self.supabase.table("portfolios")
            .select("*, clients(*, mfd_records(*))")
            .execute()
        ).data

        events: list[TriggerEvent] = []
        type_counts: dict[str, int] = {}

        # Caches keyed by mfd_id since all rows share the same MFD in dev data.
        blackout_cache: dict[str, bool] = {}
        channel_warned: set[tuple] = set()

        for row in rows:
            client = row.get("clients")
            if not client:
                continue
            mfd = client.get("mfd_records")
            if not mfd:
                continue

            client_id = client["id"]
            mfd_id = client["mfd_id"]
            client_name = client["name"]
            arn = mfd["arn"]
            mfd_name = mfd["name"]

            if mfd_id not in blackout_cache:
                blackout_cache[mfd_id] = is_blackout_date(mfd_id, today)

            if blackout_cache[mfd_id]:
                continue

            if is_frequency_cap_reached(mfd_id, client_id):
                continue

            channel = client.get("preferred_channel")
            warn_key = (mfd_id, channel)
            if channel and not is_channel_enabled(mfd_id, channel) and warn_key not in channel_warned:
                logger.warning(
                    "[TriggerScanner] Channel '%s' is disabled for mfd %s — "
                    "triggers for client %s will still be queued (dispatch-time decision)",
                    channel, mfd_id, client_name,
                )
                channel_warned.add(warn_key)

            fired_types: set[str] = set()

            def add_event(trigger_type: str, priority: int, relevant_data: dict):
                if trigger_type in fired_types:
                    return
                fired_types.add(trigger_type)
                events.append(TriggerEvent(
                    client_id=client_id,
                    client_name=client_name,
                    mfd_id=mfd_id,
                    trigger_type=trigger_type,
                    priority=priority,
                    relevant_data=relevant_data,
                    detected_at=now_iso,
                ))
                type_counts[trigger_type] = type_counts.get(trigger_type, 0) + 1

            sip_status = row.get("sip_status")

            # SIP_BOUNCE
            if sip_status == "bounced":
                add_event("SIP_BOUNCE", 1, {
                    "client_name": client_name,
                    "fund_name": row["fund_name"],
                    "sip_amount": row["sip_amount"],
                    "sip_date": row["sip_date"],
                    "arn": arn,
                    "mfd_name": mfd_name,
                })

            # MANDATE_EXPIRY_60 / _30 / _7
            # Only meaningful when there is an active mandate to renew.
            mandate_expiry = row.get("mandate_expiry")
            if mandate_expiry and sip_status in ("active", "bounced"):
                mandate_date = date.fromisoformat(mandate_expiry)
                days_until = _days_until(mandate_date, today)
                mandate_data = {
                    "client_name": client_name,
                    "fund_name": row["fund_name"],
                    "mandate_expiry": mandate_date.strftime("%d %b %Y"),
                    "days_until_expiry": days_until,
                    "arn": arn,
                    "mfd_name": mfd_name,
                }
                if _matches(days_until, 7):
                    add_event("MANDATE_EXPIRY_7", 1, mandate_data)
                elif _matches(days_until, 30):
                    add_event("MANDATE_EXPIRY_30", 1, mandate_data)
                elif _matches(days_until, 60):
                    add_event("MANDATE_EXPIRY_60", 2, mandate_data)

            # SIP_ANNIVERSARY
            investment_date = row.get("investment_date")
            if investment_date and sip_status == "active":
                inv_date = date.fromisoformat(investment_date)
                if (
                    inv_date.month == today.month
                    and inv_date.day == today.day
                    and inv_date.year < today.year
                ):
                    current_value = row["current_value"]
                    invested_amount = row["invested_amount"]
                    add_event("SIP_ANNIVERSARY", 2, {
                        "client_name": client_name,
                        "fund_name": row["fund_name"],
                        "xirr": row["xirr"],
                        "current_value": current_value,
                        "invested_amount": invested_amount,
                        "investment_date": investment_date,
                        "years_completed": today.year - inv_date.year,
                        "gain_amount": round(float(current_value) - float(invested_amount), 2),
                        "arn": arn,
                        "mfd_name": mfd_name,
                    })

            # KYC_EXPIRY_90 / _30 / _7 — applies regardless of SIP status
            kyc_expiry = row.get("kyc_expiry")
            if kyc_expiry:
                kyc_date = date.fromisoformat(kyc_expiry)
                days_until_kyc = _days_until(kyc_date, today)
                kyc_data = {
                    "client_name": client_name,
                    "kyc_expiry": kyc_date.strftime("%d %b %Y"),
                    "days_until_expiry": days_until_kyc,
                    "arn": arn,
                    "mfd_name": mfd_name,
                }
                if _matches(days_until_kyc, 7):
                    add_event("KYC_EXPIRY_7", 1, kyc_data)
                elif _matches(days_until_kyc, 30):
                    add_event("KYC_EXPIRY_30", 2, kyc_data)
                elif _matches(days_until_kyc, 90):
                    add_event("KYC_EXPIRY_90", 3, kyc_data)

                # FATCA_RENEWAL stub — proxy for "no FATCA flag on record"
                pan = client.get("pan") or ""
                if days_until_kyc < 90 and pan and pan[-1].isdigit():
                    add_event("FATCA_RENEWAL", 2, {
                        "client_name": client_name,
                        "kyc_expiry": kyc_date.strftime("%d %b %Y"),
                        "arn": arn,
                        "mfd_name": mfd_name,
                    })

            # NOMINATION_NUDGE stub — proxy for "fully onboarded, no nudge yet"
            current_value = row.get("current_value")
            if (
                current_value is not None
                and float(current_value) > 100000
                and client.get("onboarding_step") == 7
            ):
                add_event("NOMINATION_NUDGE", 3, {
                    "client_name": client_name,
                    "current_value": current_value,
                    "arn": arn,
                    "mfd_name": mfd_name,
                })

            # GOAL_MILESTONE_25 / _50 / _75 / _100 — only the highest matching band
            goal_current_percent = row.get("goal_current_percent")
            if goal_current_percent is not None:
                goal_current_percent = float(goal_current_percent)
                for milestone in (100, 75, 50, 25):
                    if milestone <= goal_current_percent < milestone + 5:
                        add_event(f"GOAL_MILESTONE_{milestone}", 2, {
                            "client_name": client_name,
                            "goal_name": row.get("goal_name"),
                            "goal_current_percent": goal_current_percent,
                            "current_value": current_value,
                            "goal_target": row.get("goal_target"),
                            "milestone": milestone,
                            "arn": arn,
                            "mfd_name": mfd_name,
                        })
                        break

            # DRAWDOWN_WARNING
            invested_amount = row.get("invested_amount")
            if invested_amount and current_value is not None:
                invested_amount = float(invested_amount)
                current_value_f = float(current_value)
                if current_value_f < invested_amount * 0.85:
                    add_event("DRAWDOWN_WARNING", 1, {
                        "client_name": client_name,
                        "fund_name": row["fund_name"],
                        "current_value": current_value_f,
                        "invested_amount": invested_amount,
                        "xirr": row.get("xirr"),
                        "drawdown_percent": round((1 - current_value_f / invested_amount) * 100, 1),
                        "arn": arn,
                        "mfd_name": mfd_name,
                    })

            # GOAL_AT_RISK
            goal_horizon_years = row.get("goal_horizon_years")
            if investment_date and goal_current_percent is not None and goal_horizon_years:
                goal_horizon_years = float(goal_horizon_years)
                years_elapsed = (today - date.fromisoformat(investment_date)).days / 365.25
                expected_percent = min((years_elapsed / goal_horizon_years) * 100, 100)

                if (
                    years_elapsed > 0
                    and goal_current_percent < 100
                    and goal_current_percent < (expected_percent - 15)
                ):
                    remaining_years = max(goal_horizon_years - years_elapsed, 0.5)
                    goal_target = float(row.get("goal_target") or 0)
                    shortfall_rupees = goal_target * (expected_percent - goal_current_percent) / 100
                    recommended_sip_topup = round(shortfall_rupees / (remaining_years * 12) / 100) * 100

                    add_event("GOAL_AT_RISK", 2, {
                        "client_name": client_name,
                        "goal_name": row.get("goal_name"),
                        "goal_current_percent": goal_current_percent,
                        "expected_percent": round(expected_percent, 1),
                        "recommended_sip_topup": recommended_sip_topup,
                        "arn": arn,
                        "mfd_name": mfd_name,
                    })

        events.sort(key=lambda e: e.priority)

        logger.info(
            "[TriggerScanner] Scan complete. Found %d triggers: %s",
            len(events), type_counts,
        )

        return events
