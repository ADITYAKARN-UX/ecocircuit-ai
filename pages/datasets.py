import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import render_csv_download, render_empty_state

st.title("Dataset Explorer & Data Provenance")
st.caption("Full lineage, licensing, quality scores, and clear separation of Real APIs vs Synthetic Demo datasets.")

df, _ = run_query_df(
    """
    SELECT
        dataset_name, publisher, source_url, download_date, license_information,
        data_period, geographic_coverage, data_quality_status, synthetic_or_real,
        row_count, column_count, missing_values_count, duplicate_count, data_quality_score, notes
    FROM audit.dataset_registry
    ORDER BY synthetic_or_real, data_quality_score DESC;
    """
)

if df.empty:
    render_empty_state("No datasets registered yet.")
else:
    st.markdown(
        "**Data Quality Score Formula:** `0.65 * (1 - missing_cells / total_cells) + 0.35 * (1 - duplicate_rows / total_rows) * 100`"
    )
    st.dataframe(df, use_container_width=True, hide_index=True)
    render_csv_download(df, "dataset_provenance_registry.csv")
