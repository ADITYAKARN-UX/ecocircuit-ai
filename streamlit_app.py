"""
EcoCircuit AI — Advanced SQL-First E-Waste Analytics & Intelligence Platform.
Main Streamlit application entrypoint with 13-page multipage navigation.
"""
import streamlit as st
from src.utilities.ui_theme import inject_custom_css
from src.database.connection import test_connection

st.set_page_config(
    page_title="EcoCircuit AI | E-Waste & Circular Intelligence",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()

with st.sidebar:
    st.markdown("## 🌿 EcoCircuit AI")
    st.caption("Predict Pollution. Optimize Production. Eliminate Avoidable E-Waste.")
    ok, msg = test_connection(role="readonly")
    if ok:
        st.success("PostgreSQL Connected (Read-Only Role)")
    else:
        st.error(f"DB Connection Error: {msg}")
    st.divider()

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
