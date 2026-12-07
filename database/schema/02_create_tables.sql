-- ============================================================================
-- EcoCircuit AI: 02_create_tables.sql
-- Purpose: Normalized PostgreSQL 16+ table definitions across domain schemas.
-- Precision: NUMERIC used for financial, weight, capacity, and environmental values.
-- Timestamps: TIMESTAMPTZ used for all timestamped events (UTC assumed).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- AUDIT & PROVENANCE (created early so data tables can reference dataset_id)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit.dataset_registry (
    dataset_id           BIGSERIAL PRIMARY KEY,
    dataset_name         VARCHAR(200) NOT NULL UNIQUE,
    publisher            VARCHAR(200) NOT NULL,
    source_url           TEXT NOT NULL,
    download_date        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    license_information  TEXT NOT NULL,
    data_period          VARCHAR(100),
    geographic_coverage  VARCHAR(150),
    data_quality_status  VARCHAR(50) NOT NULL DEFAULT 'verified',
    synthetic_or_real    VARCHAR(20) NOT NULL,
    row_count            INTEGER NOT NULL DEFAULT 0,
    column_count         INTEGER NOT NULL DEFAULT 0,
    missing_values_count INTEGER NOT NULL DEFAULT 0,
    duplicate_count      INTEGER NOT NULL DEFAULT 0,
    data_quality_score   NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    notes                TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audit.etl_runs (
    etl_run_id           BIGSERIAL PRIMARY KEY,
    pipeline_name        VARCHAR(150) NOT NULL,
    dataset_id           BIGINT,
    started_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at         TIMESTAMPTZ,
    status               VARCHAR(30) NOT NULL DEFAULT 'running',
    rows_extracted       INTEGER NOT NULL DEFAULT 0,
    rows_validated       INTEGER NOT NULL DEFAULT 0,
    rows_loaded          INTEGER NOT NULL DEFAULT 0,
    rows_rejected        INTEGER NOT NULL DEFAULT 0,
    error_message        TEXT
);

CREATE TABLE IF NOT EXISTS audit.audit_log (
    audit_id             BIGSERIAL PRIMARY KEY,
    schema_name          VARCHAR(64) NOT NULL,
    table_name           VARCHAR(64) NOT NULL,
    operation            VARCHAR(16) NOT NULL,
    record_pk            TEXT,
    changed_by           VARCHAR(100) NOT NULL DEFAULT CURRENT_USER,
    changed_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    old_data             JSONB,
    new_data             JSONB
);

-- ----------------------------------------------------------------------------
-- CORE SCHEMA: Regions, Categories, Products, Materials, Sales
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.regions (
    region_id            BIGSERIAL PRIMARY KEY,
    region_name          VARCHAR(150) NOT NULL UNIQUE,
    country_code         VARCHAR(10),
    iso3_code            VARCHAR(3),
    continent            VARCHAR(60) NOT NULL,
    subregion            VARCHAR(100),
    population_millions  NUMERIC(12, 4),
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS core.product_categories (
    category_id          BIGSERIAL PRIMARY KEY,
    category_name        VARCHAR(120) NOT NULL UNIQUE,
    parent_category_id   BIGINT,
    description          TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS core.products (
    product_id                BIGSERIAL PRIMARY KEY,
    product_name              VARCHAR(200) NOT NULL,
    category_id               BIGINT NOT NULL,
    brand                     VARCHAR(100) NOT NULL,
    model_number              VARCHAR(120) NOT NULL,
    material_composition      JSONB,
    estimated_lifespan_months INTEGER NOT NULL,
    product_weight_kg         NUMERIC(10, 4) NOT NULL,
    launch_date               DATE,
    active_status             BOOLEAN NOT NULL DEFAULT TRUE,
    created_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS core.materials (
    material_id                   BIGSERIAL PRIMARY KEY,
    material_name                 VARCHAR(120) NOT NULL UNIQUE,
    material_type                 VARCHAR(60) NOT NULL,
    recovery_potential            NUMERIC(5, 2) NOT NULL,
    documented_hazard_information TEXT,
    unit_recovery_value_usd       NUMERIC(12, 2) NOT NULL DEFAULT 0.00,
    created_at                    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS core.product_materials (
    product_id             BIGINT NOT NULL,
    material_id            BIGINT NOT NULL,
    material_weight_kg     NUMERIC(10, 5) NOT NULL,
    percentage_composition NUMERIC(6, 3) NOT NULL,
    PRIMARY KEY (product_id, material_id)
);

CREATE TABLE IF NOT EXISTS core.sales (
    sale_id          BIGSERIAL PRIMARY KEY,
    product_id       BIGINT NOT NULL,
    sale_date        DATE NOT NULL,
    quantity         INTEGER NOT NULL,
    unit_price       NUMERIC(12, 2) NOT NULL,
    region_id        BIGINT NOT NULL,
    customer_segment VARCHAR(60) NOT NULL,
    is_synthetic     BOOLEAN NOT NULL DEFAULT TRUE,
    dataset_id       BIGINT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- INVENTORY SCHEMA: Warehouses, Inventory, Transactions, Production Policies
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS inventory.warehouses (
    warehouse_id   BIGSERIAL PRIMARY KEY,
    warehouse_name VARCHAR(150) NOT NULL UNIQUE,
    region_id      BIGINT NOT NULL,
    capacity_units INTEGER NOT NULL,
    active_status  BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS inventory.inventory (
    inventory_id       BIGSERIAL PRIMARY KEY,
    product_id         BIGINT NOT NULL,
    warehouse_id       BIGINT NOT NULL,
    available_quantity INTEGER NOT NULL DEFAULT 0,
    reserved_quantity  INTEGER NOT NULL DEFAULT 0,
    damaged_quantity   INTEGER NOT NULL DEFAULT 0,
    last_updated       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (product_id, warehouse_id)
);

CREATE TABLE IF NOT EXISTS inventory.inventory_transactions (
    transaction_id   BIGSERIAL PRIMARY KEY,
    product_id       BIGINT NOT NULL,
    warehouse_id     BIGINT NOT NULL,
    transaction_type VARCHAR(40) NOT NULL,
    quantity         INTEGER NOT NULL,
    transaction_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reference_id     VARCHAR(120),
    notes            TEXT
);

CREATE TABLE IF NOT EXISTS inventory.production_policies (
    policy_id               BIGSERIAL PRIMARY KEY,
    category_id             BIGINT,
    product_id              BIGINT,
    safety_stock_days       INTEGER NOT NULL DEFAULT 14,
    min_safety_stock_units  INTEGER NOT NULL DEFAULT 10,
    return_usability_rate   NUMERIC(5, 4) NOT NULL DEFAULT 0.3500,
    component_recovery_rate NUMERIC(5, 4) NOT NULL DEFAULT 0.2500,
    effective_from          DATE NOT NULL DEFAULT CURRENT_DATE,
    notes                   TEXT
);

-- ----------------------------------------------------------------------------
-- LIFECYCLE SCHEMA: Lifecycle, Repairs, E-Waste, Recycling, Battery Health
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS lifecycle.product_lifecycle (
    lifecycle_id          BIGSERIAL PRIMARY KEY,
    product_id            BIGINT NOT NULL,
    serial_reference      VARCHAR(120) NOT NULL UNIQUE,
    purchase_date         DATE NOT NULL,
    installation_date     DATE,
    last_maintenance_date DATE,
    disposal_date         DATE,
    lifecycle_status      VARCHAR(40) NOT NULL,
    region_id             BIGINT NOT NULL,
    is_usable_return      BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic          BOOLEAN NOT NULL DEFAULT TRUE,
    dataset_id            BIGINT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS lifecycle.repair_records (
    repair_id            BIGSERIAL PRIMARY KEY,
    lifecycle_id         BIGINT NOT NULL,
    repair_date          DATE NOT NULL,
    component_name       VARCHAR(120) NOT NULL,
    repair_cost          NUMERIC(12, 2) NOT NULL,
    repair_status        VARCHAR(40) NOT NULL,
    replacement_required BOOLEAN NOT NULL DEFAULT FALSE,
    is_synthetic         BOOLEAN NOT NULL DEFAULT TRUE,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS lifecycle.ewaste_records (
    record_id             BIGSERIAL PRIMARY KEY,
    product_id            BIGINT NOT NULL,
    reporting_year        INTEGER NOT NULL,
    region_id             BIGINT NOT NULL,
    generated_quantity_kg NUMERIC(14, 3) NOT NULL,
    collected_quantity_kg NUMERIC(14, 3) NOT NULL DEFAULT 0,
    recycled_quantity_kg  NUMERIC(14, 3) NOT NULL DEFAULT 0,
    disposed_quantity_kg  NUMERIC(14, 3) NOT NULL DEFAULT 0,
    source_reference      TEXT NOT NULL,
    is_synthetic          BOOLEAN NOT NULL DEFAULT FALSE,
    dataset_id            BIGINT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS lifecycle.recycling_facilities (
    facility_id                 BIGSERIAL PRIMARY KEY,
    facility_name               VARCHAR(180) NOT NULL UNIQUE,
    region_id                   BIGINT NOT NULL,
    certification               VARCHAR(120),
    processing_capacity_kg_year NUMERIC(14, 2) NOT NULL,
    active_status               BOOLEAN NOT NULL DEFAULT TRUE,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS lifecycle.recycling_records (
    recycling_id          BIGSERIAL PRIMARY KEY,
    product_id            BIGINT NOT NULL,
    material_id           BIGINT NOT NULL,
    processing_date       DATE NOT NULL,
    received_quantity_kg  NUMERIC(12, 4) NOT NULL,
    recovered_quantity_kg NUMERIC(12, 4) NOT NULL,
    rejected_quantity_kg  NUMERIC(12, 4) NOT NULL,
    recycling_method      VARCHAR(100) NOT NULL,
    facility_id           BIGINT NOT NULL,
    is_usable_component   BOOLEAN NOT NULL DEFAULT FALSE,
    source_reference      TEXT NOT NULL,
    is_synthetic          BOOLEAN NOT NULL DEFAULT TRUE,
    dataset_id            BIGINT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS lifecycle.battery_health (
    battery_record_id BIGSERIAL PRIMARY KEY,
    product_id        BIGINT NOT NULL,
    battery_age_months NUMERIC(8, 2) NOT NULL,
    charge_cycles     INTEGER NOT NULL,
    initial_capacity  NUMERIC(10, 4) NOT NULL,
    current_capacity  NUMERIC(10, 4) NOT NULL,
    temperature       NUMERIC(6, 2),
    observation_date  DATE NOT NULL,
    failure_status    VARCHAR(40) NOT NULL,
    source_reference  TEXT NOT NULL,
    is_synthetic      BOOLEAN NOT NULL DEFAULT FALSE,
    dataset_id        BIGINT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- ENVIRONMENT SCHEMA: Environmental Measurements & Risk Factors
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS environment.environmental_measurements (
    measurement_id       BIGSERIAL PRIMARY KEY,
    region_id            BIGINT NOT NULL,
    measurement_date     DATE NOT NULL,
    environmental_medium VARCHAR(20) NOT NULL,
    parameter_name       VARCHAR(100) NOT NULL,
    measurement_value    NUMERIC(14, 5) NOT NULL,
    unit                 VARCHAR(40) NOT NULL,
    monitoring_station   VARCHAR(150) NOT NULL,
    source_reference     TEXT NOT NULL,
    is_synthetic         BOOLEAN NOT NULL DEFAULT FALSE,
    dataset_id           BIGINT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS environment.environmental_risk_factors (
    risk_id              BIGSERIAL PRIMARY KEY,
    material_id          BIGINT NOT NULL,
    environmental_medium VARCHAR(20) NOT NULL,
    documented_hazard    TEXT NOT NULL,
    exposure_pathway     TEXT NOT NULL,
    source_reference     TEXT NOT NULL,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- FORECASTING SCHEMA: Model Registry, Demand Forecasts, E-Waste & Battery Predictions
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS forecasting.model_registry (
    model_id            BIGSERIAL PRIMARY KEY,
    model_name          VARCHAR(150) NOT NULL,
    target_variable     VARCHAR(100) NOT NULL,
    algorithm           VARCHAR(120) NOT NULL,
    training_dataset_id BIGINT,
    training_date       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    evaluation_metrics  JSONB NOT NULL,
    model_version       VARCHAR(40) NOT NULL,
    artifact_path       TEXT,
    limitations         TEXT NOT NULL,
    UNIQUE (model_name, model_version)
);

CREATE TABLE IF NOT EXISTS forecasting.demand_forecasts (
    forecast_id        BIGSERIAL PRIMARY KEY,
    product_id         BIGINT NOT NULL,
    forecast_date      DATE NOT NULL,
    forecast_horizon   INTEGER NOT NULL,
    predicted_quantity NUMERIC(12, 2) NOT NULL,
    model_name         VARCHAR(150) NOT NULL,
    model_version      VARCHAR(40) NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS forecasting.ewaste_forecasts (
    ewaste_forecast_id  BIGSERIAL PRIMARY KEY,
    region_id           BIGINT NOT NULL,
    category_id         BIGINT,
    forecast_year       INTEGER NOT NULL,
    predicted_ewaste_kg NUMERIC(14, 3) NOT NULL,
    lower_ci_kg         NUMERIC(14, 3),
    upper_ci_kg         NUMERIC(14, 3),
    model_id            BIGINT NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS forecasting.battery_degradation_predictions (
    prediction_id      BIGSERIAL PRIMARY KEY,
    battery_record_id  BIGINT NOT NULL,
    predicted_capacity NUMERIC(10, 4) NOT NULL,
    actual_capacity    NUMERIC(10, 4) NOT NULL,
    residual           NUMERIC(10, 4) NOT NULL,
    model_id           BIGINT NOT NULL,
    predicted_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- STAGING SCHEMA: Landing tables for ETL deduplication & validation
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS staging.raw_ewaste_import (
    staging_id            BIGSERIAL PRIMARY KEY,
    batch_id              VARCHAR(80) NOT NULL,
    country_or_region     VARCHAR(150),
    iso3_code             VARCHAR(10),
    reporting_year        INTEGER,
    category_name         VARCHAR(120),
    generated_quantity_kg NUMERIC(14, 3),
    collected_quantity_kg NUMERIC(14, 3),
    recycled_quantity_kg  NUMERIC(14, 3),
    disposed_quantity_kg  NUMERIC(14, 3),
    source_reference      TEXT,
    validation_status     VARCHAR(30) DEFAULT 'pending',
    validation_error      TEXT,
    loaded_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS staging.raw_battery_import (
    staging_id         BIGSERIAL PRIMARY KEY,
    batch_id           VARCHAR(80) NOT NULL,
    product_name       VARCHAR(200),
    battery_age_months NUMERIC(8, 2),
    charge_cycles      INTEGER,
    initial_capacity   NUMERIC(10, 4),
    current_capacity   NUMERIC(10, 4),
    temperature        NUMERIC(6, 2),
    observation_date   DATE,
    failure_status     VARCHAR(40),
    source_reference   TEXT,
    validation_status  VARCHAR(30) DEFAULT 'pending',
    validation_error   TEXT,
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS staging.raw_environment_import (
    staging_id           BIGSERIAL PRIMARY KEY,
    batch_id             VARCHAR(80) NOT NULL,
    region_name          VARCHAR(150),
    measurement_date     DATE,
    environmental_medium VARCHAR(20),
    parameter_name       VARCHAR(100),
    measurement_value    NUMERIC(14, 5),
    unit                 VARCHAR(40),
    monitoring_station   VARCHAR(150),
    source_reference     TEXT,
    validation_status    VARCHAR(30) DEFAULT 'pending',
    validation_error     TEXT,
    loaded_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
