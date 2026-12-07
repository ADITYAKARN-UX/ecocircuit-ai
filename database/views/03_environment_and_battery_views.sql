-- ============================================================================
-- EcoCircuit AI: 03_environment_and_battery_views.sql
-- Purpose: Environmental Intelligence (air, water, soil) & Battery Health views.
-- Note: Clearly distinguishes measured observations from documented hazards.
-- ============================================================================

-- 1. Environmental parameter summary with Z-score outlier detection
CREATE OR REPLACE VIEW analytics.vw_environmental_summary AS
WITH stats AS (
    SELECT
        environmental_medium,
        parameter_name,
        unit,
        AVG(measurement_value) AS mean_val,
        STDDEV_POP(measurement_value) AS std_val
    FROM environment.environmental_measurements
    GROUP BY environmental_medium, parameter_name, unit
)
SELECT
    em.measurement_id,
    r.region_name,
    em.measurement_date,
    em.environmental_medium,
    em.parameter_name,
    em.measurement_value,
    em.unit,
    em.monitoring_station,
    em.source_reference,
    em.is_synthetic,
    ROUND(s.mean_val, 4) AS parameter_mean,
    ROUND(s.std_val, 4) AS parameter_stddev,
    CASE
        WHEN s.std_val > 0
        THEN ROUND((em.measurement_value - s.mean_val) / s.std_val, 3)
        ELSE 0
    END AS z_score,
    CASE
        WHEN s.std_val > 0 AND ABS((em.measurement_value - s.mean_val) / s.std_val) >= 2.5
        THEN TRUE
        ELSE FALSE
    END AS is_statistical_outlier
FROM environment.environmental_measurements em
JOIN core.regions r ON r.region_id = em.region_id
JOIN stats s
    ON s.environmental_medium = em.environmental_medium
    AND s.parameter_name = em.parameter_name
    AND s.unit = em.unit;

-- 2. Battery Health degradation summary
CREATE OR REPLACE VIEW analytics.vw_battery_health_summary AS
SELECT
    p.product_id,
    p.product_name,
    bh.battery_record_id,
    bh.battery_age_months,
    bh.charge_cycles,
    bh.initial_capacity,
    bh.current_capacity,
    ROUND((bh.current_capacity / bh.initial_capacity) * 100, 2) AS state_of_health_pct,
    ROUND(((bh.initial_capacity - bh.current_capacity) / bh.initial_capacity) * 100, 2) AS capacity_fade_pct,
    bh.temperature,
    bh.observation_date,
    bh.failure_status,
    bh.source_reference,
    bh.is_synthetic
FROM lifecycle.battery_health bh
JOIN core.products p ON p.product_id = bh.product_id;
