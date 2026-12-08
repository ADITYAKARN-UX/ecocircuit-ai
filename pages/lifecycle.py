import plotly.express as px
import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import FOREST_PALETTE, render_csv_download, render_empty_state, style_plotly

st.title("Product Lifecycle Intelligence")
st.caption("Module 2: Actual completed lifespan vs ongoing active age, repair frequency, and repair vs replacement economics.")

statuses_df, _ = run_query_df("SELECT DISTINCT lifecycle_status FROM lifecycle.product_lifecycle ORDER BY lifecycle_status;")
sel_status = st.multiselect("Lifecycle Status", statuses_df["lifecycle_status"].tolist(), default=statuses_df["lifecycle_status"].tolist())

if not sel_status:
    render_empty_state("Select at least one lifecycle status.")
    st.stop()

summary_df, _ = run_query_df("SELECT * FROM analytics.vw_product_lifecycle_summary ORDER BY total_units_tracked DESC;")
repairs_df, _ = run_query_df(
    """
    SELECT
        pc.category_name,
        COUNT(rr.repair_id) AS total_repairs,
        COUNT(rr.repair_id) FILTER (WHERE rr.replacement_required) AS replacements_required,
        ROUND(AVG(rr.repair_cost), 2) AS avg_repair_cost,
        ROUND(SUM(rr.repair_cost), 2) AS total_repair_cost
    FROM lifecycle.repair_records rr
    JOIN lifecycle.product_lifecycle pl ON pl.lifecycle_id = rr.lifecycle_id
    JOIN core.products p ON p.product_id = pl.product_id
    JOIN core.product_categories pc ON pc.category_id = p.category_id
    WHERE pl.lifecycle_status = ANY(:statuses)
    GROUP BY pc.category_name
    ORDER BY total_repair_cost DESC;
    """,
    {"statuses": sel_status},
)

c1, c2 = st.columns(2)
with c1:
    if not repairs_df.empty:
        fig = px.bar(repairs_df, x="category_name", y="total_repair_cost", color="avg_repair_cost", color_continuous_scale="Greens")
        st.plotly_chart(style_plotly(fig, "Repair Cost by Product Category (USD)"), width="stretch")
    else:
        render_empty_state("No repair records for selected status.")

with c2:
    if not summary_df.empty:
        lc_plot = summary_df.copy()
        lc_plot["avg_actual_lifespan_months"] = lc_plot["avg_actual_lifespan_months"].astype(float)
        lc_plot["avg_ongoing_age_months"] = lc_plot["avg_ongoing_age_months"].astype(float)
        fig2 = px.bar(lc_plot, x="product_name", y=["avg_actual_lifespan_months", "avg_ongoing_age_months"],
                      barmode="group", color_discrete_sequence=["#1B4332", "#74C69D"])
        st.plotly_chart(style_plotly(fig2, "Actual Completed Lifespan vs Ongoing Active Age (Months)"), width="stretch")

st.subheader("Product Lifecycle & Repair Summary")
st.dataframe(summary_df, width="stretch", hide_index=True)
render_csv_download(summary_df, "product_lifecycle_summary.csv")
