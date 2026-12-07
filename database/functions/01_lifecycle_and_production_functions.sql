-- ============================================================================
-- EcoCircuit AI: 01_lifecycle_and_production_functions.sql
-- Purpose: Stored SQL functions for lifecycle age, production optimization,
--          and environmental outlier/z-score calculations.
-- ============================================================================

-- 1. Calculate product age in months based on valid lifecycle dates.
--    Labels whether the lifespan is actual (disposed/recycled) or ongoing estimate.
CREATE OR REPLACE FUNCTION lifecycle.fn_calculate_product_age_months(
    p_purchase_date DATE,
    p_disposal_date DATE,
    p_lifecycle_status VARCHAR
)
RETURNS TABLE (
    age_months NUMERIC(10, 2),
    measurement_type VARCHAR(30)
)
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    IF p_purchase_date IS NULL THEN
        RETURN QUERY SELECT NULL::NUMERIC(10, 2), 'INCOMPLETE_DATES'::VARCHAR(30);
        RETURN;
    END IF;

    IF p_disposal_date IS NOT NULL AND p_disposal_date >= p_purchase_date THEN
        RETURN QUERY SELECT
            ROUND(((p_disposal_date - p_purchase_date)::NUMERIC / 30.4375), 2),
            'ACTUAL_COMPLETED_LIFESPAN'::VARCHAR(30);
    ELSIF p_lifecycle_status IN ('DISPOSED', 'RECYCLED') AND p_disposal_date IS NULL THEN
        -- Incomplete disposal date: cannot compute actual lifespan
        RETURN QUERY SELECT
            NULL::NUMERIC(10, 2),
            'INCOMPLETE_DISPOSAL_DATE'::VARCHAR(30);
    ELSE
        RETURN QUERY SELECT
            ROUND(((CURRENT_DATE - p_purchase_date)::NUMERIC / 30.4375), 2),
            'ONGOING_ACTIVE_AGE'::VARCHAR(30);
    END IF;
END;
$$;

-- 2. Smart Production Optimization Function
--    Core formula:
--      Required Production = MAX(0, Forecasted Demand + Safety Stock
--                                - Usable Existing Inventory
--                                - Expected Usable Returns
--                                - Recovered Usable Components)
--    Anti-double-counting:
--      - Usable Existing Inventory = SUM(available_quantity) only (excludes reserved & damaged)
--      - Expected Usable Returns = COUNT of lifecycle units with status='RETURNED' AND is_usable_return=TRUE
--        weighted by policy return_usability_rate (only units NOT yet receipted into inventory)
--      - Recovered Usable Components = floor(SUM(recovered_quantity_kg) / product_weight_kg)
--        only where is_usable_component = TRUE AND processing_date >= CURRENT_DATE - 30 days
CREATE OR REPLACE FUNCTION analytics.fn_calculate_recommended_production(
    p_product_id BIGINT,
    p_horizon_days INTEGER DEFAULT 30
)
RETURNS TABLE (
    product_id BIGINT,
    forecasted_demand NUMERIC(12, 2),
    safety_stock NUMERIC(12, 2),
    usable_existing_inventory BIGINT,
    reserved_inventory BIGINT,
    damaged_inventory BIGINT,
    expected_usable_returns NUMERIC(12, 2),
    recovered_usable_components NUMERIC(12, 2),
    required_production NUMERIC(12, 2)
)
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_category_id BIGINT;
    v_weight_kg NUMERIC(10, 4);
    v_safety_days INTEGER := 14;
    v_min_safety INTEGER := 10;
    v_return_rate NUMERIC(5, 4) := 0.35;
    v_comp_rate NUMERIC(5, 4) := 0.25;
    v_forecast NUMERIC(12, 2) := 0;
    v_avail BIGINT := 0;
    v_res BIGINT := 0;
    v_dmg BIGINT := 0;
    v_returns NUMERIC(12, 2) := 0;
    v_recovered NUMERIC(12, 2) := 0;
    v_safety NUMERIC(12, 2) := 0;
    v_req NUMERIC(12, 2) := 0;
BEGIN
    SELECT p.category_id, p.product_weight_kg
    INTO v_category_id, v_weight_kg
    FROM core.products p
    WHERE p.product_id = p_product_id;

    IF NOT FOUND THEN
        RETURN;
    END IF;

    -- Fetch product-specific policy first, fallback to category-level policy
    SELECT
        COALESCE(pp.safety_stock_days, 14),
        COALESCE(pp.min_safety_stock_units, 10),
        COALESCE(pp.return_usability_rate, 0.35),
        COALESCE(pp.component_recovery_rate, 0.25)
    INTO v_safety_days, v_min_safety, v_return_rate, v_comp_rate
    FROM inventory.production_policies pp
    WHERE pp.product_id = p_product_id OR pp.category_id = v_category_id
    ORDER BY (pp.product_id IS NOT NULL) DESC, pp.effective_from DESC
    LIMIT 1;

    -- Forecasted demand within horizon
    SELECT COALESCE(SUM(df.predicted_quantity), 0)
    INTO v_forecast
    FROM forecasting.demand_forecasts df
    WHERE df.product_id = p_product_id
      AND df.forecast_date BETWEEN CURRENT_DATE AND (CURRENT_DATE + p_horizon_days);

    -- Current inventory breakdown
    SELECT
        COALESCE(SUM(i.available_quantity), 0),
        COALESCE(SUM(i.reserved_quantity), 0),
        COALESCE(SUM(i.damaged_quantity), 0)
    INTO v_avail, v_res, v_dmg
    FROM inventory.inventory i
    WHERE i.product_id = p_product_id;

    -- Expected usable returns (only RETURNED units not yet re-stocked)
    SELECT COALESCE(COUNT(*) * v_return_rate, 0)
    INTO v_returns
    FROM lifecycle.product_lifecycle pl
    WHERE pl.product_id = p_product_id
      AND pl.lifecycle_status = 'RETURNED'
      AND pl.is_usable_return = TRUE;

    -- Recovered usable components (last 30 days, explicitly flagged)
    IF v_weight_kg > 0 THEN
        SELECT COALESCE(SUM(rr.recovered_quantity_kg) / v_weight_kg * v_comp_rate, 0)
        INTO v_recovered
        FROM lifecycle.recycling_records rr
        WHERE rr.product_id = p_product_id
          AND rr.is_usable_component = TRUE
          AND rr.processing_date >= (CURRENT_DATE - INTERVAL '30 days');
    END IF;

    v_safety := GREATEST(
        v_min_safety::NUMERIC,
        ROUND((v_forecast / GREATEST(p_horizon_days, 1)::NUMERIC) * v_safety_days, 2)
    );

    v_req := GREATEST(
        0,
        ROUND(v_forecast + v_safety - v_avail - v_returns - v_recovered, 2)
    );

    RETURN QUERY SELECT
        p_product_id,
        v_forecast,
        v_safety,
        v_avail,
        v_res,
        v_dmg,
        ROUND(v_returns, 2),
        ROUND(v_recovered, 2),
        v_req;
END;
$$;
