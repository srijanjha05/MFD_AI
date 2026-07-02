from backend.db.supabase_client import get_supabase


def log_dispatch(
    alert_id: str,
    mfd_account_id: str,
    rm_id: str,
    channel: str,
    content: str,
    compliance_badge: str,
    approver_id: str,
    meta_message_id: str = None,
) -> dict:
    """Insert a row into rm_action_log. The only sanctioned write path for this table."""
    supabase = get_supabase()

    row = {
        "alert_id": alert_id,
        "mfd_account_id": mfd_account_id,
        "rm_id": rm_id,
        "channel": channel,
        "content": content,
        "compliance_badge": compliance_badge,
        "approver_id": approver_id,
        "meta_message_id": meta_message_id,
    }

    res = supabase.table("rm_action_log").insert(row).execute()

    if not res.data:
        raise RuntimeError(f"Failed to insert rm_action_log row: {res}")

    return res.data[0]
