-- Migration 008: Add last_transaction_date DATE column to usage_records.
-- The existing last_transaction_day is an integer (day-of-month) from the
-- original sip_date rename — useless for dormancy duration calculations.
-- This column stores the actual calendar date of the last transaction.

ALTER TABLE usage_records ADD COLUMN IF NOT EXISTS last_transaction_date DATE;
