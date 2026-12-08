import plotly.express as px
import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import (
    render_csv_download,
    render_empty_state,
    render_insight_box,
    render_kpi_card,
    render_page_header,
    style_plotly,
)

render_page_header(
    "Inventory Intelligence",
    "Separate truly usable warehouse stock from reserved customer orders and damaged units, and compare stock against 30-day forecasted demand.",
)

cats_df, _ = run_query_df("SELECT category_name FROM core.product_categories WHERE parent_category_id IS NULL ORDER BY category_name;")
sel_cat = st.selectbox("Product Category", ["All Categories"] + cats_df["category_name"].tolist())
cat_param = None if sel_cat == "All Categories" else sel_cat

inv_df, _ = run_query_df(
    """
    SELECT * FROM analytics.vw_demand_vs_inventory
    WHERE (CAST(:cat AS TEXT) IS NULL OR category_name = CAST(:cat AS TEXT))
    ORDER BY net_inventory_position ASC;
    """,
    {"cat": cat_param},
)

if inv_df.empty:
    render_empty_state()
    st.stop()

k1, k2, k3 = st.columns(3)
with k1:
    render_kpi_card("Available Usable Stock", f"{int(inv_df['available_quantity'].sum()):,}", "Excludes reserved & damaged")
with k2:
    render_kpi_card("Reserved Stock", f"{int(inv_df['reserved_quantity'].sum()):,}", "Allocated to orders")
with k3:
    render_kpi_card("Damaged Stock", f"{int(inv_df['damaged_quantity'].sum()):,}", "Quarantined / non-usable")

deficit_cnt = int((inv_df["net_inventory_position"] < 0).sum())
render_insight_box(
    "Stock Health Check",
    f"{deficit_cnt} out of {len(inv_df)} tracked product models currently have less available stock than 30-day forecasted demand.",
)

chart_df = inv_df.rename(columns={
    "product_name": "Product",
    "available_quantity": "Available Stock",
    "forecasted_demand_30d": "30-Day Forecasted Demand",
}).copy()
chart_df["Available Stock"] = chart_df["Available Stock"].astype(float)
chart_df["30-Day Forecasted Demand"] = chart_df["30-Day Forecasted Demand"].astype(float)
fig = px.bar(chart_df, x="Product", y=["Available Stock", "30-Day Forecasted Demand"], barmode="group",
             color_discrete_sequence=["#2D6A4F", "#9CA3AF"])
st.plotly_chart(style_plotly(fig, "Available Inventory vs 30-Day Forecasted Demand"), use_container_width=True)

st.dataframe(inv_df, use_container_width=True, hide_index=True)
render_csv_download(inv_df, "inventory_demand_position.csv")
