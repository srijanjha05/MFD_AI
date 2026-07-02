import logging
from dataclasses import dataclass
from datetime import date, datetime, timezone

from backend.db.supabase_client import get_supabase

logger = logging.getLogger(__name__)


@dataclass
class EngagementEvent:
    mfd_account_id: str
    mfd_name: str
    rm_id: str
    rm_name: str
    trigger_type: str
    priority: int
    relevant_data: dict
    detected_at: str


class EngagementScanner:
    def scan(self) -> list[EngagementEvent]:
        supabase = get_supabase()
        today = date.today()
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()

        # Pull configured thresholds from platform settings
        settings_rows = (
            supabase.table("settings")
            .select(
                "dormancy_threshold_days,transaction_dormancy_threshold_days,"
                "feature_adoption_gap_days,payment_risk_enabled,"
                "using_not_paying_login_threshold,using_not_paying_ai_threshold"
            )
            .eq("settings_key", "platform_default")
            .limit(1)
            .execute()
            .data
        )
        if settings_rows:
            login_thresholds = sorted(settings_rows[0].get("dormancy_threshold_days") or [7, 14, 28])
            tx_thresholds = sorted(settings_rows[0].get("transaction_dormancy_threshold_days") or [14, 30])
            feature_adoption_gap_days = settings_rows[0].get("feature_adoption_gap_days") or 30
            payment_risk_enabled = settings_rows[0].get("payment_risk_enabled")
            if payment_risk_enabled is None:
                payment_risk_enabled = True
            using_not_paying_login_threshold = settings_rows[0].get("using_not_paying_login_threshold") or 5
            using_not_paying_ai_threshold = settings_rows[0].get("using_not_paying_ai_threshold") or 5
        else:
            login_thresholds = [7, 14, 28]
            tx_thresholds = [14, 30]
            feature_adoption_gap_days = 30
            payment_risk_enabled = True
            using_not_paying_login_threshold = 5
            using_not_paying_ai_threshold = 5

        t_l0, t_l1, t_l2 = login_thresholds[0], login_thresholds[1], login_thresholds[2]
        t_tx0, t_tx1 = tx_thresholds[0], tx_thresholds[1]

        # Fetch data — sequential queries merged in Python (simpler than PostgREST joins)
        mfd_rows = (
            supabase.table("mfd_accounts")
            .select(
                "id,mfd_name,rm_id,last_login_at,onboarding_started_at,"
                "subscription_status,subscription_renewal_date,subscription_tier"
            )
            .execute()
            .data
        )
        usage_rows = (
            supabase.table("usage_records")
            .select(
                "client_id,last_transaction_date,has_used_ai_assistant,"
                "has_used_nft_feature,login_count_7d,ai_usage_count_7d"
            )
            .execute()
            .data
        )
        rm_rows = (
            supabase.table("rm_records")
            .select("id,rm_name")
            .execute()
            .data
        )

        usage_map = {r["client_id"]: r for r in usage_rows}
        rm_map = {r["id"]: r["rm_name"] for r in rm_rows}

        events: list[EngagementEvent] = []
        type_counts: dict[str, int] = {}

        for mfd in mfd_rows:
            mfd_account_id = mfd["id"]
            mfd_name = mfd["mfd_name"]
            rm_id = mfd["rm_id"]
            rm_name = rm_map.get(rm_id, "Unknown RM")
            last_login_at = mfd.get("last_login_at")
            usage = usage_map.get(mfd_account_id)

            # FEATURE_ADOPTION_GAP — one event per missing feature
            onboarding_started_at = mfd.get("onboarding_started_at")
            if onboarding_started_at and usage:
                onboarded = datetime.fromisoformat(onboarding_started_at)
                if onboarded.tzinfo is None:
                    onboarded = onboarded.replace(tzinfo=timezone.utc)
                days_since_onboarding = (now - onboarded).days

                if days_since_onboarding >= feature_adoption_gap_days:
                    missing_features = []
                    if not usage.get("has_used_ai_assistant"):
                        missing_features.append("ai_assistant")
                    if not usage.get("has_used_nft_feature"):
                        missing_features.append("nft_feature")

                    for feature_key in missing_features:
                        feature_name = "AI Assistant" if feature_key == "ai_assistant" else "NFT feature"
                        events.append(EngagementEvent(
                            mfd_account_id=mfd_account_id,
                            mfd_name=mfd_name,
                            rm_id=rm_id,
                            rm_name=rm_name,
                            trigger_type="FEATURE_ADOPTION_GAP",
                            priority=3,
                            relevant_data={
                                "mfd_name": mfd_name,
                                "rm_name": rm_name,
                                "feature_name": feature_name,
                                "days_since_onboarding": days_since_onboarding,
                            },
                            detected_at=now_iso,
                        ))
                        type_counts["FEATURE_ADOPTION_GAP"] = type_counts.get("FEATURE_ADOPTION_GAP", 0) + 1

            # PAYMENT_RISK
            if payment_risk_enabled:
                subscription_status = mfd.get("subscription_status")
                is_payment_failed = subscription_status == "payment_failed"
                renewal_date_str = mfd.get("subscription_renewal_date")
                days_until_renewal = None
                if renewal_date_str:
                    renewal_date = date.fromisoformat(renewal_date_str)
                    days_until_renewal = (renewal_date - today).days

                renewal_imminent = (
                    days_until_renewal is not None
                    and 0 <= days_until_renewal <= 7
                )

                if is_payment_failed or renewal_imminent:
                    events.append(EngagementEvent(
                        mfd_account_id=mfd_account_id,
                        mfd_name=mfd_name,
                        rm_id=rm_id,
                        rm_name=rm_name,
                        trigger_type="PAYMENT_RISK",
                        priority=1,
                        relevant_data={
                            "mfd_name": mfd_name,
                            "rm_name": rm_name,
                            "days_until_renewal": days_until_renewal,
                            "renewal_date": (
                                date.fromisoformat(renewal_date_str).strftime("%d %b %Y")
                                if renewal_date_str else None
                            ),
                            "is_payment_failed": is_payment_failed,
                        },
                        detected_at=now_iso,
                    ))
                    type_counts["PAYMENT_RISK"] = type_counts.get("PAYMENT_RISK", 0) + 1

            # USING_NOT_PAYING
            if usage and mfd.get("subscription_tier") == "trial":
                login_count_7d = usage.get("login_count_7d") or 0
                ai_usage_count_7d = usage.get("ai_usage_count_7d") or 0
                if (
                    login_count_7d >= using_not_paying_login_threshold
                    and ai_usage_count_7d >= using_not_paying_ai_threshold
                ):
                    events.append(EngagementEvent(
                        mfd_account_id=mfd_account_id,
                        mfd_name=mfd_name,
                        rm_id=rm_id,
                        rm_name=rm_name,
                        trigger_type="USING_NOT_PAYING",
                        priority=2,
                        relevant_data={
                            "mfd_name": mfd_name,
                            "rm_name": rm_name,
                            "login_count_7d": login_count_7d,
                            "ai_usage_count_7d": ai_usage_count_7d,
                        },
                        detected_at=now_iso,
                    ))
                    type_counts["USING_NOT_PAYING"] = type_counts.get("USING_NOT_PAYING", 0) + 1

            if not last_login_at:
                continue

            last_login = datetime.fromisoformat(last_login_at)
            if last_login.tzinfo is None:
                last_login = last_login.replace(tzinfo=timezone.utc)
            days_since_login = (now - last_login).days

            # Login dormancy — only highest matching tier fires per account
            login_trigger = None
            if days_since_login >= t_l2:
                login_trigger = ("LOGIN_DORMANT_28", 1)
            elif days_since_login >= t_l1:
                login_trigger = ("LOGIN_DORMANT_14", 2)
            elif days_since_login >= t_l0:
                login_trigger = ("LOGIN_DORMANT_7", 3)

            if login_trigger:
                trigger_type, priority = login_trigger
                events.append(EngagementEvent(
                    mfd_account_id=mfd_account_id,
                    mfd_name=mfd_name,
                    rm_id=rm_id,
                    rm_name=rm_name,
                    trigger_type=trigger_type,
                    priority=priority,
                    relevant_data={
                        "mfd_name": mfd_name,
                        "rm_name": rm_name,
                        "days_since_login": days_since_login,
                        "last_login_date": last_login.strftime("%d %b %Y"),
                    },
                    detected_at=now_iso,
                ))
                type_counts[trigger_type] = type_counts.get(trigger_type, 0) + 1
                # Precedence rule: skip transaction dormancy for login-dormant accounts
                continue

            # Transaction dormancy — only if account is still actively logging in
            if not usage:
                continue

            last_tx_str = usage.get("last_transaction_date")
            if not last_tx_str:
                continue

            last_tx_date = date.fromisoformat(last_tx_str)
            days_since_tx = (today - last_tx_date).days

            tx_trigger = None
            if days_since_tx >= t_tx1:
                tx_trigger = ("TRANSACTION_DORMANT_30", 1)
            elif days_since_tx >= t_tx0:
                tx_trigger = ("TRANSACTION_DORMANT_14", 2)

            if tx_trigger:
                trigger_type, priority = tx_trigger
                events.append(EngagementEvent(
                    mfd_account_id=mfd_account_id,
                    mfd_name=mfd_name,
                    rm_id=rm_id,
                    rm_name=rm_name,
                    trigger_type=trigger_type,
                    priority=priority,
                    relevant_data={
                        "mfd_name": mfd_name,
                        "rm_name": rm_name,
                        "days_since_transaction": days_since_tx,
                    },
                    detected_at=now_iso,
                ))
                type_counts[trigger_type] = type_counts.get(trigger_type, 0) + 1

        events.sort(key=lambda e: e.priority)

        logger.info(
            "[EngagementScanner] Scan complete. Found %d events: %s",
            len(events), type_counts,
        )

        return events
