-- Migration 010: Add priority to alert_records.
-- alert_records.type collapses LOGIN_DORMANT_14/28 (and TRANSACTION_DORMANT_14/30)
-- into a single template type ("login_dormancy" / "transaction_dormancy"), so the
-- original EngagementEvent.priority distinction between tiers is lost once an
-- event becomes a queued alert row. A client-side type->priority map can't recover
-- that distinction, so we persist priority directly on the row instead.
-- Existing rows inserted before this migration get the default (3, lowest urgency)
-- since their original priority is not recoverable after the fact.

ALTER TABLE alert_records ADD COLUMN IF NOT EXISTS priority INTEGER DEFAULT 3;
