-- ============================================================================
-- EcoCircuit AI: 01_create_schemas.sql
-- Purpose: Create domain-separated schemas for normalized PostgreSQL database.
-- Timezone assumption: All TIMESTAMPTZ columns store UTC timestamps.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS inventory;
CREATE SCHEMA IF NOT EXISTS lifecycle;
CREATE SCHEMA IF NOT EXISTS environment;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS forecasting;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS staging;

COMMENT ON SCHEMA core IS 'Master reference data: products, categories, materials, regions, facilities, sales.';
COMMENT ON SCHEMA inventory IS 'Warehouse stock levels and immutable inventory transaction ledger.';
COMMENT ON SCHEMA lifecycle IS 'Product lifecycle tracking, repairs, e-waste generation, recycling, and battery health.';
COMMENT ON SCHEMA environment IS 'Environmental monitoring measurements (air, water, soil) and material hazard factors.';
COMMENT ON SCHEMA analytics IS 'Analytical views, materialized views, and reporting functions.';
COMMENT ON SCHEMA forecasting IS 'Demand forecasts, e-waste forecasts, and ML model registry.';
COMMENT ON SCHEMA audit IS 'Data provenance, dataset registry, ETL execution logs, and security audit trail.';
COMMENT ON SCHEMA staging IS 'Landing tables for ETL validation and deduplication before production load.';
