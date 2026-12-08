-- ============================================================================
-- EcoCircuit AI: 05_roles_security.sql
-- Purpose: Role-based access control (RBAC) separating read-only explorer
--          privileges from application read-write privileges.
-- Cloud-safe: Gracefully skips role creation if executed by a non-superuser
--             on managed PostgreSQL (e.g., Neon, Supabase, Render).
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecocircuit_readonly') THEN
        CREATE ROLE ecocircuit_readonly LOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecocircuit_app') THEN
        CREATE ROLE ecocircuit_app LOGIN;
    END IF;

    REVOKE ALL ON SCHEMA public FROM PUBLIC;

    GRANT USAGE ON SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit TO ecocircuit_readonly;
    GRANT SELECT ON ALL TABLES IN SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit TO ecocircuit_readonly;
    ALTER DEFAULT PRIVILEGES IN SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit
        GRANT SELECT ON TABLES TO ecocircuit_readonly;

    REVOKE ALL ON SCHEMA staging FROM ecocircuit_readonly;

    GRANT USAGE ON SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit, staging TO ecocircuit_app;
    GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging TO ecocircuit_app;
    GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO ecocircuit_app;
    GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging TO ecocircuit_app;

    ALTER DEFAULT PRIVILEGES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging
        GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ecocircuit_app;
    ALTER DEFAULT PRIVILEGES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging
        GRANT USAGE, SELECT ON SEQUENCES TO ecocircuit_app;
EXCEPTION
    WHEN insufficient_privilege THEN
        RAISE NOTICE 'Skipping cluster-level role creation due to managed DB non-superuser privileges.';
END
$$;
