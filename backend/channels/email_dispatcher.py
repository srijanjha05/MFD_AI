import os

import resend

FROM_EMAIL = "onboarding@resend.dev"
# Resend free plan only allows sending to the account owner's email.
# Override recipient here until a custom domain is verified at resend.com/domains.
TEST_TO_EMAIL = "srijanjha2005@gmail.com"

SUBJECT_MAP = {
    "sip_anniversary": "🎉 Your SIP Anniversary Update",
    "sip_bounce": "⚠️ Action Required: SIP Payment Issue",
    "mandate_expiry": "⏰ Your Mandate is Expiring Soon",
    "goal_milestone": "🎯 Goal Milestone Reached!",
    "drawdown_warning": "📊 Portfolio Update",
    "kyc_expiry": "📋 KYC Renewal Reminder",
    "login_dormancy": "👀 Checking in — account activity update",
    "transaction_dormancy": "📊 Account activity update",
    "feature_adoption_gap": "💡 A feature you might find useful",
    "payment_risk": "⚠️ Action needed: subscription renewal",
    "using_not_paying": "🎉 You're getting great value — let's talk plans",
}


class EmailDispatcher:
    def send(self, to_email: str, subject: str, html_body: str) -> dict:
        resend.api_key = os.environ["RESEND_API_KEY"]
        to_email = TEST_TO_EMAIL  # remove once custom domain is verified

        html = (
            '<div style="font-family: sans-serif; padding: 16px; line-height: 1.6; color: #1a1a1a;">'
            + html_body.replace("\n", "<br>")
            + "</div>"
        )

        try:
            result = resend.Emails.send({
                "from": FROM_EMAIL,
                "to": to_email,
                "subject": subject,
                "html": html,
            })
        except Exception as e:
            raise RuntimeError(f"Resend send failed: {e}") from e

        return {"status": "sent", "resend_id": result["id"]}
