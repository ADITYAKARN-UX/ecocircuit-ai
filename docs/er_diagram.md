# EcoCircuit AI — Entity-Relationship Diagram

```mermaid
erDiagram
    core_product_categories ||--o{ core_product_categories : "parent_category_id"
    core_product_categories ||--o{ core_products : "categorizes"
    core_products ||--o{ core_product_materials : "contains"
    core_materials ||--o{ core_product_materials : "used_in"
    core_regions ||--o{ core_sales : "sold_in"
    core_products ||--o{ core_sales : "sold_as"

    core_regions ||--o{ inventory_warehouses : "hosts"
    core_products ||--o{ inventory_inventory : "stocked_in"
    inventory_warehouses ||--o{ inventory_inventory : "stores"
    core_products ||--o{ inventory_inventory_transactions : "moves"
    inventory_warehouses ||--o{ inventory_inventory_transactions : "records"

    core_products ||--o{ lifecycle_product_lifecycle : "tracked_as"
    core_regions ||--o{ lifecycle_product_lifecycle : "used_in"
    lifecycle_product_lifecycle ||--o{ lifecycle_repair_records : "undergoes"

    core_products ||--o{ lifecycle_ewaste_records : "generates"
    core_regions ||--o{ lifecycle_ewaste_records : "reported_in"

    core_regions ||--o{ lifecycle_recycling_facilities : "locates"
    core_products ||--o{ lifecycle_recycling_records : "processed_from"
    core_materials ||--o{ lifecycle_recycling_records : "recovers"
    lifecycle_recycling_facilities ||--o{ lifecycle_recycling_records : "operates"

    core_products ||--o{ lifecycle_battery_health : "monitored_by"

    core_regions ||--o{ environment_environmental_measurements : "measured_in"
    core_materials ||--o{ environment_environmental_risk_factors : "has_hazard"

    audit_dataset_registry ||--o{ audit_etl_runs : "tracks"
    audit_dataset_registry ||--o{ forecasting_model_registry : "trains"
    core_products ||--o{ forecasting_demand_forecasts : "forecasted_for"
    core_regions ||--o{ forecasting_ewaste_forecasts : "forecasted_for"
    forecasting_model_registry ||--o{ forecasting_ewaste_forecasts : "produces"
    lifecycle_battery_health ||--o{ forecasting_battery_degradation_predictions : "evaluated_by"
```
