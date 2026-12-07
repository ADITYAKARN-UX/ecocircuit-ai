import streamlit as st
from src.database.config import get_settings
from src.database.connection import test_connection

st.title("System Settings & Security Posture")
st.caption("Environment configuration, database role separation, and query safety limits (credentials are never displayed).")

settings = get_settings()

c1, c2 = st.columns(2)
with c1:
    st.subheader("Database Connection")
    st.text_input("PostgreSQL Host", value=settings.pg_host, disabled=True)
    st.text_input("PostgreSQL Port", value=str(settings.pg_port), disabled=True)
    st.text_input("Database Name", value=settings.pg_database, disabled=True)

with c2:
    st.subheader("Security & Governance")
    st.text_input("Read-Only Role", value=settings.pg_readonly_user, disabled=True)
    st.text_input("App Read-Write Role", value=settings.pg_app_user, disabled=True)
    st.text_input("SQL Explorer Timeout (ms)", value=str(settings.sql_explorer_timeout_ms), disabled=True)
    st.text_input("SQL Explorer Row Limit", value=str(settings.sql_explorer_max_rows), disabled=True)

st.divider()
if st.button("Verify Role Connectivity"):
    for role in ["readonly", "app"]:
        ok, info = test_connection(role=role)
        if ok:
            st.success(f"Role `{role}` connected: {info[:80]}")
        else:
            st.error(f"Role `{role}` failed: {info}")
