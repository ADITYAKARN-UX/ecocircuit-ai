-- ============================================================================
-- EcoCircuit AI: 04_indexes.sql
-- Purpose: Targeted indexes on frequently filtered and joined columns.
-- Note: Avoid over-indexing low-cardinality or rarely queried columns.
-- ============================================================================

-- Core
CREATE INDEX IF NOT EXISTS idx_products_category ON core.products (category_id);
CREATE INDEX IF NOT EXISTS idx_products_active ON core.products (active_status) WHERE active_status = TRUE;
CREATE INDEX IF NOT EXISTS idx_sales_product_date ON core.sales (product_id, sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_region_date ON core.sales (region_id, sale_date);

-- Inventory
CREATE INDEX IF NOT EXISTS idx_inventory_product ON inventory.inventory (product_id);
CREATE INDEX IF NOT EXISTS idx_inv_tx_product_date ON inventory.inventory_transactions (product_id, transaction_date DESC);

-- Lifecycle & E-Waste
CREATE INDEX IF NOT EXISTS idx_lifecycle_product_status ON lifecycle.product_lifecycle (product_id, lifecycle_status);
CREATE INDEX IF NOT EXISTS idx_lifecycle_region ON lifecycle.product_lifecycle (region_id);
CREATE INDEX IF NOT EXISTS idx_repair_lifecycle_date ON lifecycle.repair_records (lifecycle_id, repair_date);
CREATE INDEX IF NOT EXISTS idx_ewaste_year_region ON lifecycle.ewaste_records (reporting_year, region_id);
CREATE INDEX IF NOT EXISTS idx_ewaste_product_year ON lifecycle.ewaste_records (product_id, reporting_year);
CREATE INDEX IF NOT EXISTS idx_recycling_date_facility ON lifecycle.recycling_records (processing_date, facility_id);
CREATE INDEX IF NOT EXISTS idx_recycling_material ON lifecycle.recycling_records (material_id);
CREATE INDEX IF NOT EXISTS idx_battery_product_cycles ON lifecycle.battery_health (product_id, charge_cycles);

-- Environment
CREATE INDEX IF NOT EXISTS idx_env_medium_date_region ON environment.environmental_measurements (environmental_medium, measurement_date, region_id);
CREATE INDEX IF NOT EXISTS idx_env_param_station ON environment.environmental_measurements (parameter_name, monitoring_station);

-- Forecasting
CREATE INDEX IF NOT EXISTS idx_demand_forecast_product_date ON forecasting.demand_forecasts (product_id, forecast_date);
