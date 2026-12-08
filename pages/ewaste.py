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
    "E-Waste Analytics",
    "Explore how electronic waste grows year over year, how much is collected versus left uncollected, and how much is actually recycled.",
)

years_df, _ = run_query_df("SELECT DISTINCT reporting_year FROM lifecycle.ewaste_records ORDER BY reporting_year;")
regions_df, _ = run_query_df("SELECT region_name FROM core.regions WHERE region_name != 'Global' ORDER BY region_name;")

col1, col2 = st.columns(2)
year_opts = years_df["reporting_year"].tolist()
sel_years = col1.multiselect("Reporting Years", year_opts, default=year_opts)
sel_reg = col2.selectbox("Region", ["All Regions"] + regions_df["region_name"].tolist())

if not sel_years:
    render_empty_state("Select at least one reporting year to view e-waste trends.")
    st.stop()

reg_param = None if sel_reg == "All Regions" else sel_reg

df, q_ms = run_query_df(
    """
    WITH filtered AS (
        SELECT
            er.reporting_year,
            SUM(er.generated_quantity_kg) AS generated_kg,
            SUM(er.collected_quantity_kg) AS collected_kg,
            SUM(er.recycled_quantity_kg) AS recycled_kg,
            SUM(er.disposed_quantity_kg) AS disposed_kg
        FROM lifecycle.ewaste_records er
        JOIN core.regions r ON r.region_id = er.region_id
        WHERE er.reporting_year = ANY(:years)
          AND (CAST(:reg AS TEXT) IS NULL OR r.region_name = CAST(:reg AS TEXT))
        GROUP BY er.reporting_year
    )
    SELECT
        reporting_year,
        generated_kg,
        collected_kg,
        recycled_kg,
        disposed_kg,
        ROUND(
            (generated_kg - LAG(generated_kg) OVER (ORDER BY reporting_year))
            / NULLIF(LAG(generated_kg) OVER (ORDER BY reporting_year), 0) * 100, 2
        ) AS yoy_growth_pct,
        ROUND(AVG(generated_kg) OVER (ORDER BY reporting_year ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS rolling_3yr_avg_kg
    FROM filtered
    ORDER BY reporting_year;
    """,
    {"years": sel_years, "reg": reg_param},
)

if df.empty:
    render_empty_state()
    st.stop()

tot_gen = float(df["generated_kg"].sum())
tot_col = float(df["collected_kg"].sum())
tot_rec = float(df["recycled_kg"].sum())

k1, k2, k3 = st.columns(3)
with k1:
    render_kpi_card("Total Generated", f"{tot_gen:,.0f} kg", f"PostgreSQL query: {q_ms} ms")
with k2:
    render_kpi_card("Total Collected", f"{tot_col:,.0f} kg", f"{(tot_col / tot_gen * 100) if tot_gen else 0:.1f}% collection rate")
with k3:
    render_kpi_card("Total Recycled", f"{tot_rec:,.0f} kg", f"{(tot_rec / tot_gen * 100) if tot_gen else 0:.1f}% recycling rate")

latest_yoy = df["yoy_growth_pct"].dropna()
yoy_msg = f"Latest annual growth is {latest_yoy.iloc[-1]:+.2f}%." if not latest_yoy.empty else ""
render_insight_box(
    "Collection & Recycling Gap",
    f"In {sel_reg}, {tot_gen - tot_col:,.0f} kg of e-waste was never formally collected across the selected years. {yoy_msg}",
)

chart_df = df.rename(columns={
    "reporting_year": "Year",
    "collected_kg": "Collected (kg)",
    "recycled_kg": "Recycled (kg)",
    "disposed_kg": "Disposed (kg)",
}).copy()
for col in ["Collected (kg)", "Recycled (kg)", "Disposed (kg)"]:
    chart_df[col] = chart_df[col].astype(float)
fig = px.bar(
    chart_df,
    x="Year",
    y=["Collected (kg)", "Recycled (kg)", "Disposed (kg)"],
    barmode="group",
    color_discrete_sequence=["#40916C", "#1B4332", "#9CA3AF"],
)
st.plotly_chart(style_plotly(fig, f"E-Waste Fate Over Time — {sel_reg}"), width="stretch")

st.subheader("Annual Breakdown (with YoY Growth & 3-Year Rolling Average)")
st.dataframe(df, width="stretch", hide_index=True)
render_csv_download(df, "ewaste_annual_analytics.csv")
