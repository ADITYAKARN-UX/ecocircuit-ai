# EcoCircuit AI — Data Dictionary

Key tables across the 8 PostgreSQL schemas (`core`, `inventory`, `lifecycle`, `environment`, `analytics`, `forecasting`, `audit`, `staging`):

- **`core.product_categories`**: `category_id` (PK), `category_name` (UNIQUE), `parent_category_id` (self-FK), `description`.
- **`core.products`**: `product_id` (PK), `product_name`, `category_id` (FK), `brand`, `model_number`, `material_composition` (JSONB), `estimated_lifespan_months`, `product_weight_kg` (NUMERIC), `launch_date`, `active_status`.
- **`core.materials`**: `material_id` (PK), `material_name`, `material_type`, `recovery_potential` (NUMERIC 0–100), `documented_hazard_information`, `unit_recovery_value_usd` (NUMERIC).
- **`core.product_materials`**: `(product_id, material_id)` (PK), `material_weight_kg`, `percentage_composition`.
- **`core.sales`**: `sale_id` (PK), `product_id`, `sale_date`, `quantity`, `unit_price` (NUMERIC), `region_id`, `customer_segment`, `is_synthetic`.
- **`inventory.inventory`**: `inventory_id` (PK), `product_id`, `warehouse_id`, `available_quantity`, `reserved_quantity`, `damaged_quantity`, `last_updated` (TIMESTAMPTZ).
- **`inventory.inventory_transactions`**: `transaction_id` (PK), `product_id`, `warehouse_id`, `transaction_type`, `quantity`, `transaction_date` (TIMESTAMPTZ), `reference_id`.
- **`lifecycle.product_lifecycle`**: `lifecycle_id` (PK), `product_id`, `serial_reference` (UNIQUE), `purchase_date`, `installation_date`, `last_maintenance_date`, `disposal_date`, `lifecycle_status`, `region_id`, `is_usable_return`.
- **`lifecycle.repair_records`**: `repair_id` (PK), `lifecycle_id` (FK), `repair_date`, `component_name`, `repair_cost` (NUMERIC), `repair_status`, `replacement_required`.
- **`lifecycle.ewaste_records`**: `record_id` (PK), `product_id`, `reporting_year`, `region_id`, `generated_quantity_kg`, `collected_quantity_kg`, `recycled_quantity_kg`, `disposed_quantity_kg`, `source_reference`, `is_synthetic`.
- **`lifecycle.recycling_records`**: `recycling_id` (PK), `product_id`, `material_id`, `processing_date`, `received_quantity_kg`, `recovered_quantity_kg`, `rejected_quantity_kg`, `recycling_method`, `facility_id`, `is_usable_component`.
- **`lifecycle.battery_health`**: `battery_record_id` (PK), `product_id`, `battery_age_months`, `charge_cycles`, `initial_capacity`, `current_capacity`, `temperature`, `observation_date`, `failure_status`, `is_synthetic`.
- **`environment.environmental_measurements`**: `measurement_id` (PK), `region_id`, `measurement_date`, `environmental_medium` (`air`/`water`/`soil`), `parameter_name`, `measurement_value` (NUMERIC), `unit`, `monitoring_station`, `source_reference`, `is_synthetic`.
- **`audit.dataset_registry`**: Full provenance, URL, license, row/column counts, missing values, duplicates, `data_quality_score`, and `synthetic_or_real` classification.
