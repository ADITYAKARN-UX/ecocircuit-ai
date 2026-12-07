# EcoCircuit AI — SQL Query Portfolio & Feature Matrix

EcoCircuit AI implements **32 curated, tested analytical queries** (`database/queries/query_catalog.py`) plus views, materialized views, stored functions, stored procedures, and triggers.

## Advanced SQL Features Demonstrated

| # | SQL Feature | Where Demonstrated |
|---|---|---|
| 1 | Complex multi-table joins | `Q11`, `Q18`, `Q21` (4-table product-category-material join) |
| 2 | Nested queries | `Q29` (scalar subquery comparing segment average to global mean) |
| 3 | Correlated subqueries | `Q11` (per-unit repair counts & costs) |
| 4 | CTEs (`WITH`) | `Q02`, `Q06`, `Q08`, `Q12`, `Q24`, `Q26` |
| 5 | Recursive CTEs (`WITH RECURSIVE`) | `Q07` (arbitrary-depth product category hierarchy traversal) |
| 6 | Window functions | `Q02`, `Q03`, `Q04`, `Q06`, `Q12`, `Q14`, `Q28` |
| 7 | Ranking (`RANK`, `DENSE_RANK`) | `Q03`, `Q04` |
| 8 | Running totals (`SUM OVER`) | `Q02` (`vw_annual_ewaste_growth`) |
| 9 | Moving averages (`ROWS BETWEEN 2 PRECEDING`) | `Q02` (3-year rolling average) |
| 10 | Date and time functions | `Q10`, `Q12`, `Q14`, `Q18`, `Q29` (`DATE_TRUNC`, date subtraction) |
| 11 | Conditional aggregation (`FILTER`) | `Q10`, `Q13` |
| 12 | `CASE` expressions | `Q04`, `Q22`, `Q27` |
| 13 | `NULL` handling (`COALESCE`, `NULLIF`) | `Q01`, `Q05`, `Q08`, `Q19`, `Q26` |
| 14 | Views | `vw_total_ewaste`, `vw_category_ewaste`, `vw_regional_ewaste`, `vw_recycling_efficiency`, `vw_annual_ewaste_growth`, `vw_inventory_summary`, `vw_demand_vs_inventory`, `vw_production_requirements` |
| 15 | Materialized views | `analytics.mv_monthly_ewaste_summary`, `analytics.mv_material_recovery_summary` |
| 16 | Stored functions | `lifecycle.fn_calculate_product_age_months`, `analytics.fn_calculate_recommended_production` |
| 17 | Stored procedures | `inventory.sp_record_production_batch`, `analytics.sp_refresh_materialized_views` |
| 18 | Triggers | `trg_products_updated_at`, `trg_audit_production_policies`, `trg_sync_inventory_on_tx` |
| 19 | Transactions & rollback | `src/database/connection.py` (`get_transaction`), `tests/test_database.py` |
| 20 | Indexing | `database/schema/04_indexes.sql` (composite & partial indexes) |
| 21 | `EXPLAIN ANALYZE` | `Q31`, `Q32` |
| 22 | Query performance comparison | `Q31` (base table scan/index) vs `Q32` (pre-aggregated materialized view) |
