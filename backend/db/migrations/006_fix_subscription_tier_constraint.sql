-- Migration 006: Fix check constraint carried over from the Day 1 pivot rename.
-- mfd_accounts.subscription_tier was renamed from clients.risk_profile,
-- but the old check constraint still enforces ('conservative','moderate','aggressive').
-- Drop it and replace with the correct subscription tier values.

ALTER TABLE mfd_accounts
  DROP CONSTRAINT IF EXISTS clients_risk_profile_check;

ALTER TABLE mfd_accounts
  ADD CONSTRAINT mfd_accounts_subscription_tier_check
  CHECK (subscription_tier IN ('basic', 'pro', 'enterprise', 'trial'));
