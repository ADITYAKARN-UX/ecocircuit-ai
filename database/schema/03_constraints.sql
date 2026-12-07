-- ============================================================================
-- EcoCircuit AI: 03_constraints.sql
-- Purpose: Foreign keys, CHECK constraints, and referential integrity rules.
-- ============================================================================

-- Audit
ALTER TABLE audit.etl_runs
    ADD CONSTRAINT fk_etl_runs_dataset
    FOREIGN KEY (dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL;

ALTER TABLE audit.dataset_registry
    ADD CONSTRAINT chk_dataset_synthetic_or_real
    CHECK (synthetic_or_real IN ('real', 'synthetic', 'hybrid')),
    ADD CONSTRAINT chk_dataset_quality_score
    CHECK (data_quality_score >= 0 AND data_quality_score <= 100);

-- Core: Product Categories (self-referencing hierarchy)
ALTER TABLE core.product_categories
    ADD CONSTRAINT fk_category_parent
    FOREIGN KEY (parent_category_id) REFERENCES core.product_categories(category_id) ON DELETE SET NULL;

-- Core: Products
ALTER TABLE core.products
    ADD CONSTRAINT fk_products_category
    FOREIGN KEY (category_id) REFERENCES core.product_categories(category_id) ON DELETE RESTRICT,
    ADD CONSTRAINT uq_products_brand_model UNIQUE (brand, model_number),
    ADD CONSTRAINT chk_products_lifespan CHECK (estimated_lifespan_months > 0),
    ADD CONSTRAINT chk_products_weight CHECK (product_weight_kg > 0);

-- Core: Materials
ALTER TABLE core.materials
    ADD CONSTRAINT chk_materials_recovery CHECK (recovery_potential >= 0 AND recovery_potential <= 100);

-- Core: Product Materials
ALTER TABLE core.product_materials
    ADD CONSTRAINT fk_pm_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_pm_material FOREIGN KEY (material_id) REFERENCES core.materials(material_id) ON DELETE RESTRICT,
    ADD CONSTRAINT chk_pm_weight CHECK (material_weight_kg >= 0),
    ADD CONSTRAINT chk_pm_pct CHECK (percentage_composition >= 0 AND percentage_composition <= 100);

-- Core: Sales
ALTER TABLE core.sales
    ADD CONSTRAINT fk_sales_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_sales_region FOREIGN KEY (region_id) REFERENCES core.regions(region_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_sales_dataset FOREIGN KEY (dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL,
    ADD CONSTRAINT chk_sales_quantity CHECK (quantity > 0),
    ADD CONSTRAINT chk_sales_unit_price CHECK (unit_price >= 0);

-- Inventory
ALTER TABLE inventory.warehouses
    ADD CONSTRAINT fk_warehouses_region FOREIGN KEY (region_id) REFERENCES core.regions(region_id) ON DELETE RESTRICT,
    ADD CONSTRAINT chk_warehouses_capacity CHECK (capacity_units > 0);

ALTER TABLE inventory.inventory
    ADD CONSTRAINT fk_inv_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_inv_warehouse FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses(warehouse_id) ON DELETE RESTRICT,
    ADD CONSTRAINT chk_inv_quantities CHECK (available_quantity >= 0 AND reserved_quantity >= 0 AND damaged_quantity >= 0);

ALTER TABLE inventory.inventory_transactions
    ADD CONSTRAINT fk_inv_tx_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_inv_tx_warehouse FOREIGN KEY (warehouse_id) REFERENCES inventory.warehouses(warehouse_id) ON DELETE RESTRICT,
    ADD CONSTRAINT chk_inv_tx_type CHECK (transaction_type IN ('RECEIPT', 'SALE', 'RESERVE', 'RELEASE', 'RETURN_USABLE', 'DAMAGE', 'ADJUSTMENT', 'PRODUCTION_IN'));

ALTER TABLE inventory.production_policies
    ADD CONSTRAINT fk_policy_category FOREIGN KEY (category_id) REFERENCES core.product_categories(category_id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_policy_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE CASCADE,
    ADD CONSTRAINT chk_policy_rates CHECK (return_usability_rate >= 0 AND return_usability_rate <= 1 AND component_recovery_rate >= 0 AND component_recovery_rate <= 1);

-- Lifecycle
ALTER TABLE lifecycle.product_lifecycle
    ADD CONSTRAINT fk_lifecycle_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_lifecycle_region FOREIGN KEY (region_id) REFERENCES core.regions(region_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_lifecycle_dataset FOREIGN KEY (dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL,
    ADD CONSTRAINT chk_lifecycle_status CHECK (lifecycle_status IN ('IN_USE', 'IN_REPAIR', 'RETURNED', 'DISPOSED', 'RECYCLED')),
    ADD CONSTRAINT chk_lifecycle_dates CHECK (disposal_date IS NULL OR disposal_date >= purchase_date);

ALTER TABLE lifecycle.repair_records
    ADD CONSTRAINT fk_repair_lifecycle FOREIGN KEY (lifecycle_id) REFERENCES lifecycle.product_lifecycle(lifecycle_id) ON DELETE CASCADE,
    ADD CONSTRAINT chk_repair_cost CHECK (repair_cost >= 0),
    ADD CONSTRAINT chk_repair_status CHECK (repair_status IN ('COMPLETED', 'IN_PROGRESS', 'FAILED', 'CANCELLED'));

ALTER TABLE lifecycle.ewaste_records
    ADD CONSTRAINT fk_ewaste_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_ewaste_region FOREIGN KEY (region_id) REFERENCES core.regions(region_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_ewaste_dataset FOREIGN KEY (dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL,
    ADD CONSTRAINT chk_ewaste_year CHECK (reporting_year BETWEEN 1990 AND 2100),
    ADD CONSTRAINT chk_ewaste_quantities CHECK (
        generated_quantity_kg >= 0
        AND collected_quantity_kg >= 0
        AND recycled_quantity_kg >= 0
        AND disposed_quantity_kg >= 0
    ),
    ADD CONSTRAINT uq_ewaste_natural UNIQUE (product_id, reporting_year, region_id, source_reference);

ALTER TABLE lifecycle.recycling_facilities
    ADD CONSTRAINT fk_facility_region FOREIGN KEY (region_id) REFERENCES core.regions(region_id) ON DELETE RESTRICT,
    ADD CONSTRAINT chk_facility_cap CHECK (processing_capacity_kg_year > 0);

ALTER TABLE lifecycle.recycling_records
    ADD CONSTRAINT fk_rec_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_rec_material FOREIGN KEY (material_id) REFERENCES core.materials(material_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_rec_facility FOREIGN KEY (facility_id) REFERENCES lifecycle.recycling_facilities(facility_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_rec_dataset FOREIGN KEY (dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL,
    ADD CONSTRAINT chk_rec_quantities CHECK (
        received_quantity_kg > 0
        AND recovered_quantity_kg >= 0
        AND rejected_quantity_kg >= 0
        AND (recovered_quantity_kg + rejected_quantity_kg) <= (received_quantity_kg + 0.001)
    );

ALTER TABLE lifecycle.battery_health
    ADD CONSTRAINT fk_battery_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_battery_dataset FOREIGN KEY (dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL,
    ADD CONSTRAINT chk_battery_metrics CHECK (
        battery_age_months >= 0
        AND charge_cycles >= 0
        AND initial_capacity > 0
        AND current_capacity >= 0
    );

-- Environment
ALTER TABLE environment.environmental_measurements
    ADD CONSTRAINT fk_env_region FOREIGN KEY (region_id) REFERENCES core.regions(region_id) ON DELETE RESTRICT,
    ADD CONSTRAINT fk_env_dataset FOREIGN KEY (dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL,
    ADD CONSTRAINT chk_env_medium CHECK (environmental_medium IN ('air', 'water', 'soil'));

ALTER TABLE environment.environmental_risk_factors
    ADD CONSTRAINT fk_risk_material FOREIGN KEY (material_id) REFERENCES core.materials(material_id) ON DELETE CASCADE,
    ADD CONSTRAINT chk_risk_medium CHECK (environmental_medium IN ('air', 'water', 'soil'));

-- Forecasting
ALTER TABLE forecasting.model_registry
    ADD CONSTRAINT fk_model_dataset FOREIGN KEY (training_dataset_id) REFERENCES audit.dataset_registry(dataset_id) ON DELETE SET NULL;

ALTER TABLE forecasting.demand_forecasts
    ADD CONSTRAINT fk_df_product FOREIGN KEY (product_id) REFERENCES core.products(product_id) ON DELETE CASCADE,
    ADD CONSTRAINT chk_df_qty CHECK (predicted_quantity >= 0),
    ADD CONSTRAINT chk_df_horizon CHECK (forecast_horizon > 0);

ALTER TABLE forecasting.ewaste_forecasts
    ADD CONSTRAINT fk_ef_region FOREIGN KEY (region_id) REFERENCES core.regions(region_id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_ef_category FOREIGN KEY (category_id) REFERENCES core.product_categories(category_id) ON DELETE SET NULL,
    ADD CONSTRAINT fk_ef_model FOREIGN KEY (model_id) REFERENCES forecasting.model_registry(model_id) ON DELETE CASCADE;

ALTER TABLE forecasting.battery_degradation_predictions
    ADD CONSTRAINT fk_bdp_battery FOREIGN KEY (battery_record_id) REFERENCES lifecycle.battery_health(battery_record_id) ON DELETE CASCADE,
    ADD CONSTRAINT fk_bdp_model FOREIGN KEY (model_id) REFERENCES forecasting.model_registry(model_id) ON DELETE CASCADE;
