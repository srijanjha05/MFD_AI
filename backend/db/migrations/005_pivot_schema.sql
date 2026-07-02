-- Migration 005: Schema pivot — MFD Marketing Manager → CE Internal RM Tool
-- Run top-to-bottom as a single script in Supabase SQL Editor.


-- Step 1: Rename tables
ALTER TABLE mfd_records    RENAME TO rm_records;
ALTER TABLE clients        RENAME TO mfd_accounts;
ALTER TABLE portfolios     RENAME TO usage_records;
ALTER TABLE campaigns      RENAME TO alert_records;
ALTER TABLE communication_log RENAME TO rm_action_log;
ALTER TABLE content_library   RENAME TO content_drafts;


-- Step 2: Restructure rm_records (was mfd_records)
ALTER TABLE rm_records RENAME COLUMN arn                  TO employee_id;
ALTER TABLE rm_records RENAME COLUMN name                 TO rm_name;
ALTER TABLE rm_records RENAME COLUMN city                 TO team;
ALTER TABLE rm_records RENAME COLUMN sebi_registration    TO manager;
ALTER TABLE rm_records ADD COLUMN IF NOT EXISTS linkedin_handle TEXT;
ALTER TABLE rm_records ADD COLUMN IF NOT EXISTS territory        TEXT;
-- brand_tone, language_preference, disclaimer_template stay as-is


-- Step 3: Restructure mfd_accounts (was clients)
ALTER TABLE mfd_accounts RENAME COLUMN mfd_id       TO rm_id;
ALTER TABLE mfd_accounts RENAME COLUMN name         TO mfd_name;
ALTER TABLE mfd_accounts RENAME COLUMN pan          TO mfd_code;
ALTER TABLE mfd_accounts RENAME COLUMN risk_profile TO subscription_tier;
ALTER TABLE mfd_accounts ADD COLUMN IF NOT EXISTS subscription_status       TEXT DEFAULT 'active' CHECK (subscription_status IN ('active','trial','payment_failed','lapsed'));
ALTER TABLE mfd_accounts ADD COLUMN IF NOT EXISTS last_login_at             TIMESTAMP WITH TIME ZONE;
ALTER TABLE mfd_accounts ADD COLUMN IF NOT EXISTS subscription_renewal_date DATE;
-- date_of_birth, mobile, email, language_preference, preferred_channel, opted_out,
-- engagement_score, onboarding_step, onboarding_started_at, last_engagement_at stay as-is


-- Step 4: Restructure usage_records (was portfolios — most column changes)
ALTER TABLE usage_records RENAME COLUMN fund_name           TO feature_used;
ALTER TABLE usage_records RENAME COLUMN amc                 TO platform_module;
ALTER TABLE usage_records RENAME COLUMN folio_number        TO usage_record_ref;
ALTER TABLE usage_records RENAME COLUMN invested_amount     TO transaction_value_30d;
ALTER TABLE usage_records RENAME COLUMN current_value       TO transaction_value_7d;
ALTER TABLE usage_records RENAME COLUMN xirr                TO ai_usage_count_7d;
ALTER TABLE usage_records RENAME COLUMN nav                 TO nft_usage_count_7d;
ALTER TABLE usage_records RENAME COLUMN sip_status          TO platform_engagement_status;
ALTER TABLE usage_records RENAME COLUMN sip_amount          TO transaction_count_7d;
ALTER TABLE usage_records RENAME COLUMN sip_date            TO last_transaction_day;
ALTER TABLE usage_records RENAME COLUMN investment_date     TO onboarded_date;
ALTER TABLE usage_records RENAME COLUMN goal_name           TO top_ai_search_query;
ALTER TABLE usage_records RENAME COLUMN goal_target         TO support_tickets_count;
ALTER TABLE usage_records RENAME COLUMN goal_current_percent TO feature_adoption_score;
ALTER TABLE usage_records RENAME COLUMN mandate_expiry      TO payment_due_date;
ALTER TABLE usage_records RENAME COLUMN kyc_expiry          TO subscription_review_date;
ALTER TABLE usage_records ADD COLUMN IF NOT EXISTS login_count_7d          INTEGER DEFAULT 0;
ALTER TABLE usage_records ADD COLUMN IF NOT EXISTS login_count_14d         INTEGER DEFAULT 0;
ALTER TABLE usage_records ADD COLUMN IF NOT EXISTS login_count_28d         INTEGER DEFAULT 0;
ALTER TABLE usage_records ADD COLUMN IF NOT EXISTS has_used_ai_assistant   BOOLEAN DEFAULT false;
ALTER TABLE usage_records ADD COLUMN IF NOT EXISTS has_used_nft_feature    BOOLEAN DEFAULT false;
ALTER TABLE usage_records ADD COLUMN IF NOT EXISTS top_ai_search_queries   TEXT[]  DEFAULT '{}';


