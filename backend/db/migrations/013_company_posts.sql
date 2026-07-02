-- Migration 013: company_posts mock feed table.
-- (Numbered 013, not 010 — 009/010/011/012 were already used.)

CREATE TABLE IF NOT EXISTS company_posts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    platform TEXT NOT NULL CHECK (platform IN ('linkedin','instagram','twitter','youtube')),
    post_theme TEXT NOT NULL,
    post_summary TEXT NOT NULL,
    post_url TEXT,
    posted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_processed BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

INSERT INTO company_posts (platform, post_theme, post_summary, post_url, posted_at, is_processed) VALUES
  ('linkedin',  'market commentary',     'Compoundexpress shares insights on the current mutual fund landscape and what it means for MFD businesses.',        'https://linkedin.com/company/compoundexpress/posts/mock-001', NOW() - INTERVAL '2 days', false),
  ('instagram', 'platform feature',      'Discover how the NFT feature on Compoundexpress is helping MFDs streamline client onboarding in under 5 minutes.',  'https://instagram.com/p/mock-002',                           NOW() - INTERVAL '1 day',  false),
  ('twitter',   'industry news',         'Compoundexpress weighs in on recent SEBI updates and what distributed MFDs need to know heading into Q3.',           'https://twitter.com/compoundexpress/status/mock-003',         NOW(),                     false);
