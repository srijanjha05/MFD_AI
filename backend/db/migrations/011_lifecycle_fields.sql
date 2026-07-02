-- Migration 011: Lifecycle nudge fields on mfd_accounts.
-- (Numbered 011, not 008 — 008/009/010 were already used by
-- last_transaction_date, using_not_paying thresholds, and alert priority.)
--
-- onboarding_started_at and onboarding_step already exist on mfd_accounts
-- (survived the Day 1 rename from clients, confirmed in schema.sql) — the
-- IF NOT EXISTS guards are just defensive, not expected to actually add them.
-- last_nudge_sent_at / last_nudge_type are genuinely new.

ALTER TABLE mfd_accounts
  ADD COLUMN IF NOT EXISTS onboarding_started_at TIMESTAMP WITH TIME ZONE,
  ADD COLUMN IF NOT EXISTS last_nudge_sent_at TIMESTAMP WITH TIME ZONE,
  ADD COLUMN IF NOT EXISTS last_nudge_type TEXT;
