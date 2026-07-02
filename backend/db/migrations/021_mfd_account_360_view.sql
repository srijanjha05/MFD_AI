-- Day 23: mfd_account_360 view
-- Problem: usage_records, alert_records, follow_status, alert_outcomes,
-- follow_prompt_conversions and rm_action_log all key off mfd_accounts.id,
-- but usage_records does so via a leftover V1 column named "client_id"
-- (every other table uses "mfd_account_id"). Combined with everything being
-- a raw UUID, correlating one MFD's records across tables in Supabase Studio
-- means manually copy-pasting a UUID between six tabs.
--
-- This view unions one "event feed" row per record from each of those six
-- tables, tagged by source_table and a common event_time, with mfd_name /
-- mfd_code attached directly. Usage:
--
--   SELECT * FROM mfd_account_360
--   WHERE mfd_code = 'MFD-00033'
--   ORDER BY event_time DESC;

CREATE OR REPLACE VIEW mfd_account_360 AS

SELECT
    ma.id            AS mfd_account_id,
    ma.mfd_name,
    ma.mfd_code,
    'usage_records'  AS source_table,
    ur.id            AS record_id,
    ur.created_at    AS event_time,
    jsonb_build_object(
        'feature_used', ur.feature_used,
        'platform_module', ur.platform_module,
        'login_count_7d', ur.login_count_7d,
        'transaction_count_7d', ur.transaction_count_7d,
        'ai_usage_count_7d', ur.ai_usage_count_7d,
        'nft_usage_count_7d', ur.nft_usage_count_7d,
        'has_used_ai_assistant', ur.has_used_ai_assistant,
        'has_used_nft_feature', ur.has_used_nft_feature,
        'last_transaction_date', ur.last_transaction_date
    ) AS details
FROM usage_records ur
JOIN mfd_accounts ma ON ma.id = ur.client_id  -- usage_records' FK is misnamed "client_id", not mfd_account_id

UNION ALL

SELECT
    ma.id, ma.mfd_name, ma.mfd_code,
    'alert_records', ar.id, ar.created_at,
    jsonb_build_object(
        'type', ar.type,
        'status', ar.status,
        'priority', ar.priority,
        'channel', ar.channel,
        'compliance_badge', ar.compliance_badge,
        'requires_customisation', ar.requires_customisation,
        'trigger_metrics', ar.trigger_metrics
    )
FROM alert_records ar
JOIN mfd_accounts ma ON ma.id = ar.mfd_account_id

UNION ALL

SELECT
    ma.id, ma.mfd_name, ma.mfd_code,
    'follow_status', fs.id, fs.updated_at,
    jsonb_build_object(
        'platform', fs.platform,
        'is_following', fs.is_following,
        'last_prompted_at', fs.last_prompted_at
    )
FROM follow_status fs
JOIN mfd_accounts ma ON ma.id = fs.mfd_account_id

UNION ALL

SELECT
    ma.id, ma.mfd_name, ma.mfd_code,
    'alert_outcomes', ao.id, ao.dispatched_at,
    jsonb_build_object(
        'alert_type', ao.alert_type,
        'outcome', ao.outcome,
        'outcome_detected_at', ao.outcome_detected_at,
        'baseline_login_count_7d', ao.baseline_login_count_7d,
        'post_login_count_7d', ao.post_login_count_7d,
        'notes', ao.notes
    )
FROM alert_outcomes ao
JOIN mfd_accounts ma ON ma.id = ao.mfd_account_id

UNION ALL

SELECT
    ma.id, ma.mfd_name, ma.mfd_code,
    'follow_prompt_conversions', fpc.id, fpc.prompt_dispatched_at,
    jsonb_build_object(
        'platform', fpc.platform,
        'converted', fpc.converted,
        'converted_at', fpc.converted_at,
        'days_to_convert', fpc.days_to_convert
    )
FROM follow_prompt_conversions fpc
JOIN mfd_accounts ma ON ma.id = fpc.mfd_account_id

UNION ALL

SELECT
    ma.id, ma.mfd_name, ma.mfd_code,
    'rm_action_log', ral.id, ral.dispatched_at,
    jsonb_build_object(
        'channel', ral.channel,
        'compliance_badge', ral.compliance_badge,
        'approver_id', ral.approver_id,
        'open_tracked', ral.open_tracked,
        'clicked', ral.clicked,
        'opted_out_via_this', ral.opted_out_via_this
    )
FROM rm_action_log ral
JOIN mfd_accounts ma ON ma.id = ral.mfd_account_id;

-- usage_records_readable: plain join, all usage_records columns intact,
-- with mfd_name/mfd_code/rm_id added up front. For sanity-checking dashboard
-- numbers (Health Map score, Platform Intelligence Digest, MFD Profile usage
-- summary) row-by-row against the raw usage data per MFD, e.g.:
--
--   SELECT * FROM usage_records_readable WHERE mfd_code = 'MFD-00033';
CREATE OR REPLACE VIEW usage_records_readable AS
SELECT
    ma.mfd_name,
    ma.mfd_code,
    ma.rm_id,
    ur.*
FROM usage_records ur
JOIN mfd_accounts ma ON ma.id = ur.client_id;
