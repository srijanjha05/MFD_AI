import logging

from backend.ai.content_pipeline import ContentDraft, ContentPipeline
from backend.alerts.engagement_scanner import EngagementEvent

logger = logging.getLogger(__name__)

PLATFORM_NAME = "Compoundexpress"


class AlertContentGenerator:
    # "purpose" distinguishes MFD-facing outreach (sent by the RM to the MFD)
    # from rm_internal notes (a heads-up for the RM about the MFD, not meant
    # to be sent to them) — Day 13 split LOGIN_DORMANT_* into the former since
    # login_dormancy (Day 9) was written as an internal note, not MFD outreach.
    TEMPLATE_MAP = {
        "LOGIN_DORMANT_7": {"template": "reengagement_7", "purpose": "mfd_facing"},
        "LOGIN_DORMANT_14": {"template": "reengagement_14", "purpose": "mfd_facing"},
        "LOGIN_DORMANT_28": {"template": "reengagement_28", "purpose": "mfd_facing"},
        "TRANSACTION_DORMANT_14": {"template": "transaction_dormancy", "purpose": "rm_internal"},
        "TRANSACTION_DORMANT_30": {"template": "transaction_dormancy", "purpose": "rm_internal"},
        "FEATURE_ADOPTION_GAP": {"template": "feature_adoption_gap", "purpose": "rm_internal"},
        "PAYMENT_RISK": {"template": "payment_risk", "purpose": "rm_internal"},
        "USING_NOT_PAYING": {"template": "using_not_paying", "purpose": "rm_internal"},
    }

    def __init__(self):
        self.pipeline = ContentPipeline()

    def generate(self, event: EngagementEvent) -> ContentDraft | None:
        entry = self.TEMPLATE_MAP.get(event.trigger_type)

        if entry is None:
            logger.warning(
                "[AlertContentGenerator] No template mapped for trigger_type '%s' — skipping",
                event.trigger_type,
            )
            return None

        vars_ = event.relevant_data
        if entry["template"] == "reengagement_7":
            # platform_name is a constant, not a DB-derived figure — the
            # scanner (Day 7) has no reason to know about it, so it's not in
            # relevant_data. Inject it here rather than teaching the scanner
            # about presentation-layer constants.
            vars_ = {**vars_, "platform_name": PLATFORM_NAME}

        return self.pipeline.generate(entry["template"], vars_)
