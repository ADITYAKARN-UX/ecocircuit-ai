import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import render_csv_download, render_empty_state

st.title("Data Quality & ETL Pipeline Audit")
st.caption("Tracks Extract -> Validate -> Transform -> Load -> Audit executions and staging validation status.")

runs_df, _ = run_query_df(
    """
    SELECT etl_run_id, pipeline_name, started_at, completed_at, status,
           rows_extracted, rows_validated, rows_loaded, rows_rejected, error_message
    FROM audit.etl_runs
    ORDER BY etl_run_id DESC;
    """
)
if runs_df.empty:
    render_empty_state("No ETL runs recorded yet.")
else:
    st.subheader("ETL Execution History")
    st.dataframe(runs_df, use_container_width=True, hide_index=True)
    render_csv_download(runs_df, "etl_execution_history.csv")

st.subheader("Database Audit Trail (Trigger-Captured Changes)")
audit_df, _ = run_query_df(
    """
    SELECT audit_id, schema_name, table_name, operation, record_pk, changed_by, changed_at
    FROM audit.audit_log
    ORDER BY audit_id DESC
    LIMIT 50;
    """
)
if audit_df.empty:
    st.info("No policy or master-table mutations logged yet.")
else:
    st.dataframe(audit_df, use_container_width=True, hide_index=True)
