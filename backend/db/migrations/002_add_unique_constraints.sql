-- ============================================================
-- Day 2: Unique constraints required for upsert logic
-- (seed.py and CAS ingestion upsert on these columns)
-- ============================================================

ALTER TABLE clients ADD CONSTRAINT clients_pan_unique UNIQUE (pan);
ALTER TABLE portfolios ADD CONSTRAINT portfolios_client_folio_unique UNIQUE (client_id, folio_number);
