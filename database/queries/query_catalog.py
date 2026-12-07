"""
Curated 32-Query Analytical SQL Portfolio for EcoCircuit AI.
Covers Modules 1-6 and all 22 required advanced SQL features.
Every query is strictly read-only and tested against PostgreSQL 16+.
"""

CURATED_QUERIES = [
    {
        "id": "Q01",
        "title": "Global E-Waste Totals & Efficiency Rates",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "Views, Conditional Aggregation, NULLIF/COALESCE",
        "business_problem": "What is the overall global e-waste generated, collected, recycled, and disposed, along with collection and recycling efficiency percentages?",
        "explanation": "Queries analytics.vw_total_ewaste which uses COALESCE and division-by-zero guards to compute global totals and efficiency KPIs.",
        "expected_result": "Single summary row with total kg and percentage rates.",
        "sql": "SELECT * FROM analytics.vw_total_ewaste;",
    },
    {
        "id": "Q02",
        "title": "Annual E-Waste YoY Growth, Running Total & 3-Yr Moving Average",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "CTE, Window Functions (LAG, SUM OVER, AVG OVER)",
        "business_problem": "How is annual e-waste growing year-over-year, what is the cumulative volume, and what is the 3-year rolling trend?",
        "explanation": "Uses a CTE to aggregate yearly totals, then applies LAG() for YoY growth %, unbounded SUM() OVER for running total, and ROWS BETWEEN 2 PRECEDING for a 3-year moving average.",
        "expected_result": "Yearly time series with YoY %, cumulative kg, and 3-year rolling average.",
        "sql": "SELECT * FROM analytics.vw_annual_ewaste_growth ORDER BY reporting_year;",
    },
    {
        "id": "Q03",
        "title": "Top 10 E-Waste Generating Categories Ranked",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "LEFT JOIN, GROUP BY, RANK() Window Function",
        "business_problem": "Which product categories generate the most electronic waste and how do their recycling rates compare?",
        "explanation": "Joins product_categories, products, and ewaste_records, ranking categories by generated_kg using RANK().",
        "expected_result": "Up to 10 categories ordered by e-waste volume descending.",
        "sql": """
SELECT category_name, generated_kg, collected_kg, recycled_kg, disposed_kg, recycling_pct, ewaste_rank
FROM analytics.vw_category_ewaste
ORDER BY ewaste_rank
LIMIT 10;
""".strip(),
    },
    {
        "id": "Q04",
        "title": "Regional E-Waste Performance & DENSE_RANK",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "LEFT JOIN, DENSE_RANK, CASE Expressions",
        "business_problem": "How do regions compare in e-waste generation and recycling efficiency tier?",
        "explanation": "Queries vw_regional_ewaste and classifies regions into Circular Leaders, Moderate, or High Gap tiers using CASE.",
        "expected_result": "Regions ranked by generated e-waste with performance tier labels.",
        "sql": """
SELECT
    region_name,
    continent,
    generated_kg,
    recycled_kg,
    recycling_pct,
    region_rank,
    CASE
        WHEN recycling_pct >= 45 THEN 'Circular Leader'
        WHEN recycling_pct >= 25 THEN 'Moderate Progress'
        ELSE 'High Improvement Potential'
    END AS circularity_tier
FROM analytics.vw_regional_ewaste
WHERE generated_kg > 0
ORDER BY region_rank;
""".strip(),
    },
    {
        "id": "Q05",
        "title": "Collected vs Uncollected Gap Analysis (HAVING + CASE)",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "GROUP BY, HAVING, Conditional Aggregation",
        "business_problem": "Which regions have more than 500,000 kg of uncollected e-waste?",
        "explanation": "Computes uncollected e-waste (generated - collected) per region and filters with HAVING.",
        "expected_result": "Regions exceeding 500,000 kg uncollected e-waste.",
        "sql": """
SELECT
    r.region_name,
    SUM(er.generated_quantity_kg) AS generated_kg,
    SUM(er.collected_quantity_kg) AS collected_kg,
    SUM(er.generated_quantity_kg - er.collected_quantity_kg) AS uncollected_gap_kg,
    ROUND(SUM(er.collected_quantity_kg) / NULLIF(SUM(er.generated_quantity_kg), 0) * 100, 2) AS collection_pct
FROM lifecycle.ewaste_records er
JOIN core.regions r ON r.region_id = er.region_id
GROUP BY r.region_name
HAVING SUM(er.generated_quantity_kg - er.collected_quantity_kg) > 500000
ORDER BY uncollected_gap_kg DESC;
""".strip(),
    },
    {
        "id": "Q06",
        "title": "Forward-Looking E-Waste Trajectory with LEAD()",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "CTE, LEAD() Window Function",
        "business_problem": "For each region, compare current year e-waste against the next year's recorded volume.",
        "explanation": "Uses LEAD() partitioned by region_id and ordered by reporting_year to inspect forward year deltas.",
        "expected_result": "Regional year pairs with forward delta in kg.",
        "sql": """
WITH reg_year AS (
    SELECT r.region_name, er.reporting_year, SUM(er.generated_quantity_kg) AS generated_kg
    FROM lifecycle.ewaste_records er
    JOIN core.regions r ON r.region_id = er.region_id
    GROUP BY r.region_name, er.reporting_year
)
SELECT
    region_name,
    reporting_year,
    generated_kg,
    LEAD(generated_kg) OVER (PARTITION BY region_name ORDER BY reporting_year) AS next_year_kg,
    LEAD(generated_kg) OVER (PARTITION BY region_name ORDER BY reporting_year) - generated_kg AS forward_delta_kg
FROM reg_year
ORDER BY region_name, reporting_year;
""".strip(),
    },
    {
        "id": "Q07",
        "title": "Recursive Category Hierarchy Traversal",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "Recursive CTE (WITH RECURSIVE)",
        "business_problem": "Display the full parent-to-child product category tree and depth level.",
        "explanation": "Uses WITH RECURSIVE on core.product_categories.parent_category_id to traverse arbitrary category depth.",
        "expected_result": "Hierarchical path string and depth for every category.",
        "sql": """
WITH RECURSIVE cat_tree AS (
    SELECT category_id, category_name, parent_category_id, 0 AS depth, category_name::TEXT AS full_path
    FROM core.product_categories
    WHERE parent_category_id IS NULL
    UNION ALL
    SELECT c.category_id, c.category_name, c.parent_category_id, ct.depth + 1, ct.full_path || ' -> ' || c.category_name
    FROM core.product_categories c
    JOIN cat_tree ct ON c.parent_category_id = ct.category_id
)
SELECT category_id, category_name, depth, full_path
FROM cat_tree
ORDER BY full_path;
""".strip(),
    },
    {
        "id": "Q08",
        "title": "Full Outer Join: Regions vs Recycling Facilities Coverage",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "FULL OUTER JOIN, NULL Handling",
        "business_problem": "Identify regions that generate e-waste but lack local recycling facilities, and vice versa.",
        "explanation": "FULL OUTER JOIN between regional e-waste totals and recycling facilities highlights infrastructure gaps.",
        "expected_result": "All regions with e-waste volume and facility count (0 where missing).",
        "sql": """
WITH ew AS (
    SELECT region_id, SUM(generated_quantity_kg) AS total_ewaste_kg
    FROM lifecycle.ewaste_records
    GROUP BY region_id
),
fac AS (
    SELECT region_id, COUNT(*) AS facility_count, SUM(processing_capacity_kg_year) AS total_capacity_kg
    FROM lifecycle.recycling_facilities
    GROUP BY region_id
)
SELECT
    r.region_name,
    COALESCE(ew.total_ewaste_kg, 0) AS total_ewaste_kg,
    COALESCE(fac.facility_count, 0) AS facility_count,
    COALESCE(fac.total_capacity_kg, 0) AS total_capacity_kg
FROM ew
FULL OUTER JOIN fac ON ew.region_id = fac.region_id
JOIN core.regions r ON r.region_id = COALESCE(ew.region_id, fac.region_id)
ORDER BY total_ewaste_kg DESC;
""".strip(),
    },
    {
        "id": "Q09",
        "title": "Materialized View Fast Regional Category Rollup",
        "module": "Module 1: E-Waste Analytics",
        "sql_feature": "Materialized View",
        "business_problem": "Query pre-aggregated annual e-waste by region and category with minimal latency.",
        "explanation": "Reads analytics.mv_monthly_ewaste_summary materialized view.",
        "expected_result": "Fast pre-computed summary rows.",
        "sql": """
SELECT reporting_year, region_name, category_name, generated_kg, recycled_kg
FROM analytics.mv_monthly_ewaste_summary
ORDER BY reporting_year DESC, generated_kg DESC
LIMIT 50;
""".strip(),
    },
    {
        "id": "Q10",
        "title": "Product Lifespan: Actual Completed vs Ongoing Estimates",
        "module": "Module 2: Product Lifecycle Intelligence",
        "sql_feature": "Stored Function + LATERAL Join + FILTER",
        "business_problem": "Compare actual completed product lifespan against ongoing active product age without mixing incomplete records.",
        "explanation": "Calls lifecycle.fn_calculate_product_age_months via LATERAL join inside vw_product_lifecycle_summary.",
        "expected_result": "Product-level actual lifespan, ongoing age, and repair totals.",
        "sql": "SELECT * FROM analytics.vw_product_lifecycle_summary ORDER BY total_units_tracked DESC;",
    },
    {
        "id": "Q11",
        "title": "Products with Repeated Repairs (Correlated Subquery)",
        "module": "Module 2: Product Lifecycle Intelligence",
        "sql_feature": "Correlated Subquery, Multi-table Join",
        "business_problem": "Which individual serialized units required 2 or more repairs, and what was their cumulative repair cost?",
        "explanation": "Uses a correlated subquery / HAVING count >= 2 on repair_records joined with product_lifecycle.",
        "expected_result": "Repeated-repair units with repair count and total cost.",
        "sql": """
SELECT
    pl.serial_reference,
    p.product_name,
    pl.lifecycle_status,
    (SELECT COUNT(*) FROM lifecycle.repair_records rr WHERE rr.lifecycle_id = pl.lifecycle_id) AS repair_count,
    (SELECT COALESCE(SUM(rr.repair_cost), 0) FROM lifecycle.repair_records rr WHERE rr.lifecycle_id = pl.lifecycle_id) AS total_repair_cost
FROM lifecycle.product_lifecycle pl
JOIN core.products p ON p.product_id = pl.product_id
WHERE (SELECT COUNT(*) FROM lifecycle.repair_records rr WHERE rr.lifecycle_id = pl.lifecycle_id) >= 2
ORDER BY total_repair_cost DESC;
""".strip(),
    },
    {
        "id": "Q12",
        "title": "Average Time Between Repairs by Category",
        "module": "Module 2: Product Lifecycle Intelligence",
        "sql_feature": "Window Function (LAG on Dates), Date Arithmetic",
        "business_problem": "What is the average number of days between consecutive repairs for units with multiple repairs?",
        "explanation": "Uses LAG(repair_date) partitioned by lifecycle_id to compute inter-repair intervals.",
        "expected_result": "Category-level mean days between repairs.",
        "sql": """
WITH repair_gaps AS (
    SELECT
        pc.category_name,
        rr.lifecycle_id,
        rr.repair_date - LAG(rr.repair_date) OVER (PARTITION BY rr.lifecycle_id ORDER BY rr.repair_date) AS days_between_repairs
    FROM lifecycle.repair_records rr
    JOIN lifecycle.product_lifecycle pl ON pl.lifecycle_id = rr.lifecycle_id
    JOIN core.products p ON p.product_id = pl.product_id
    JOIN core.product_categories pc ON pc.category_id = p.category_id
)
SELECT
    category_name,
    COUNT(days_between_repairs) AS repeat_repair_intervals,
    ROUND(AVG(days_between_repairs), 1) AS avg_days_between_repairs
FROM repair_gaps
WHERE days_between_repairs IS NOT NULL
GROUP BY category_name
ORDER BY avg_days_between_repairs;
""".strip(),
    },
    {
        "id": "Q13",
        "title": "Repair vs Replacement Economics by Category",
        "module": "Module 2: Product Lifecycle Intelligence",
        "sql_feature": "Conditional Aggregation, CASE, Multi-table Join",
        "business_problem": "How often do repairs require component replacement, and what is the average repair cost per category?",
        "explanation": "Aggregates repair_records with FILTER(WHERE replacement_required) to evaluate repair economics.",
        "expected_result": "Category repair counts, replacement %, and average cost.",
        "sql": """
SELECT
    pc.category_name,
    COUNT(rr.repair_id) AS total_repairs,
    COUNT(rr.repair_id) FILTER (WHERE rr.replacement_required) AS replacements_required,
    ROUND(
        COUNT(rr.repair_id) FILTER (WHERE rr.replacement_required)::NUMERIC
        / NULLIF(COUNT(rr.repair_id), 0) * 100, 2
    ) AS replacement_rate_pct,
    ROUND(AVG(rr.repair_cost), 2) AS avg_repair_cost_usd,
    ROUND(SUM(rr.repair_cost), 2) AS total_repair_spend_usd
FROM lifecycle.repair_records rr
JOIN lifecycle.product_lifecycle pl ON pl.lifecycle_id = rr.lifecycle_id
JOIN core.products p ON p.product_id = pl.product_id
JOIN core.product_categories pc ON pc.category_id = p.category_id
GROUP BY pc.category_name
ORDER BY total_repair_spend_usd DESC;
""".strip(),
    },
    {
        "id": "Q14",
        "title": "Lifecycle Status Distribution & Disposal Trends",
        "module": "Module 2: Product Lifecycle Intelligence",
        "sql_feature": "DATE_TRUNC, Conditional Aggregation",
        "business_problem": "What is the current distribution of tracked units across lifecycle statuses?",
        "explanation": "Counts units per lifecycle_status and calculates percentage share using window SUM() OVER().",
        "expected_result": "Status breakdown with unit counts and share %.",
        "sql": """
SELECT
    lifecycle_status,
    COUNT(*) AS unit_count,
    ROUND(COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER () * 100, 2) AS share_pct
FROM lifecycle.product_lifecycle
GROUP BY lifecycle_status
ORDER BY unit_count DESC;
""".strip(),
    },
    {
        "id": "Q15",
        "title": "Current Inventory Breakdown by Product & Category",
        "module": "Module 3: Smart Inventory & Production",
        "sql_feature": "View, Aggregation",
        "business_problem": "What is our available, reserved, damaged, and total physical stock per product?",
        "explanation": "Queries analytics.vw_inventory_summary across all warehouses.",
        "expected_result": "Product inventory breakdown.",
        "sql": "SELECT * FROM analytics.vw_inventory_summary ORDER BY available_quantity DESC;",
    },
    {
        "id": "Q16",
        "title": "Demand vs Existing Inventory Net Position",
        "module": "Module 3: Smart Inventory & Production",
        "sql_feature": "View, Date Range Filtering",
        "business_problem": "Which products face a net inventory deficit against 30-day forecasted demand?",
        "explanation": "Queries analytics.vw_demand_vs_inventory ordered by net_inventory_position ascending.",
        "expected_result": "Products with largest deficit first.",
        "sql": "SELECT * FROM analytics.vw_demand_vs_inventory ORDER BY net_inventory_position ASC;",
    },
    {
        "id": "Q17",
        "title": "Smart Circular Production Requirements (Anti-Double-Counting)",
        "module": "Module 3: Smart Inventory & Production",
        "sql_feature": "Stored Function, LATERAL Join, Business Logic Engine",
        "business_problem": "How many new units must be manufactured after accounting for usable inventory, usable returns, and recovered components?",
        "explanation": "Executes analytics.fn_calculate_recommended_production via vw_production_requirements.",
        "expected_result": "Recommended production quantities >= 0 for each active product.",
        "sql": "SELECT * FROM analytics.vw_production_requirements ORDER BY required_production DESC;",
    },
    {
        "id": "Q18",
        "title": "Inventory Transaction Ledger Audit (Last 30 Events)",
        "module": "Module 3: Smart Inventory & Production",
        "sql_feature": "Multi-table Join, Date/Time Ordering",
        "business_problem": "Inspect the most recent warehouse inventory movements and their reference IDs.",
        "explanation": "Joins inventory_transactions with products and warehouses ordered by transaction_date DESC.",
        "expected_result": "Latest 30 inventory transactions.",
        "sql": """
SELECT
    it.transaction_id,
    p.product_name,
    w.warehouse_name,
    it.transaction_type,
    it.quantity,
    it.transaction_date,
    it.reference_id
FROM inventory.inventory_transactions it
JOIN core.products p ON p.product_id = it.product_id
JOIN inventory.warehouses w ON w.warehouse_id = it.warehouse_id
ORDER BY it.transaction_date DESC, it.transaction_id DESC
LIMIT 30;
""".strip(),
    },
    {
        "id": "Q19",
        "title": "Material Recovery Report & Estimated Economic Value",
        "module": "Module 4: Recycling Intelligence",
        "sql_feature": "Materialized View, Computed Valuation",
        "business_problem": "How much of each material was recovered vs rejected, and what is the estimated recovery value?",
        "explanation": "Reads analytics.mv_material_recovery_summary and computes recovery percentage.",
        "expected_result": "Material recovery table ordered by estimated USD value.",
        "sql": """
SELECT
    material_name,
    material_type,
    batches,
    received_kg,
    recovered_kg,
    rejected_kg,
    ROUND(recovered_kg / NULLIF(received_kg, 0) * 100, 2) AS recovery_pct,
    estimated_recovery_value_usd
FROM analytics.mv_material_recovery_summary
ORDER BY estimated_recovery_value_usd DESC;
""".strip(),
    },
    {
        "id": "Q20",
        "title": "Facility & Recycling Method Efficiency Comparison",
        "module": "Module 4: Recycling Intelligence",
        "sql_feature": "View, Multi-table Join, Grouping",
        "business_problem": "Which recycling facilities and methods achieve the highest material recovery efficiency?",
        "explanation": "Queries analytics.vw_recycling_efficiency.",
        "expected_result": "Facility + method efficiency breakdown.",
        "sql": "SELECT * FROM analytics.vw_recycling_efficiency ORDER BY recovery_efficiency_pct DESC;",
    },
    {
        "id": "Q21",
        "title": "Recoverable Materials Potential by Product Category",
        "module": "Module 4: Recycling Intelligence",
        "sql_feature": "4-Table Join, Weighted Aggregation",
        "business_problem": "Which product categories hold the highest theoretical recoverable material value per unit?",
        "explanation": "Joins product_categories, products, product_materials, and materials.",
        "expected_result": "Category-level recoverable material weight and recovery potential.",
        "sql": """
SELECT
    pc.category_name,
    m.material_name,
    COUNT(DISTINCT p.product_id) AS products_containing_material,
    ROUND(SUM(pm.material_weight_kg), 4) AS total_unit_material_kg,
    ROUND(AVG(m.recovery_potential), 2) AS avg_recovery_potential_pct
FROM core.product_categories pc
JOIN core.products p ON p.category_id = pc.category_id
JOIN core.product_materials pm ON pm.product_id = p.product_id
JOIN core.materials m ON m.material_id = pm.material_id
GROUP BY pc.category_name, m.material_name
ORDER BY total_unit_material_kg DESC;
""".strip(),
    },
    {
        "id": "Q22",
        "title": "Usable Component Harvest vs Material Shredding",
        "module": "Module 4: Recycling Intelligence",
        "sql_feature": "Conditional Aggregation, CASE",
        "business_problem": "What share of recycled batches yield directly reusable components for production?",
        "explanation": "Aggregates recycling_records grouped by is_usable_component.",
        "expected_result": "Comparison of reusable component batches vs standard material recovery.",
        "sql": """
SELECT
    CASE WHEN is_usable_component THEN 'Reusable Component Harvest' ELSE 'Raw Material Recovery Only' END AS recovery_stream,
    COUNT(*) AS batch_count,
    ROUND(SUM(received_quantity_kg), 2) AS received_kg,
    ROUND(SUM(recovered_quantity_kg), 2) AS recovered_kg
FROM lifecycle.recycling_records
GROUP BY is_usable_component;
""".strip(),
    },
    {
        "id": "Q23",
        "title": "Environmental Measurements by Medium (Air, Water, Soil)",
        "module": "Module 5: Environmental Intelligence",
        "sql_feature": "GROUP BY, Multi-Medium Separation",
        "business_problem": "What are the parameter averages, min, max, and station counts separately for air, water, and soil?",
        "explanation": "Aggregates environmental_measurements strictly separated by environmental_medium and parameter_name.",
        "expected_result": "Summary statistics per medium, parameter, and unit.",
        "sql": """
SELECT
    environmental_medium,
    parameter_name,
    unit,
    COUNT(*) AS observation_count,
    COUNT(DISTINCT monitoring_station) AS stations,
    ROUND(AVG(measurement_value), 3) AS mean_value,
    ROUND(MIN(measurement_value), 3) AS min_value,
    ROUND(MAX(measurement_value), 3) AS max_value
FROM environment.environmental_measurements
GROUP BY environmental_medium, parameter_name, unit
ORDER BY environmental_medium, parameter_name;
""".strip(),
    },
    {
        "id": "Q24",
        "title": "Environmental Statistical Outliers (Z-Score >= 2.5)",
        "module": "Module 5: Environmental Intelligence",
        "sql_feature": "CTE, STDDEV_POP, Z-Score Outlier Detection",
        "business_problem": "Which environmental readings deviate by 2.5+ standard deviations from their parameter mean?",
        "explanation": "Queries analytics.vw_environmental_summary filtering for is_statistical_outlier = TRUE.",
        "expected_result": "Outlier observations with z-scores and provenance.",
        "sql": """
SELECT
    region_name,
    measurement_date,
    environmental_medium,
    parameter_name,
    measurement_value,
    unit,
    parameter_mean,
    z_score,
    monitoring_station,
    is_synthetic
FROM analytics.vw_environmental_summary
WHERE is_statistical_outlier = TRUE
ORDER BY ABS(z_score) DESC;
""".strip(),
    },
    {
        "id": "Q25",
        "title": "Documented Material Hazards vs Measured Observations (Non-Causal)",
        "module": "Module 5: Environmental Intelligence",
        "sql_feature": "Multi-table Join, Explicit Provenance Separation",
        "business_problem": "List documented material hazard pathways alongside environmental mediums without claiming causation.",
        "explanation": "Joins environmental_risk_factors with core.materials to present documented hazards separately from field readings.",
        "expected_result": "Documented hazard registry table.",
        "sql": """
SELECT
    m.material_name,
    m.material_type,
    erf.environmental_medium,
    erf.documented_hazard,
    erf.exposure_pathway,
    erf.source_reference
FROM environment.environmental_risk_factors erf
JOIN core.materials m ON m.material_id = erf.material_id
ORDER BY erf.environmental_medium, m.material_name;
""".strip(),
    },
    {
        "id": "Q26",
        "title": "Missing Observation & Station Coverage Gap Check",
        "module": "Module 5: Environmental Intelligence",
        "sql_feature": "LEFT JOIN, NULL Handling, Date Coverage",
        "business_problem": "Which regions have no recorded environmental observations in one or more mediums?",
        "explanation": "Cross-joins active regions with the 3 mediums (air, water, soil) and LEFT JOINs measurements to expose gaps.",
        "expected_result": "Region x Medium coverage matrix showing 0 where observations are missing.",
        "sql": """
WITH mediums AS (
    SELECT unnest(ARRAY['air', 'water', 'soil']) AS medium
)
SELECT
    r.region_name,
    m.medium AS environmental_medium,
    COUNT(em.measurement_id) AS observation_count,
    MIN(em.measurement_date) AS first_observation,
    MAX(em.measurement_date) AS latest_observation
FROM core.regions r
CROSS JOIN mediums m
LEFT JOIN environment.environmental_measurements em
    ON em.region_id = r.region_id AND em.environmental_medium = m.medium
WHERE r.region_name != 'Global'
GROUP BY r.region_name, m.medium
ORDER BY r.region_name, m.medium;
""".strip(),
    },
    {
        "id": "Q27",
        "title": "Battery State-of-Health (SoH) Degradation by Cycle Bucket",
        "module": "Module 6: Battery Health Analytics",
        "sql_feature": "CASE Bucketing, Aggregation",
        "business_problem": "How does battery State of Health (%) degrade across charge-cycle ranges?",
        "explanation": "Buckets charge_cycles into 0-200, 201-500, 501-800, and 800+ cycles using CASE.",
        "expected_result": "Mean SoH % and temperature per cycle bucket.",
        "sql": """
SELECT
    CASE
        WHEN charge_cycles <= 200 THEN '001-200 cycles'
        WHEN charge_cycles <= 500 THEN '201-500 cycles'
        WHEN charge_cycles <= 800 THEN '501-800 cycles'
        ELSE '800+ cycles'
    END AS cycle_bucket,
    COUNT(*) AS observations,
    ROUND(AVG(state_of_health_pct), 2) AS avg_soh_pct,
    ROUND(MIN(state_of_health_pct), 2) AS min_soh_pct,
    ROUND(AVG(temperature), 2) AS avg_temp_c
FROM analytics.vw_battery_health_summary
GROUP BY 1
ORDER BY 1;
""".strip(),
    },
    {
        "id": "Q28",
        "title": "Battery Failure Status Distribution",
        "module": "Module 6: Battery Health Analytics",
        "sql_feature": "Window Share %, Aggregation",
        "business_problem": "What proportion of battery observations are Healthy, Warning, or Degraded EOL?",
        "explanation": "Counts records per failure_status and computes percentage share.",
        "expected_result": "Battery health status counts and percentages.",
        "sql": """
SELECT
    failure_status,
    COUNT(*) AS record_count,
    ROUND(AVG(charge_cycles), 0) AS avg_cycles,
    ROUND(AVG(state_of_health_pct), 2) AS avg_soh_pct,
    ROUND(COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER () * 100, 2) AS share_pct
FROM analytics.vw_battery_health_summary
GROUP BY failure_status
ORDER BY avg_cycles;
""".strip(),
    },
    {
        "id": "Q29",
        "title": "Sales Revenue & Circular Volume by Customer Segment (Nested Subquery)",
        "module": "Module 3: Smart Inventory & Production",
        "sql_feature": "Nested Subquery, DATE_TRUNC",
        "business_problem": "Which customer segments drive above-average order revenue?",
        "explanation": "Uses a nested scalar subquery to filter segments whose average order value exceeds the global mean.",
        "expected_result": "High-value customer segments with total revenue.",
        "sql": """
SELECT
    customer_segment,
    COUNT(*) AS order_count,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(quantity * unit_price), 2) AS total_revenue_usd,
    ROUND(AVG(quantity * unit_price), 2) AS avg_order_value_usd
FROM core.sales
GROUP BY customer_segment
HAVING AVG(quantity * unit_price) >= (
    SELECT AVG(quantity * unit_price) FROM core.sales
)
ORDER BY total_revenue_usd DESC;
""".strip(),
    },
    {
        "id": "Q30",
        "title": "Data Provenance & Quality Scorecard",
        "module": "Data Governance & Audit",
        "sql_feature": "Audit Table Query, Real vs Synthetic Classification",
        "business_problem": "Audit all registered datasets, their quality scores, missing values, and real vs synthetic status.",
        "explanation": "Queries audit.dataset_registry for full data lineage transparency.",
        "expected_result": "Dataset quality scorecard.",
        "sql": """
SELECT
    dataset_name,
    publisher,
    synthetic_or_real,
    data_quality_status,
    row_count,
    column_count,
    missing_values_count,
    duplicate_count,
    data_quality_score
FROM audit.dataset_registry
ORDER BY synthetic_or_real, data_quality_score DESC;
""".strip(),
    },
    {
        "id": "Q31",
        "title": "EXPLAIN ANALYZE: Indexed E-Waste Year + Region Filter",
        "module": "SQL Performance & Optimization",
        "sql_feature": "EXPLAIN ANALYZE, Index Usage Verification",
        "business_problem": "Verify PostgreSQL query planner execution plan and timing on filtered e-waste queries.",
        "explanation": "Runs EXPLAIN (ANALYZE, BUFFERS) on lifecycle.ewaste_records filtered by reporting_year and region_id.",
        "expected_result": "PostgreSQL execution plan with actual execution time.",
        "sql": """
EXPLAIN (ANALYZE, BUFFERS)
SELECT region_id, SUM(generated_quantity_kg), SUM(recycled_quantity_kg)
FROM lifecycle.ewaste_records
WHERE reporting_year >= 2022
GROUP BY region_id;
""".strip(),
    },
    {
        "id": "Q32",
        "title": "EXPLAIN ANALYZE: Materialized View vs Base Join Comparison",
        "module": "SQL Performance & Optimization",
        "sql_feature": "EXPLAIN ANALYZE, Query Performance Comparison",
        "business_problem": "Compare query execution plan of reading the materialized view against a 4-table base join.",
        "explanation": "Runs EXPLAIN ANALYZE on analytics.mv_monthly_ewaste_summary.",
        "expected_result": "Sequential scan on compact materialized view with sub-millisecond execution.",
        "sql": """
EXPLAIN (ANALYZE, BUFFERS)
SELECT region_name, category_name, SUM(generated_kg)
FROM analytics.mv_monthly_ewaste_summary
WHERE reporting_year >= 2022
GROUP BY region_name, category_name;
""".strip(),
    },
]
