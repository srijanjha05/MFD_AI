-- RM responsiveness, alert outcome tracking, and follow-prompt conversion tracking.
-- Responsiveness itself needs no new table — it's derived from alert_records
-- (status, created_at, approved_at) and materialised into rm_responsiveness_stats below.

CREATE TABLE IF NOT EXISTS alert_outcomes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_id UUID REFERENCES alert_records(id) NOT NULL UNIQUE,
    mfd_account_id UUID REFERENCES mfd_accounts(id) NOT NULL,
    alert_type TEXT NOT NULL,
    dispatched_at TIMESTAMP WITH TIME ZONE NOT NULL,
    outcome TEXT CHECK (outcome IN ('successful','unsuccessful','pending','not_applicable')),
    outcome_detected_at TIMESTAMP WITH TIME ZONE,
    baseline_login_count_7d INTEGER,
    baseline_last_login_at TIMESTAMP WITH TIME ZONE,
    post_login_count_7d INTEGER,
    post_last_login_at TIMESTAMP WITH TIME ZONE,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS follow_prompt_conversions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_id UUID REFERENCES alert_records(id) NOT NULL,
    mfd_account_id UUID REFERENCES mfd_accounts(id) NOT NULL,
    platform TEXT NOT NULL,
    prompt_dispatched_at TIMESTAMP WITH TIME ZONE NOT NULL,
    converted BOOLEAN DEFAULT false,
    converted_at TIMESTAMP WITH TIME ZONE,
    days_to_convert INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(alert_id, platform)
);

CREATE TABLE IF NOT EXISTS rm_responsiveness_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rm_id UUID REFERENCES rm_records(id) NOT NULL UNIQUE,
    total_alerts_received INTEGER DEFAULT 0,
    total_alerts_actioned INTEGER DEFAULT 0,
    total_alerts_rejected INTEGER DEFAULT 0,
    total_alerts_pending INTEGER DEFAULT 0,
    avg_time_to_action_minutes NUMERIC(10,2),
    response_rate_pct NUMERIC(5,2),
    last_computed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
