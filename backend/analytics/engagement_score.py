from datetime import date, datetime, timezone


def _days_since_login(mfd_account: dict) -> int | None:
    last_login_at = mfd_account.get("last_login_at")
    if not last_login_at:
        return None
    last_login = datetime.fromisoformat(last_login_at)
    if last_login.tzinfo is None:
        last_login = last_login.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - last_login).days


def _days_until_renewal(mfd_account: dict) -> int | None:
    renewal_str = mfd_account.get("subscription_renewal_date")
    if not renewal_str:
        return None
    return (date.fromisoformat(renewal_str) - date.today()).days


def _login_recency_points(mfd_account: dict) -> int:
    days = _days_since_login(mfd_account)
    if days is None:
        return 0
    if days >= 28:
        return 0
    if days >= 14:
        return 10
    if days >= 7:
        return 20
    return 30


def _login_frequency_points(usage_record: dict | None) -> int:
    count = (usage_record or {}).get("login_count_7d") or 0
    if count >= 5:
        return 20
    if count >= 2:
        return 12
    if count >= 1:
        return 5
    return 0


def _transaction_points(usage_record: dict | None) -> int:
    # transaction_count_7d is populated (defaults to 0) on every usage_record,
    # unlike last_transaction_date which is only set for a handful of seeded
    # rows — using the count keeps this signal live for every account.
    count = (usage_record or {}).get("transaction_count_7d") or 0
    if count >= 3:
        return 25
    if count >= 1:
        return 15
    return 0


def _feature_adoption_points(usage_record: dict | None) -> int:
    usage_record = usage_record or {}
    ai_uses = usage_record.get("ai_usage_count_7d") or 0
    nft_uses = usage_record.get("nft_usage_count_7d") or 0

    if ai_uses >= 1:
        ai_points = 13
    elif usage_record.get("has_used_ai_assistant"):
        ai_points = 6
    else:
        ai_points = 0

    if nft_uses >= 1:
        nft_points = 12
    elif usage_record.get("has_used_nft_feature"):
        nft_points = 6
    else:
        nft_points = 0

    return ai_points + nft_points


def _payment_penalty(mfd_account: dict) -> int:
    if mfd_account.get("subscription_status") == "payment_failed":
        return 50
    days_until_renewal = _days_until_renewal(mfd_account)
    if days_until_renewal is not None and 0 <= days_until_renewal <= 7:
        return 15
    return 0


def compute_engagement_score(mfd_account: dict, usage_record: dict | None) -> int:
    """
    Returns 0-100. Lower = worse engagement health.
    Deterministic, no LLM, no randomness — built entirely from real
    usage_records/mfd_accounts fields, not just login recency + payment
    status. Two layers:

    1. Engagement subscore (0-100), the account's actual platform activity:
       - Login recency   (0-30): days since last_login_at
       - Login frequency (0-20): login_count_7d
       - Transaction activity (0-25): transaction_count_7d
       - Feature adoption (0-25): ai_usage_count_7d / nft_usage_count_7d,
         with has_used_ai_assistant / has_used_nft_feature as a fallback
         floor for accounts that adopted a feature but didn't use it this
         specific week.

    2. Payment penalty, subtracted from the subscore:
       - payment_failed: -50
       - renewal due within 7 days (not yet failed): -15

    Payment risk is kept as a heavy penalty rather than a small additive
    slice because a payment failure is urgent revenue risk regardless of
    how engaged the account otherwise is — several seeded payment_failed
    accounts have strong login/transaction/AI activity, so a small weight
    would let them score green despite an active payment problem.
    """
    subscore = (
        _login_recency_points(mfd_account)
        + _login_frequency_points(usage_record)
        + _transaction_points(usage_record)
        + _feature_adoption_points(usage_record)
    )

    score = subscore - _payment_penalty(mfd_account)

    return max(0, min(100, score))


def health_status(score: int) -> str:
    if score >= 70:
        return "green"
    if score >= 40:
        return "amber"
    return "red"


def recommend_next_action(mfd_account: dict, usage_record: dict | None, engagement_score: int) -> str:
    usage_record = usage_record or {}

    if mfd_account.get("subscription_status") == "payment_failed":
        return "Urgent: reach out about the failed payment before renewal date."
    if engagement_score < 40:
        return "This account is at high risk — consider a personal check-in call."
    if mfd_account.get("subscription_tier") == "trial" and (usage_record.get("login_count_7d") or 0) >= 5:
        return "High engagement on trial — good upsell opportunity."
    if not usage_record.get("has_used_ai_assistant"):
        return "Consider introducing them to the AI Assistant feature."
    if not usage_record.get("has_used_nft_feature"):
        return "Consider introducing them to the NFT feature."
    return "Account is healthy — no immediate action needed."
