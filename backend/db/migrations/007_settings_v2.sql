-- Migration 007: Replace per-MFD settings with platform-wide settings for V2 pivot.
-- The original settings table had one row per MFD (keyed by mfd_id).
-- V2 has no per-tenant settings — thresholds, watchlists, and flags apply
-- to the whole platform and are configured once by an admin.

DROP TABLE IF EXISTS settings;

CREATE TABLE settings (
    id                                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    settings_key                        TEXT UNIQUE NOT NULL DEFAULT 'platform_default',
    dormancy_threshold_days             INTEGER[]   DEFAULT '{7,14,28}',
    payment_risk_enabled                BOOLEAN     DEFAULT true,
    transaction_dormancy_threshold_days INTEGER[]   DEFAULT '{14,30}',
    feature_adoption_gap_days           INTEGER     DEFAULT 30,
    competitor_watchlist                JSONB       DEFAULT '[]',
    -- LEGACY FIELDS — NEVER WIRED TO BYPASS APPROVAL. PRD V2 REQUIRES 100% RM APPROVAL, NO EXCEPTIONS.
    auto_approve_birthday               BOOLEAN     DEFAULT false,
    auto_approve_sip_reminder           BOOLEAN     DEFAULT false,
    auto_approve_locked                 BOOLEAN     DEFAULT true,
    created_at                          TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at                          TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Seed the single platform-wide row.
INSERT INTO settings (settings_key) VALUES ('platform_default');
