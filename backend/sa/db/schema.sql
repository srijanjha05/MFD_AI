CREATE TABLE IF NOT EXISTS sc_raw_mentions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('serper','newsapi')),
    source_url TEXT UNIQUE NOT NULL,
    title TEXT,
    raw_text TEXT NOT NULL,
    publication_name TEXT,
    published_at TIMESTAMP WITH TIME ZONE,
    platform TEXT,
    scrape_method TEXT,
    fetch_method TEXT DEFAULT 'requests',
    page_load_time_ms INTEGER,
    collected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_classified BOOLEAN DEFAULT false
);

CREATE TABLE IF NOT EXISTS sc_sentiment_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_mention_id UUID REFERENCES sc_raw_mentions(id) ON DELETE CASCADE,
    entity TEXT NOT NULL,
    source TEXT NOT NULL,
    title TEXT,
    raw_text TEXT NOT NULL,
    publication_name TEXT,
    published_at TIMESTAMP WITH TIME ZONE,
    platform TEXT,
    sentiment TEXT NOT NULL CHECK (sentiment IN ('positive','negative','neutral','mixed')),
    aspect TEXT CHECK (aspect IN ('product_quality','pricing','reliability','support','comparison','general')),
    intensity TEXT CHECK (intensity IN ('strong','moderate','mild')),
    key_phrase TEXT,
    confidence TEXT CHECK (confidence IN ('high','medium','low')),
    relevance_score INTEGER DEFAULT 0,
    classified_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sc_weekly_summaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity TEXT NOT NULL,
    week_start DATE NOT NULL,
    week_end DATE NOT NULL,
    total_mentions INTEGER DEFAULT 0,
    positive_count INTEGER DEFAULT 0,
    negative_count INTEGER DEFAULT 0,
    neutral_count INTEGER DEFAULT 0,
    mixed_count INTEGER DEFAULT 0,
    positive_pct NUMERIC(5,2) DEFAULT 0,
    negative_pct NUMERIC(5,2) DEFAULT 0,
    neutral_pct NUMERIC(5,2) DEFAULT 0,
    mixed_pct NUMERIC(5,2) DEFAULT 0,
    top_key_phrases JSONB DEFAULT '[]',
    top_aspects JSONB DEFAULT '[]',
    sources_breakdown JSONB DEFAULT '{}',
    ai_narrative TEXT,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(entity, week_start)
);

CREATE TABLE IF NOT EXISTS sc_collection_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    status TEXT CHECK (status IN ('running','completed','failed')),
    entities_processed JSONB DEFAULT '{}',
    total_collected INTEGER DEFAULT 0,
    new_after_dedup INTEGER DEFAULT 0,
    classified INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0,
    duration_seconds NUMERIC(8,2)
);

-- Migration (2026-06-23): platform column added for platform-wise filtering
-- (LinkedIn, Twitter/X, YouTube, News, Web, etc). Run these two lines in the
-- Supabase SQL editor if the tables above already exist without it.
ALTER TABLE sc_raw_mentions ADD COLUMN IF NOT EXISTS platform TEXT;
ALTER TABLE sc_sentiment_records ADD COLUMN IF NOT EXISTS platform TEXT;

-- Migration (2026-06-24): allow source='scraper' for the second collection
-- method (Reddit + Quora HTML scraping, additive to Serper/NewsAPI). Run
-- these in the Supabase SQL editor before using the scraper module.
ALTER TABLE sc_raw_mentions
    DROP CONSTRAINT IF EXISTS sc_raw_mentions_source_check;
ALTER TABLE sc_raw_mentions
    ADD CONSTRAINT sc_raw_mentions_source_check
    CHECK (source IN ('serper', 'newsapi', 'scraper'));

ALTER TABLE sc_sentiment_records
    DROP CONSTRAINT IF EXISTS sc_sentiment_records_source_check;
ALTER TABLE sc_sentiment_records
    ADD CONSTRAINT sc_sentiment_records_source_check
    CHECK (source IN ('serper', 'newsapi', 'scraper'));

-- Migration (2026-06-25): Selenium scraper metadata. Run these in the
-- Supabase SQL editor before using the Selenium scraper.
ALTER TABLE sc_raw_mentions ADD COLUMN IF NOT EXISTS scrape_method TEXT;
ALTER TABLE sc_raw_mentions ADD COLUMN IF NOT EXISTS fetch_method TEXT DEFAULT 'requests';
ALTER TABLE sc_raw_mentions ADD COLUMN IF NOT EXISTS page_load_time_ms INTEGER;

-- Migration (2026-07-08): cache for the Groq-generated Opportunities /
-- Positive Patterns tabs (backend/sa/routers/insights.py). Without this,
-- those tabs would call Groq fresh on every page view. Run this in the
-- Supabase SQL editor before using those tabs.
CREATE TABLE IF NOT EXISTS sc_insight_cache (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    insight_type TEXT NOT NULL CHECK (insight_type IN ('opportunities', 'praise_patterns')),
    entity TEXT NOT NULL,
    analyzed_mentions INTEGER DEFAULT 0,
    payload JSONB NOT NULL,
    generated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(insight_type, entity)
);

-- Doc fix (2026-07-10): the CHECK constraints above (lines 4/85/91 in this
-- file) list only 'serper','newsapi','scraper', but the live Supabase DB
-- already accepts 'news' and 'app_reviews' too (confirmed by querying
-- sc_raw_mentions directly — 280 'news' rows, 200 'app_reviews' rows exist).
-- The constraint must have been widened directly in the SQL editor at some
-- point without this file being updated to match. Re-running the statement
-- below is a no-op if the live constraint already matches; it exists so
-- this file is an accurate record of the live schema going forward.
ALTER TABLE sc_raw_mentions
    DROP CONSTRAINT IF EXISTS sc_raw_mentions_source_check;
ALTER TABLE sc_raw_mentions
    ADD CONSTRAINT sc_raw_mentions_source_check
    CHECK (source IN ('serper', 'newsapi', 'scraper', 'news', 'app_reviews'));

ALTER TABLE sc_sentiment_records
    DROP CONSTRAINT IF EXISTS sc_sentiment_records_source_check;
ALTER TABLE sc_sentiment_records
    ADD CONSTRAINT sc_sentiment_records_source_check
    CHECK (source IN ('serper', 'newsapi', 'scraper', 'news', 'app_reviews'));

-- Migration (2026-07-10): Google Trends search-interest scores. Not a
-- "mention" — no text to sentiment-classify — so it gets its own small
-- table rather than going through sc_raw_mentions/sc_sentiment_records.
-- Written by backend/sa/collectors/trends_collector.py::TrendsCollector,
-- called from the same "Collect Now" job as the mention collectors. Run
-- this in the Supabase SQL editor before using the Trends collector.
CREATE TABLE IF NOT EXISTS sc_trends_scores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity TEXT NOT NULL,
    period DATE NOT NULL,
    interest_score INTEGER,
    region_breakdown JSONB DEFAULT '[]',
    collected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(entity, period)
);
