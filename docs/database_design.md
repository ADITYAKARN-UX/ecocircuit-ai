# EcoCircuit AI — Database Design & Security Architecture

## Schema Separation
- `core`: Master reference entities (`product_categories`, `products`, `materials`, `product_materials`, `regions`, `sales`).
- `inventory`: Warehouse stock (`warehouses`, `inventory`, `inventory_transactions`, `production_policies`).
- `lifecycle`: Circular lifecycle (`product_lifecycle`, `repair_records`, `ewaste_records`, `recycling_facilities`, `recycling_records`, `battery_health`).
- `environment`: Medium-separated observations (`environmental_measurements`) and literature hazards (`environmental_risk_factors`).
- `analytics`: Analytical views, materialized views, and production optimization functions.
- `forecasting`: `model_registry`, `demand_forecasts`, `ewaste_forecasts`, `battery_degradation_predictions`.
- `audit`: `dataset_registry`, `etl_runs`, `audit_log`.
- `staging`: ETL landing tables (`raw_ewaste_import`, `raw_battery_import`, `raw_environment_import`).

## Precision & Timezone Standards
- All financial, weight, capacity, and concentration columns use `NUMERIC` to prevent floating-point rounding drift.
- All timestamped events use `TIMESTAMPTZ` assuming UTC storage.

## Role-Based Security
- `ecocircuit_readonly`: `SELECT`-only access on analytical and domain schemas; denied access to `staging`; enforced `statement_timeout = 5000ms`.
- `ecocircuit_app`: Read-write access on operational schemas; no superuser privileges.
