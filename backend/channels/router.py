from backend.analytics.alert_outcomes import AlertOutcomeTracker
from backend.analytics.follow_conversion import FollowConversionTracker
from backend.channels.email_dispatcher import SUBJECT_MAP, EmailDispatcher
from backend.channels.whatsapp_dispatcher import WhatsAppDispatcher
from backend.compliance.audit_log import log_dispatch

SUPPORTED_CHANNELS = {"email", "whatsapp"}


class ChannelRouter:
    def dispatch(self, alert: dict, mfd_account: dict) -> dict:
        channel = mfd_account["preferred_channel"]

        if channel not in SUPPORTED_CHANNELS:
            return {"status": "skipped", "reason": "unsupported channel"}

        if channel == "email":
            result = EmailDispatcher().send(
                mfd_account["email"],
                SUBJECT_MAP.get(alert["type"], "Update from your advisor"),
                alert["content"],
            )
            meta_message_id = result.get("resend_id")
        else:
            result = WhatsAppDispatcher().send(mfd_account["mobile"], alert["type"], alert["content"])
            meta_message_id = result.get("meta_message_id")

        log_dispatch(
            alert_id=alert["id"],
            mfd_account_id=mfd_account["id"],
            rm_id=alert["rm_id"],
            channel=channel,
            content=alert["content"],
            compliance_badge=alert["compliance_badge"],
            approver_id=alert.get("approved_by"),
            meta_message_id=meta_message_id,
        )

        AlertOutcomeTracker().register_dispatched_alert(alert)
        if alert.get("type") == "follow_prompt":
            FollowConversionTracker().register_follow_prompt(alert)

        return result
