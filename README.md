# EcoCircuit AI — Advanced SQL-First E-Waste Analytics & Intelligence Platform

**Tagline:** *Predict Pollution. Optimize Production. Eliminate Avoidable E-Waste.*

## 1. Project Overview
EcoCircuit AI is a full-stack, PostgreSQL-first analytics, business intelligence, and circular-economy optimization platform. It models the complete electronics lifecycle—from product bill-of-materials and regional sales to warehouse inventory, repairs, e-waste generation, material recovery, battery health, and environmental monitoring.

## 2. Problem Statement
Global electronic waste is growing faster than formal recycling capacity, while manufacturing continues to consume virgin critical minerals without systematically offsetting demand using usable returns and recovered components. Organizations lack unified, auditable SQL pipelines that connect inventory, lifecycle repairs, recycling recovery, and environmental intelligence without double-counting or conflating hazardous materials with causal pollution claims.

## 3. Project Objectives
- Establish **PostgreSQL 16+** as the single analytical source of truth with 8 normalized schemas.
- Implement **32 curated, production-tested analytical SQL queries** across 22 advanced SQL features.
- Automate an **Extract → Validate → Transform → Load → Audit** pipeline with staging tables and strict real vs. synthetic provenance tracking.
- Enforce **anti-double-counting** in Smart Production Optimization (`MAX(0, Demand + Safety Stock - Usable Inventory - Usable Returns - Recovered Components)`).
- Deliver a **13-page Streamlit + Plotly** sustainability-tech dashboard with a role-restricted Read-Only **SQL Query Explorer**.

## 4. Technology Stack
- **Database:** PostgreSQL 16+ (Docker Compose), `psql`, RBAC (`ecocircuit_readonly`, `ecocircuit_app`), Triggers, Views, Materialized Views, Stored Functions & Procedures, `EXPLAIN ANALYZE`.
- **Backend & ML:** Python 3.11+, `psycopg[binary]`, SQLAlchemy, Pydantic, Pandas, NumPy, Scikit-learn, Statsmodels, Joblib.
- **Frontend:** Streamlit, Plotly, Custom CSS (Forest & Sage Green theme).
- **Testing:** Pytest (`tests/`).

## 5. System Architecture
```
External APIs (World Bank, Open-Meteo, USGS) + Synthetic Demo CSVs
        │
        ▼
[ETL Pipeline: src/etl/etl_pipeline.py]
  Extract -> Validate -> staging.* -> Transform -> Load -> audit.etl_runs & audit.dataset_registry
        │
        ▼
[PostgreSQL 16+: 8 Normalized Schemas]
  core | inventory | lifecycle | environment | analytics | forecasting | audit | staging
        │
        ├──▶ [Python ML: src/forecasting/train_models.py] -> forecasting.model_registry
        └──▶ [Streamlit 13-Page Dashboard: app.py + pages/*.py] (Read-Only Role for BI & SQL Explorer)
```

## 6. Database ER Diagram & Schema Explanation
See [docs/er_diagram.md](docs/er_diagram.md), [docs/database_design.md](docs/database_design.md), and [docs/data_dictionary.md](docs/data_dictionary.md).

## 7. SQL Features Demonstrated
All 22 advanced SQL features (CTEs, Recursive CTEs, Window Functions, `RANK`/`DENSE_RANK`, `LAG`/`LEAD`, Running Totals, Rolling Averages, Correlated Subqueries, `FULL OUTER JOIN`, `FILTER`, `CASE`, `COALESCE`/`NULLIF`, Views, Materialized Views, Stored Functions, Procedures, Triggers, Transactions, Indexing, `EXPLAIN ANALYZE`) are documented in [docs/sql_documentation.md](docs/sql_documentation.md) and executable in `database/queries/query_catalog.py`.

## 8. Dataset Sources & ETL Pipeline
- **Real Open APIs:** World Bank Regional Context (`SP.URB.TOTL.IN.ZS`), Open-Meteo Copernicus CAMS Air Quality (`PM2.5`, `PM10`, `NO2`, `SO2`).
- **Synthetic Demonstration Datasets:** Clearly labeled `is_synthetic = TRUE` in PostgreSQL and `synthetic_or_real = 'synthetic'` in `audit.dataset_registry`.
- See [docs/limitations.md](docs/limitations.md) for full provenance and non-causal environmental reporting rules.

## 9. Installation, Setup & Execution
```bash
# 1. Configure environment
cp .env.example .env

# 2. Start PostgreSQL 16 via Docker Compose
docker compose up -d

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Initialize schemas, constraints, indexes, roles, functions, triggers, views, and master seeds
python -m src.database.init_db

# 5. Acquire datasets & run ETL pipeline
python -m src.etl.acquire_datasets
python -m src.etl.etl_pipeline

# 6. Train and evaluate predictive models
python -m src.forecasting.train_models

# 7. Run automated test suite
pytest -v

# 8. Launch Streamlit dashboard
streamlit run app.py
```

## 10. CV-Ready Project Description
> **EcoCircuit AI — SQL-First Circular Electronics & E-Waste Intelligence Platform**  
> Architected an 8-schema PostgreSQL 16+ analytics warehouse and 13-page Streamlit BI platform tracking electronics lifecycles, e-waste recovery, battery degradation, and circular production optimization. Engineered 32+ production SQL queries (Recursive CTEs, Window Functions, Materialized Views, Stored Functions, Triggers, `EXPLAIN ANALYZE`), an idempotent staging-table ETL pipeline with data-quality scoring, role-based SQL Explorer security, Scikit-learn forecasting models persisted to PostgreSQL, and a full `pytest` verification suite.
