import datetime

from backend.db.supabase_client import get_supabase

AUTO_APPROVE_CAMPAIGN_TYPES = {
    "birthday": "auto_approve_birthday",
    "sip_reminder": "auto_approve_sip_reminder",
}


def get_mfd_settings(mfd_id: str) -> dict:
    """Fetch settings for an MFD. Creates default settings if none exist."""
    supabase = get_supabase()

    res = supabase.table("settings").select("*").eq("mfd_id", mfd_id).execute()

    if res.data:
        return res.data[0]

    created = supabase.table("settings").insert({"mfd_id": mfd_id}).execute()
    return created.data[0]


def is_channel_enabled(mfd_id: str, channel: str) -> bool:
    """Returns True if the channel is enabled in MFD settings."""
    settings = get_mfd_settings(mfd_id)
    return bool(settings.get(f"{channel}_enabled", False))


def is_blackout_date(mfd_id: str, date: datetime.date) -> bool:
    """Returns True if the given date is in the MFD's blackout_dates list."""
    settings = get_mfd_settings(mfd_id)
    blackout_dates = settings.get("blackout_dates") or []
    return date.isoformat() in blackout_dates


def is_frequency_cap_reached(mfd_id: str, client_id: str) -> bool:
    """
    Returns True if this client has already received
    frequency_cap_per_client_per_day messages today
    or frequency_cap_per_client_per_week messages this week.
    Checks communication_log for dispatched messages.
    """
    settings = get_mfd_settings(mfd_id)
    day_cap = settings["frequency_cap_per_client_per_day"]
    week_cap = settings["frequency_cap_per_client_per_week"]

    supabase = get_supabase()

    today = datetime.datetime.now(datetime.timezone.utc).date()
    week_start = today - datetime.timedelta(days=today.weekday())

    day_res = (
        supabase.table("communication_log")
        .select("id", count="exact")
        .eq("client_id", client_id)
        .gte("dispatched_at", today.isoformat())
        .execute()
    )
    if (day_res.count or 0) >= day_cap:
        return True

    week_res = (
        supabase.table("communication_log")
        .select("id", count="exact")
        .eq("client_id", client_id)
        .gte("dispatched_at", week_start.isoformat())
        .execute()
    )
    if (week_res.count or 0) >= week_cap:
        return True

    return False


def is_auto_approve(mfd_id: str, campaign_type: str) -> bool:
    """
    Returns True if the campaign_type is in the MFD's
    auto-approve list (birthday or sip_reminder only).
    """
    field = AUTO_APPROVE_CAMPAIGN_TYPES.get(campaign_type)
    if not field:
        return False

    settings = get_mfd_settings(mfd_id)
    return bool(settings.get(field, False))
