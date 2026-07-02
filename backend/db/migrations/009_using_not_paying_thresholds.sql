-- Migration 009: Add USING_NOT_PAYING thresholds to settings.
-- (Numbered 009, not 007, since 007/008 were already used by settings_v2
-- and last_transaction_date.)

ALTER TABLE settings ADD COLUMN IF NOT EXISTS using_not_paying_login_threshold INTEGER DEFAULT 5;
ALTER TABLE settings ADD COLUMN IF NOT EXISTS using_not_paying_ai_threshold    INTEGER DEFAULT 5;
