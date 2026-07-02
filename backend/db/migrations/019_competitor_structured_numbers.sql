-- Migration 019: structured numeric fields for competitor intelligence.
-- Figures like "₹40 crore" / "₹2,000-5,000/month" previously existed only
-- as characters inside free-text summary/pricing_notes columns — nothing
-- queryable, and the relevance scorer could only detect that a number-ish
-- word like "crore" appeared, not how large the actual figure was.

ALTER TABLE competitor_developments
  ADD COLUMN IF NOT EXISTS mentioned_amount NUMERIC,
  ADD COLUMN IF NOT EXISTS mentioned_amount_unit TEXT,   -- 'crore' | 'lakh' | NULL (plain rupees)
  ADD COLUMN IF NOT EXISTS mentioned_currency TEXT DEFAULT 'INR',
  ADD COLUMN IF NOT EXISTS funding_round TEXT,            -- e.g. 'Series A', only for development_type='funding'
  ADD COLUMN IF NOT EXISTS pricing_period TEXT;           -- e.g. 'month', only for development_type='pricing_change'

ALTER TABLE competitor_records
  ADD COLUMN IF NOT EXISTS price_min NUMERIC,
  ADD COLUMN IF NOT EXISTS price_max NUMERIC,
  ADD COLUMN IF NOT EXISTS pricing_model TEXT,            -- e.g. 'subscription', 'freemium', 'enterprise'
  ADD COLUMN IF NOT EXISTS pricing_period TEXT;           -- e.g. 'month'
