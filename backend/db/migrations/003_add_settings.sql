-- ============================================================
-- Day 4: Settings table (channel toggles, frequency caps,
-- blackout dates, auto-approve rules, ARN)
-- ============================================================

CREATE TABLE IF NOT EXISTS settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mfd_id UUID REFERENCES mfd_records(id) UNIQUE NOT NULL,
    whatsapp_enabled BOOLEAN DEFAULT true,
    email_enabled BOOLEAN DEFAULT true,
    linkedin_enabled BOOLEAN DEFAULT true,
    instagram_enabled BOOLEAN DEFAULT true,
    youtube_enabled BOOLEAN DEFAULT true,
    frequency_cap_per_client_per_day INTEGER DEFAULT 2,
    frequency_cap_per_client_per_week INTEGER DEFAULT 5,
    blackout_dates TEXT[] DEFAULT '{}',
    auto_approve_birthday BOOLEAN DEFAULT false,
    auto_approve_sip_reminder BOOLEAN DEFAULT false,
    arn TEXT DEFAULT 'ARN-12345',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
