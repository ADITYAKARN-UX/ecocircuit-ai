"""
EcoCircuit AI — Advanced SQL-First E-Waste Analytics & Intelligence Platform.
Main Streamlit application entrypoint with 13-page multipage navigation.
"""
import sys
from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.utilities.ui_theme import inject_custom_css, render_page_header
from src.database.connection import run_scalar, test_connection


def _ensure_database_initialized() -> None:
    """Auto-initialize schemas, views, and ETL data on first cloud boot."""
    exists = run_scalar(
        """
        SELECT EXISTS (
            SELECT 1 FROM information_schema.views
            WHERE table_schema = 'analytics' AND table_name = 'vw_total_ewaste'
        );
        """,
        role="readonly",
    )
    if not exists:
        with st.spinner("First-time setup: creating PostgreSQL schemas, views, and loading EcoCircuit datasets..."):
            from src.database.init_db import initialize_database
            from src.etl.etl_pipeline import run_etl

            initialize_database()
            run_etl()
            st.success("Database initialized and populated successfully!")

st.set_page_config(
    page_title="EcoCircuit AI | E-Waste & Circular Intelligence",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()

ok, msg = test_connection(role="readonly")

with st.sidebar:
    st.markdown("## 🌿 EcoCircuit AI")
    st.caption("Predict Pollution. Optimize Production. Eliminate Avoidable E-Waste.")
    if ok:
        st.success("PostgreSQL Connected")
    else:
        st.error("PostgreSQL Not Connected")
    st.divider()

if not ok:
    render_page_header(
        "EcoCircuit AI — Database Setup Required",
        "The Streamlit app is running, but it cannot reach a PostgreSQL database yet.",
    )
    st.error(f"Connection details: {msg}")
    st.markdown(
        """
        ### How to Connect Your Cloud PostgreSQL Database (e.g., Neon)
        1. Create a free PostgreSQL database at [neon.tech](https://neon.tech) and copy its connection string.
        2. Initialize the schema, ETL data, and ML models from your terminal:
           ```bash
           export DATABASE_URL="postgresql://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require"
           python -m src.database.init_db
           python -m src.etl.etl_pipeline
           python -m src.forecasting.train_models
           ```
        3. In **Streamlit Community Cloud → Manage app → Settings → Secrets**, paste:
           ```toml
           DATABASE_URL = "postgresql://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require"
           SQL_EXPLORER_TIMEOUT_MS = "5000"
           SQL_EXPLORER_MAX_ROWS = "500"
           ```
        4. Reboot the app.
        """
    )
    st.stop()

_ensure_database_initialized()

pages = [
    st.Page("pages/overview.py", title="Executive Overview", icon="📊", default=True),
    st.Page("pages/ewaste.py", title="E-Waste Analytics", icon="♻️"),
    st.Page("pages/lifecycle.py", title="Product Lifecycle", icon="🔄"),
    st.Page("pages/environment.py", title="Environmental Intelligence", icon="🌍"),
    st.Page("pages/battery.py", title="Battery Health", icon="🔋"),
    st.Page("pages/inventory.py", title="Inventory Intelligence", icon="📦"),
    st.Page("pages/production.py", title="Smart Production", icon="🏭"),
    st.Page("pages/recycling.py", title="Recycling Analytics", icon="🧪"),
    st.Page("pages/sql_explorer.py", title="SQL Query Explorer", icon="💻"),
    st.Page("pages/datasets.py", title="Dataset Explorer", icon="🗂️"),
    st.Page("pages/models.py", title="Model Performance", icon="🤖"),
    st.Page("pages/data_quality.py", title="Data Quality & ETL", icon="🛡️"),
    st.Page("pages/settings.py", title="System Settings", icon="⚙️"),
]

nav = st.navigation(pages)
nav.run()