-- Step 5: Restructure alert_records (was campaigns)
ALTER TABLE alert_records RENAME COLUMN mfd_id     TO rm_id;
ALTER TABLE alert_records RENAME COLUMN client_id  TO mfd_account_id;
-- type, channel, content, compliance_badge, status, scheduled_at,
-- approved_by, approved_at stay as-is


-- Step 6: Restructure rm_action_log (was communication_log) — immutable audit table
ALTER TABLE rm_action_log RENAME COLUMN campaign_id TO alert_id;
ALTER TABLE rm_action_log RENAME COLUMN client_id   TO mfd_account_id;
ALTER TABLE rm_action_log RENAME COLUMN mfd_id      TO rm_id;
-- channel, content, compliance_badge, dispatched_at, approver_id,
-- meta_message_id, open_tracked, clicked, opted_out_via_this stay as-is


-- Step 7: Restructure content_drafts (was content_library)
ALTER TABLE content_drafts RENAME COLUMN knowledge_level TO target_platform;
ALTER TABLE content_drafts ADD COLUMN IF NOT EXISTS status           TEXT DEFAULT 'draft' CHECK (status IN ('draft','posted','discarded'));
ALTER TABLE content_drafts ADD COLUMN IF NOT EXISTS compliance_badge TEXT;
ALTER TABLE content_drafts ADD COLUMN IF NOT EXISTS rm_id            UUID REFERENCES rm_records(id);
-- title, body, topic, channel, created_at stay as-is


-- Step 8: Re-point immutability trigger to renamed table
-- Drop the old trigger + function (named around the old table)
DROP TRIGGER IF EXISTS enforce_communication_log_immutability ON rm_action_log;
DROP FUNCTION IF EXISTS block_communication_log_mutations();

-- Recreate with names that match the new table; enforcement logic unchanged
CREATE OR REPLACE FUNCTION block_rm_action_log_mutations()
RETURNS TRIGGER AS $$
BEGIN
  RAISE EXCEPTION 'rm_action_log is immutable. INSERT only. Required for internal audit compliance.';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER enforce_rm_action_log_immutability
BEFORE UPDATE OR DELETE ON rm_action_log
FOR EACH ROW EXECUTE FUNCTION block_rm_action_log_mutations();


-- Step 9: New tables
CREATE TABLE IF NOT EXISTS competitor_records (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    competitor_name       TEXT NOT NULL,
    category              TEXT,
    tracked_channels      JSONB DEFAULT '[]',
    last_known_feature_set TEXT,
    pricing_notes         TEXT,
    created_at            TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS competitor_developments (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    competitor_id    UUID REFERENCES competitor_records(id),
    development_type TEXT CHECK (development_type IN ('feature_launch','pricing_change','partnership','funding','leadership_change','other')),
    summary          TEXT NOT NULL,
    source_url       TEXT,
    relevance_score  INTEGER DEFAULT 0,
    detected_date    DATE DEFAULT CURRENT_DATE,
    created_at       TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS follow_status (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mfd_account_id  UUID REFERENCES mfd_accounts(id) NOT NULL,
    platform        TEXT CHECK (platform IN ('linkedin','instagram','twitter','youtube')) NOT NULL,
    is_following    BOOLEAN DEFAULT false,
    last_prompted_at TIMESTAMP WITH TIME ZONE,
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(mfd_account_id, platform)
);
