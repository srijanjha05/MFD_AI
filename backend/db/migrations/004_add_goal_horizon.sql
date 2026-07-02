-- Day 6: GOAL_AT_RISK calculation needs each portfolio's originally
-- planned time horizon to reach its goal. Default 10 years for existing data.
ALTER TABLE portfolios ADD COLUMN IF NOT EXISTS goal_horizon_years NUMERIC(4,1) DEFAULT 10.0;
