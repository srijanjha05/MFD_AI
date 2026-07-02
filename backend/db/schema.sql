-- ============================================================
-- MFD AI Marketing Manager — Initial Schema
-- ============================================================

CREATE TABLE mfd_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    arn TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    city TEXT,
    brand_tone TEXT,
    language_preference TEXT DEFAULT 'english',
    sebi_registration TEXT,
    disclaimer_template TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE clients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mfd_id UUID REFERENCES mfd_records(id),
    name TEXT NOT NULL,
    date_of_birth DATE,
    mobile TEXT,
    email TEXT,
    pan TEXT,
    language_preference TEXT DEFAULT 'english',
    risk_profile TEXT CHECK (risk_profile IN ('conservative', 'moderate', 'aggressive')),
    preferred_channel TEXT CHECK (preferred_channel IN ('whatsapp', 'email')),
    opted_out BOOLEAN DEFAULT false,
    engagement_score INTEGER DEFAULT 50,
    onboarding_step INTEGER DEFAULT 0,
    onboarding_started_at TIMESTAMP WITH TIME ZONE,
    last_engagement_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE portfolios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id UUID REFERENCES clients(id),
    fund_name TEXT NOT NULL,
    amc TEXT,
    category TEXT,
    folio_number TEXT,
    invested_amount NUMERIC(15,2),
    current_value NUMERIC(15,2),
    xirr NUMERIC(6,2),
    nav NUMERIC(10,4),
    sip_status TEXT CHECK (sip_status IN ('active', 'lapsed', 'bounced', 'none')),
    sip_amount NUMERIC(10,2),
    sip_date INTEGER,
    investment_date DATE,
    goal_name TEXT,
    goal_target NUMERIC(15,2),
    goal_current_percent NUMERIC(5,2),
    mandate_expiry DATE,
    kyc_expiry DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mfd_id UUID REFERENCES mfd_records(id),
    client_id UUID REFERENCES clients(id),
    type TEXT NOT NULL,
    channel TEXT NOT NULL,
    content TEXT NOT NULL,
    compliance_badge TEXT CHECK (compliance_badge IN ('green', 'amber', 'red')),
    status TEXT CHECK (status IN ('pending_approval', 'approved', 'rejected', 'dispatched')) DEFAULT 'pending_approval',
    scheduled_at TIMESTAMP WITH TIME ZONE,
    approved_by TEXT,
    approved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE communication_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID REFERENCES campaigns(id),
    client_id UUID REFERENCES clients(id),
    mfd_id UUID REFERENCES mfd_records(id),
    channel TEXT NOT NULL,
    content TEXT NOT NULL,
    compliance_badge TEXT NOT NULL,
    dispatched_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    approver_id TEXT,
    meta_message_id TEXT,
    open_tracked BOOLEAN DEFAULT false,
    clicked BOOLEAN DEFAULT false,
    opted_out_via_this BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE content_library (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    knowledge_level TEXT CHECK (knowledge_level IN ('beginner', 'intermediate', 'advanced')),
    topic TEXT,
    channel TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- SEBI Compliance: communication_log is INSERT-only (immutable audit log)
-- ============================================================

CREATE OR REPLACE FUNCTION block_communication_log_mutations()
RETURNS TRIGGER AS $$
BEGIN
  RAISE EXCEPTION 'communication_log is immutable. INSERT only. Required by SEBI audit rules.';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER enforce_communication_log_immutability
BEFORE UPDATE OR DELETE ON communication_log
FOR EACH ROW EXECUTE FUNCTION block_communication_log_mutations();
