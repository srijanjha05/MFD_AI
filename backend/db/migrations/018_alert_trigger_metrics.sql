-- Migration 018: store the real numbers that triggered each alert, not just
-- the AI-written prose. event.relevant_data / nudge vars (days_since_login,
-- login_count_7d, ai_usage_count_7d, days_until_renewal, etc.) were being
-- used to build the LLM prompt and then discarded — RMs had no way to show
-- the underlying figures behind an alert, only the generated message.

ALTER TABLE alert_records
  ADD COLUMN IF NOT EXISTS trigger_metrics JSONB DEFAULT '{}';
