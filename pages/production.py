import plotly.express as px
import streamlit as st
from src.database.connection import run_query_df
from src.optimization.production_engine import get_production_recommendations, update_category_policy
from src.utilities.ui_theme import render_csv_download, render_empty_state, render_kpi_card, style_plotly

st.title("Smart Production Optimization")
st.caption("Module 3B: Required Production = MAX(0, Forecast + Safety Stock - Usable Inventory - Usable Returns - Recovered Components).")

cats_df, _ = run_query_df("SELECT category_id, category_name FROM core.product_categories WHERE parent_category_id IS NULL ORDER BY category_name;")
sel_cat = st.selectbox("Filter by Category", ["All Categories"] + cats_df["category_name"].tolist())
cat_param = None if sel_cat == "All Categories" else sel_cat

df, q_ms = get_production_recommendations(cat_param)
if df.empty:
    render_empty_state()
else:
    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("Total Required Production", f"{df['required_production'].sum():,.0f} units", f"SQL Function Latency: {q_ms} ms")
    with k2:
        render_kpi_card("Expected Usable Returns", f"{df['expected_usable_returns'].sum():,.1f} units", "Offsetting new production")
    with k3:
        render_kpi_card("Recovered Components", f"{df['recovered_usable_components'].sum():,.1f} eq. units", "Circular component reuse")

    plot_df = df.copy()
    for col in ["forecasted_demand", "usable_existing_inventory", "required_production"]:
        plot_df[col] = plot_df[col].astype(float)
    fig = px.bar(
        plot_df,
        x="product_name",
        y=["forecasted_demand", "usable_existing_inventory", "required_production"],
        barmode="group",
        color_discrete_sequence=["#74C69D", "#40916C", "#1B4332"],
    )
    st.plotly_chart(style_plotly(fig, "Demand vs Usable Inventory vs Required Production"), use_container_width=True)

    st.dataframe(df, use_container_width=True, hide_index=True)
    render_csv_download(df, "smart_production_requirements.csv")

with st.expander("Configure Category Safety-Stock & Circular Recovery Policy (Transactional Write)"):
    p_cat = st.selectbox("Category to Update", cats_df["category_name"].tolist())
    cat_id = int(cats_df.loc[cats_df["category_name"] == p_cat, "category_id"].iloc[0])
    c1, c2, c3, c4 = st.columns(4)
    days = c1.number_input("Safety Stock Days", min_value=1, max_value=90, value=14)
    min_u = c2.number_input("Min Safety Units", min_value=0, max_value=500, value=15)
    ret_r = c3.slider("Return Usability Rate", 0.0, 1.0, 0.35, 0.05)
    comp_r = c4.slider("Component Recovery Rate", 0.0, 1.0, 0.25, 0.05)
    if st.button("Save Policy to PostgreSQL"):
        update_category_policy(cat_id, int(days), int(min_u), float(ret_r), float(comp_r))
        st.success(f"Updated production policy for {p_cat}. Refreshing...")
        st.rerun()
