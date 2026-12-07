-- ============================================================================
-- EcoCircuit AI: 01_ewaste_views.sql
-- Purpose: Core E-Waste analytical views and materialized views.
-- ============================================================================

-- 1. Total e-waste summary
CREATE OR REPLACE VIEW analytics.vw_total_ewaste AS
SELECT
    COUNT(*) AS total_records,
    COALESCE(SUM(generated_quantity_kg), 0) AS total_generated_kg,
    COALESCE(SUM(collected_quantity_kg), 0) AS total_collected_kg,
    COALESCE(SUM(recycled_quantity_kg), 0) AS total_recycled_kg,
    COALESCE(SUM(disposed_quantity_kg), 0) AS total_disposed_kg,
    CASE
        WHEN COALESCE(SUM(generated_quantity_kg), 0) > 0
        THEN ROUND((SUM(collected_quantity_kg) / SUM(generated_quantity_kg)) * 100, 2)
        ELSE 0.00
    END AS collection_rate_pct,
    CASE
        WHEN COALESCE(SUM(generated_quantity_kg), 0) > 0
        THEN ROUND((SUM(recycled_quantity_kg) / SUM(generated_quantity_kg)) * 100, 2)
        ELSE 0.00
    END AS recycling_rate_of_generated_pct,
    CASE
        WHEN COALESCE(SUM(collected_quantity_kg), 0) > 0
        THEN ROUND((SUM(recycled_quantity_kg) / SUM(collected_quantity_kg)) * 100, 2)
        ELSE 0.00
    END AS recycling_efficiency_of_collected_pct
FROM lifecycle.ewaste_records;

-- 2. Category-wise e-waste with ranking
CREATE OR REPLACE VIEW analytics.vw_category_ewaste AS
SELECT
    pc.category_id,
    pc.category_name,
    COALESCE(SUM(er.generated_quantity_kg), 0) AS generated_kg,
    COALESCE(SUM(er.collected_quantity_kg), 0) AS collected_kg,
    COALESCE(SUM(er.recycled_quantity_kg), 0) AS recycled_kg,
    COALESCE(SUM(er.disposed_quantity_kg), 0) AS disposed_kg,
    CASE
        WHEN COALESCE(SUM(er.generated_quantity_kg), 0) > 0
        THEN ROUND((SUM(er.recycled_quantity_kg) / SUM(er.generated_quantity_kg)) * 100, 2)
        ELSE 0.00
    END AS recycling_pct,
    RANK() OVER (ORDER BY COALESCE(SUM(er.generated_quantity_kg), 0) DESC) AS ewaste_rank
FROM core.product_categories pc
LEFT JOIN core.products p ON p.category_id = pc.category_id
LEFT JOIN lifecycle.ewaste_records er ON er.product_id = p.product_id
GROUP BY pc.category_id, pc.category_name;

-- 3. Region-wise e-waste
CREATE OR REPLACE VIEW analytics.vw_regional_ewaste AS
SELECT
    r.region_id,
    r.region_name,
    r.continent,
    r.iso3_code,
    COALESCE(SUM(er.generated_quantity_kg), 0) AS generated_kg,
    COALESCE(SUM(er.collected_quantity_kg), 0) AS collected_kg,
    COALESCE(SUM(er.recycled_quantity_kg), 0) AS recycled_kg,
    COALESCE(SUM(er.disposed_quantity_kg), 0) AS disposed_kg,
    CASE
        WHEN COALESCE(SUM(er.generated_quantity_kg), 0) > 0
        THEN ROUND((SUM(er.recycled_quantity_kg) / SUM(er.generated_quantity_kg)) * 100, 2)
        ELSE 0.00
    END AS recycling_pct,
    DENSE_RANK() OVER (ORDER BY COALESCE(SUM(er.generated_quantity_kg), 0) DESC) AS region_rank
FROM core.regions r
LEFT JOIN lifecycle.ewaste_records er ON er.region_id = r.region_id
GROUP BY r.region_id, r.region_name, r.continent, r.iso3_code;

