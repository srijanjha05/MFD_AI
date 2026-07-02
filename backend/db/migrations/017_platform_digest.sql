-- Migration 017: platform_digest_records table for the Day 20 Platform
-- Intelligence Digest (per-RM weekly search query + adoption shift summary).
-- (Numbered 017, not 013 — 013/014/015/016 were already used.)

CREATE TABLE IF NOT EXISTS platform_digest_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rm_id UUID REFERENCES rm_records(id) NOT NULL,
    week_start DATE NOT NULL,
    week_end DATE NOT NULL,
    top_queries TEXT[] NOT NULL DEFAULT '{}',
    query_count INTEGER DEFAULT 0,
    mfd_count INTEGER DEFAULT 0,
    adoption_shifts JSONB DEFAULT '{}',
    ai_summary TEXT,
    raw_data JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(rm_id, week_start)
);

-- Snapshot columns on usage_records to detect week-over-week adoption shifts.
ALTER TABLE usage_records
  ADD COLUMN IF NOT EXISTS ai_assistant_adoption_snapshot BOOLEAN,
  ADD COLUMN IF NOT EXISTS nft_adoption_snapshot BOOLEAN,
  ADD COLUMN IF NOT EXISTS snapshot_taken_at TIMESTAMP WITH TIME ZONE;
