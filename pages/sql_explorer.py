import streamlit as st
from database.queries.query_catalog import CURATED_QUERIES
from src.database.config import get_settings
from src.database.connection import run_query_df
from src.utilities.ui_theme import render_csv_download
from src.validation.sql_safety import validate_readonly_sql

st.title("SQL Query Explorer")
st.caption("Interactive 32-query SQL Portfolio & Secure Read-Only Sandbox (enforced by ecocircuit_readonly role, statement_timeout, and row limits).")

tab_curated, tab_sandbox = st.tabs(["Curated 32-Query Portfolio", "Read-Only SQL Sandbox"])

with tab_curated:
    modules = ["All Modules"] + sorted({q["module"] for q in CURATED_QUERIES})
    sel_mod = st.selectbox("Filter by Module", modules)
    filtered = [q for q in CURATED_QUERIES if sel_mod == "All Modules" or q["module"] == sel_mod]

    q_labels = [f"{q['id']}: {q['title']}" for q in filtered]
    sel_label = st.selectbox("Select Analytical Query", q_labels)
    q_obj = next(q for q in filtered if f"{q['id']}: {q['title']}" == sel_label)

    c1, c2 = st.columns(2)
    c1.markdown(f"**Module:** {q_obj['module']}")
    c2.markdown(f"**SQL Feature:** `{q_obj['sql_feature']}`")
    st.markdown(f"**Business Problem:** {q_obj['business_problem']}")
    st.markdown(f"**Explanation:** {q_obj['explanation']}")
    st.markdown(f"**Expected Result:** {q_obj['expected_result']}")
    st.code(q_obj["sql"], language="sql")

    if st.button("Execute Curated Query", type="primary"):
        try:
            df, elapsed_ms = run_query_df(q_obj["sql"], role="readonly", enforce_timeout=True)
            st.success(f"Executed in {elapsed_ms} ms | Rows returned: {len(df)}")
            st.dataframe(df, use_container_width=True, hide_index=True)
            render_csv_download(df, f"{q_obj['id']}_result.csv")
        except Exception as exc:
            st.error(f"Query Execution Error: {exc}")

with tab_sandbox:
    settings = get_settings()
    st.info(
        f"Security Controls Active: Read-Only PostgreSQL Role (`ecocircuit_readonly`), "
        f"Statement Timeout = {settings.sql_explorer_timeout_ms} ms, "
        f"Max Rows = {settings.sql_explorer_max_rows}. DDL/DML statements are blocked."
    )
    user_sql = st.text_area(
        "Enter Read-Only SQL (SELECT / WITH / EXPLAIN)",
        value="SELECT category_name, generated_kg, recycling_pct, ewaste_rank\nFROM analytics.vw_category_ewaste\nORDER BY ewaste_rank;",
        height=160,
    )
    if st.button("Run Read-Only Query"):
        ok, sanitized_sql, err = validate_readonly_sql(user_sql, max_rows=settings.sql_explorer_max_rows)
        if not ok:
            st.error(f"Security Validation Blocked Query: {err}")
        else:
            try:
                df, elapsed_ms = run_query_df(sanitized_sql, role="readonly", enforce_timeout=True)
                st.success(f"Executed in {elapsed_ms} ms | Rows returned: {len(df)}")
                st.dataframe(df, use_container_width=True, hide_index=True)
                render_csv_download(df, "sandbox_query_result.csv")
            except Exception as exc:
                st.error(f"PostgreSQL Error: {exc}")
