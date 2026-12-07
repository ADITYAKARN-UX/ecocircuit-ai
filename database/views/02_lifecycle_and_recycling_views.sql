-- ============================================================================
-- EcoCircuit AI: 02_lifecycle_and_recycling_views.sql
-- Purpose: Product lifecycle, repair economics, and inventory/production views.
-- ============================================================================

-- 1. Product Lifecycle Summary (distinguishes actual completed lifespan vs ongoing)
CREATE OR REPLACE VIEW analytics.vw_product_lifecycle_summary AS
SELECT
    pc.category_name,
    p.product_id,
    p.product_name,
    p.estimated_lifespan_months,
    COUNT(pl.lifecycle_id) AS total_units_tracked,
    COUNT(pl.lifecycle_id) FILTER (WHERE pl.lifecycle_status = 'IN_USE') AS in_use_units,
    COUNT(pl.lifecycle_id) FILTER (WHERE pl.lifecycle_status IN ('DISPOSED', 'RECYCLED')) AS end_of_life_units,
    ROUND(AVG(age.age_months) FILTER (WHERE age.measurement_type = 'ACTUAL_COMPLETED_LIFESPAN'), 2) AS avg_actual_lifespan_months,
    ROUND(AVG(age.age_months) FILTER (WHERE age.measurement_type = 'ONGOING_ACTIVE_AGE'), 2) AS avg_ongoing_age_months,
    COUNT(rr.repair_id) AS total_repairs,
    COALESCE(SUM(rr.repair_cost), 0) AS total_repair_cost
FROM core.products p
JOIN core.product_categories pc ON pc.category_id = p.category_id
LEFT JOIN lifecycle.product_lifecycle pl ON pl.product_id = p.product_id
LEFT JOIN LATERAL lifecycle.fn_calculate_product_age_months(
    pl.purchase_date, pl.disposal_date, pl.lifecycle_status
) age ON TRUE
LEFT JOIN lifecycle.repair_records rr ON rr.lifecycle_id = pl.lifecycle_id
GROUP BY pc.category_name, p.product_id, p.product_name, p.estimated_lifespan_months;

-- 2. Inventory Summary View
CREATE OR REPLACE VIEW analytics.vw_inventory_summary AS
SELECT
    p.product_id,
    p.product_name,
    pc.category_name,
    p.brand,
    COALESCE(SUM(i.available_quantity), 0) AS available_quantity,
    COALESCE(SUM(i.reserved_quantity), 0) AS reserved_quantity,
    COALESCE(SUM(i.damaged_quantity), 0) AS damaged_quantity,
    COALESCE(SUM(i.available_quantity + i.reserved_quantity + i.damaged_quantity), 0) AS total_physical_stock,
    MAX(i.last_updated) AS last_updated
FROM core.products p
JOIN core.product_categories pc ON pc.category_id = p.category_id
LEFT JOIN inventory.inventory i ON i.product_id = p.product_id
GROUP BY p.product_id, p.product_name, pc.category_name, p.brand;

-- 3. Demand vs Inventory View (30-day forward window)
CREATE OR REPLACE VIEW analytics.vw_demand_vs_inventory AS
SELECT
    inv.product_id,
    inv.product_name,
    inv.category_name,
    inv.available_quantity,
    inv.reserved_quantity,
    inv.damaged_quantity,
    COALESCE(SUM(df.predicted_quantity), 0) AS forecasted_demand_30d,
    inv.available_quantity - COALESCE(SUM(df.predicted_quantity), 0) AS net_inventory_position
FROM analytics.vw_inventory_summary inv
LEFT JOIN forecasting.demand_forecasts df
    ON df.product_id = inv.product_id
    AND df.forecast_date BETWEEN CURRENT_DATE AND (CURRENT_DATE + 30)
GROUP BY inv.product_id, inv.product_name, inv.category_name,
         inv.available_quantity, inv.reserved_quantity, inv.damaged_quantity;

-- 4. Production Requirements View (calls fn_calculate_recommended_production)
CREATE OR REPLACE VIEW analytics.vw_production_requirements AS
SELECT
    p.product_id,
    p.product_name,
    pc.category_name,
    p.brand,
    rec.forecasted_demand,
    rec.safety_stock,
    rec.usable_existing_inventory,
    rec.reserved_inventory,
    rec.damaged_inventory,
    rec.expected_usable_returns,
    rec.recovered_usable_components,
    rec.required_production
FROM core.products p
JOIN core.product_categories pc ON pc.category_id = p.category_id
CROSS JOIN LATERAL analytics.fn_calculate_recommended_production(p.product_id, 30) rec
WHERE p.active_status = TRUE;
