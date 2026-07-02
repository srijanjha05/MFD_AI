-- Migration 015: Unique constraint required for upsert logic
-- (scripts/seed_competitors.py upserts on competitor_name to stay idempotent)

ALTER TABLE competitor_records ADD CONSTRAINT competitor_records_name_unique UNIQUE (competitor_name);
