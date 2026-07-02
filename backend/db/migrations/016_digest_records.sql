-- Migration 016: digest_records table for competitor weekly digests and the
-- future platform intelligence digest (Day 20).
-- (Numbered 016, not 012 — 012/013/014/015 were already used.)

CREATE TABLE IF NOT EXISTS digest_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    digest_type TEXT NOT NULL CHECK (digest_type IN ('competitor_weekly', 'platform_intelligence')),
    week_start DATE NOT NULL,
    week_end DATE NOT NULL,
    content JSONB NOT NULL,
    total_developments INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
