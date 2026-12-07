-- ============================================================================
-- EcoCircuit AI: 05_roles_security.sql
-- Purpose: Role-based access control (RBAC) separating read-only explorer
--          privileges from application read-write privileges.
-- Note: Passwords should be set via environment/setup script, never hardcoded.
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecocircuit_readonly') THEN
        CREATE ROLE ecocircuit_readonly LOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ecocircuit_app') THEN
        CREATE ROLE ecocircuit_app LOGIN;
    END IF;
END
$$;

-- Revoke public defaults
REVOKE ALL ON SCHEMA public FROM PUBLIC;

-- Grant USAGE on analytical & domain schemas to readonly role
GRANT USAGE ON SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit TO ecocircuit_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit TO ecocircuit_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit
    GRANT SELECT ON TABLES TO ecocircuit_readonly;

-- Explicitly deny access to staging and write functions for readonly
REVOKE ALL ON SCHEMA staging FROM ecocircuit_readonly;

-- Grant read-write on domain schemas to app role (still not superuser)
GRANT USAGE ON SCHEMA core, inventory, lifecycle, environment, analytics, forecasting, audit, staging TO ecocircuit_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging TO ecocircuit_app;
GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO ecocircuit_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging TO ecocircuit_app;

ALTER DEFAULT PRIVILEGES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ecocircuit_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA core, inventory, lifecycle, environment, forecasting, audit, staging
    GRANT USAGE, SELECT ON SEQUENCES TO ecocircuit_app;
