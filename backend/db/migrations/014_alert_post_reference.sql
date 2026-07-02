-- Migration 014: link alert_records to the company_posts they were generated
-- from (dedup guard for FollowPromptGenerator) plus a structured metadata
-- column for supplementary data the frontend needs (e.g. target_platform)
-- that doesn't warrant its own column.

ALTER TABLE alert_records ADD COLUMN IF NOT EXISTS company_post_id UUID REFERENCES company_posts(id);
ALTER TABLE alert_records ADD COLUMN IF NOT EXISTS metadata JSONB DEFAULT '{}';