-- 4. Recycling efficiency by facility & method
CREATE OR REPLACE VIEW analytics.vw_recycling_efficiency AS
SELECT
    rf.facility_id,
    rf.facility_name,
    r.region_name,
    rr.recycling_method,
    COUNT(rr.recycling_id) AS batch_count,
    COALESCE(SUM(rr.received_quantity_kg), 0) AS total_received_kg,
    COALESCE(SUM(rr.recovered_quantity_kg), 0) AS total_recovered_kg,
    COALESCE(SUM(rr.rejected_quantity_kg), 0) AS total_rejected_kg,
    CASE
        WHEN COALESCE(SUM(rr.received_quantity_kg), 0) > 0
        THEN ROUND((SUM(rr.recovered_quantity_kg) / SUM(rr.received_quantity_kg)) * 100, 2)
        ELSE 0.00
    END AS recovery_efficiency_pct,
    CASE
        WHEN COALESCE(SUM(rr.received_quantity_kg), 0) > 0
        THEN ROUND((SUM(rr.rejected_quantity_kg) / SUM(rr.received_quantity_kg)) * 100, 2)
        ELSE 0.00
    END AS rejection_pct
FROM lifecycle.recycling_facilities rf
JOIN core.regions r ON r.region_id = rf.region_id
LEFT JOIN lifecycle.recycling_records rr ON rr.facility_id = rf.facility_id
GROUP BY rf.facility_id, rf.facility_name, r.region_name, rr.recycling_method;

-- 5. Annual e-waste growth (YoY using LAG, running total, 3-year moving average)
CREATE OR REPLACE VIEW analytics.vw_annual_ewaste_growth AS
WITH yearly AS (
    SELECT
        reporting_year,
        SUM(generated_quantity_kg) AS generated_kg,
        SUM(collected_quantity_kg) AS collected_kg,
        SUM(recycled_quantity_kg) AS recycled_kg,
        SUM(disposed_quantity_kg) AS disposed_kg
    FROM lifecycle.ewaste_records
    GROUP BY reporting_year
)
SELECT
    reporting_year,
    generated_kg,
    collected_kg,
    recycled_kg,
    disposed_kg,
    LAG(generated_kg) OVER (ORDER BY reporting_year) AS prev_year_generated_kg,
    CASE
        WHEN LAG(generated_kg) OVER (ORDER BY reporting_year) > 0
        THEN ROUND(
            ((generated_kg - LAG(generated_kg) OVER (ORDER BY reporting_year))
            / LAG(generated_kg) OVER (ORDER BY reporting_year)) * 100, 2
        )
        ELSE NULL
    END AS yoy_growth_pct,
    SUM(generated_kg) OVER (ORDER BY reporting_year ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cumulative_generated_kg,
    ROUND(
        AVG(generated_kg) OVER (ORDER BY reporting_year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2
    ) AS rolling_3yr_avg_generated_kg
FROM yearly
ORDER BY reporting_year;

-- 6. Materialized view for fast dashboard annual/regional aggregation
CREATE MATERIALIZED VIEW IF NOT EXISTS analytics.mv_monthly_ewaste_summary AS
SELECT
    er.reporting_year,
    r.region_id,
    r.region_name,
    pc.category_id,
    pc.category_name,
    SUM(er.generated_quantity_kg) AS generated_kg,
    SUM(er.collected_quantity_kg) AS collected_kg,
    SUM(er.recycled_quantity_kg) AS recycled_kg,
    SUM(er.disposed_quantity_kg) AS disposed_kg
FROM lifecycle.ewaste_records er
JOIN core.regions r ON r.region_id = er.region_id
JOIN core.products p ON p.product_id = er.product_id
JOIN core.product_categories pc ON pc.category_id = p.category_id
GROUP BY er.reporting_year, r.region_id, r.region_name, pc.category_id, pc.category_name
WITH DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS analytics.mv_material_recovery_summary AS
SELECT
    m.material_id,
    m.material_name,
    m.material_type,
    COUNT(rr.recycling_id) AS batches,
    COALESCE(SUM(rr.received_quantity_kg), 0) AS received_kg,
    COALESCE(SUM(rr.recovered_quantity_kg), 0) AS recovered_kg,
    COALESCE(SUM(rr.rejected_quantity_kg), 0) AS rejected_kg,
    ROUND(COALESCE(SUM(rr.recovered_quantity_kg), 0) * m.unit_recovery_value_usd, 2) AS estimated_recovery_value_usd
FROM core.materials m
LEFT JOIN lifecycle.recycling_records rr ON rr.material_id = m.material_id
GROUP BY m.material_id, m.material_name, m.material_type, m.unit_recovery_value_usd
WITH DATA;
