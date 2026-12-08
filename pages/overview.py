import plotly.express as px
import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import (
    FOREST_PALETTE,
    render_csv_download,
    render_empty_state,
    render_insight_box,
    render_kpi_card,
    render_page_header,
    style_plotly,
)

render_page_header(
    "Executive Overview",
    "See the big picture at a glance: how much electronic waste is generated, how much we recover back into the circular economy, and how smart reuse reduces new manufacturing.",
)

# 3-Step Visual Story: How EcoCircuit AI Works
s1, s2, s3 = st.columns(3)
with s1:
    st.markdown(
        """<div class="eco-step-card">
            <span class="eco-step-num">STEP 1 · TRACK</span>
            <div class="eco-step-title">Monitor Product Lifecycles</div>
            <div class="eco-step-desc">Follow electronics from sale through repairs, returns, and end-of-life e-waste across 9 categories.</div>
        </div>""",
        unsafe_allow_html=True,
    )
with s2:
    st.markdown(
        """<div class="eco-step-card">
            <span class="eco-step-num">STEP 2 · RECOVER</span>
            <div class="eco-step-title">Measure Recycling & Hazards</div>
            <div class="eco-step-desc">Audit material recovery (Copper, Gold, Lithium) and separate real air/water readings from material hazards.</div>
        </div>""",
        unsafe_allow_html=True,
    )
with s3:
    st.markdown(
        """<div class="eco-step-card">
            <span class="eco-step-num">STEP 3 · OPTIMIZE</span>
            <div class="eco-step-title">Cut Avoidable Production</div>
            <div class="eco-step-desc">Offset new manufacturing using usable inventory, verified returns, and harvested components—without double-counting.</div>
        </div>""",
        unsafe_allow_html=True,
    )

st.markdown("")

# Global Overview Filters
c_f1, c_f2 = st.columns(2)
regions_df, _ = run_query_df("SELECT region_name FROM core.regions WHERE region_name != 'Global' ORDER BY region_name;")
cats_df, _ = run_query_df("SELECT category_name FROM core.product_categories WHERE parent_category_id IS NULL ORDER BY category_name;")

sel_region = c_f1.selectbox("Filter by Region", ["All Regions"] + regions_df["region_name"].tolist())
sel_cat = c_f2.selectbox("Filter by Product Category", ["All Categories"] + cats_df["category_name"].tolist())

reg_param = None if sel_region == "All Regions" else sel_region
cat_param = None if sel_cat == "All Categories" else sel_cat

# KPIs from PostgreSQL
ew_kpi, _ = run_query_df(
    """
    SELECT
        COALESCE(SUM(er.generated_quantity_kg), 0) AS generated_kg,
        COALESCE(SUM(er.recycled_quantity_kg), 0) AS recycled_kg,
        ROUND(COALESCE(SUM(er.recycled_quantity_kg), 0) / NULLIF(SUM(er.generated_quantity_kg), 0) * 100, 2) AS recycling_pct
    FROM lifecycle.ewaste_records er
    JOIN core.regions r ON r.region_id = er.region_id
    JOIN core.products p ON p.product_id = er.product_id
    JOIN core.product_categories pc ON pc.category_id = p.category_id
    WHERE (CAST(:reg AS TEXT) IS NULL OR r.region_name = CAST(:reg AS TEXT))
      AND (CAST(:cat AS TEXT) IS NULL OR pc.category_name = CAST(:cat AS TEXT));
    """,
    {"reg": reg_param, "cat": cat_param},
)

prod_kpi, _ = run_query_df(
    """
    SELECT
        COUNT(*) AS total_products,
        COUNT(*) FILTER (WHERE active_status) AS active_products
    FROM core.products p
    JOIN core.product_categories pc ON pc.category_id = p.category_id
    WHERE (CAST(:cat AS TEXT) IS NULL OR pc.category_name = CAST(:cat AS TEXT));
    """,
    {"cat": cat_param},
)

rec_kpi, _ = run_query_df(
    """
    SELECT COALESCE(SUM(rr.recovered_quantity_kg), 0) AS recovered_kg
    FROM lifecycle.recycling_records rr
    JOIN core.products p ON p.product_id = rr.product_id
    JOIN core.product_categories pc ON pc.category_id = p.category_id
    WHERE (CAST(:cat AS TEXT) IS NULL OR pc.category_name = CAST(:cat AS TEXT));
    """,
    {"cat": cat_param},
)

inv_kpi, _ = run_query_df(
    """
    SELECT COALESCE(SUM(available_quantity), 0) AS avail_units
    FROM analytics.vw_inventory_summary
    WHERE (CAST(:cat AS TEXT) IS NULL OR category_name = CAST(:cat AS TEXT));
    """,
    {"cat": cat_param},
)

req_kpi, _ = run_query_df(
    """
    SELECT COALESCE(SUM(required_production), 0) AS req_units
    FROM analytics.vw_production_requirements
    WHERE (CAST(:cat AS TEXT) IS NULL OR category_name = CAST(:cat AS TEXT));
    """,
    {"cat": cat_param},
)

gen_kg = float(ew_kpi["generated_kg"].iloc[0])
rec_kg = float(ew_kpi["recycled_kg"].iloc[0])
pct = float(ew_kpi["recycling_pct"].iloc[0] or 0)
req_units = float(req_kpi["req_units"].iloc[0])
avail_units = int(inv_kpi["avail_units"].iloc[0])

r1 = st.columns(4)
with r1[0]:
    render_kpi_card("Total E-Waste Generated", f"{gen_kg:,.0f} kg", f"Scope: {sel_region} · {sel_cat}")
with r1[1]:
    render_kpi_card("Total E-Waste Recycled", f"{rec_kg:,.0f} kg", f"{pct:.1f}% diverted from disposal")
with r1[2]:
    render_kpi_card("Recycling Rate", f"{pct:.2f}%", "Recycled kg / Generated kg")
with r1[3]:
    render_kpi_card("Products Tracked", f"{int(prod_kpi['total_products'].iloc[0])}", f"{int(prod_kpi['active_products'].iloc[0])} active product models")

r2 = st.columns(3)
with r2[0]:
    render_kpi_card("Materials Recovered", f"{rec_kpi['recovered_kg'].iloc[0]:,.1f} kg", "Metals, minerals & harvested parts")
with r2[1]:
    render_kpi_card("Usable Warehouse Stock", f"{avail_units:,} units", "Ready to ship (excludes damaged/reserved)")
with r2[2]:
    render_kpi_card("Recommended New Production", f"{req_units:,.0f} units", "30-day target after circular offsets")

render_insight_box(
    "What this tells us",
    f"For {sel_region} ({sel_cat}), {pct:.1f}% of generated e-waste ({rec_kg:,.0f} kg out of {gen_kg:,.0f} kg) is formally recycled. "
    f"With {avail_units:,} usable units currently in stock plus expected returns and recovered components, "
    f"only {req_units:,.0f} new units need to be manufactured over the next 30 days.",
)

# Charts
c1, c2 = st.columns(2)
trend_df, _ = run_query_df(
    """
    SELECT
        er.reporting_year AS "Year",
        SUM(er.generated_quantity_kg) AS "Generated (kg)",
        SUM(er.recycled_quantity_kg) AS "Recycled (kg)"
    FROM lifecycle.ewaste_records er
    JOIN core.regions r ON r.region_id = er.region_id
    JOIN core.products p ON p.product_id = er.product_id
    JOIN core.product_categories pc ON pc.category_id = p.category_id
    WHERE (CAST(:reg AS TEXT) IS NULL OR r.region_name = CAST(:reg AS TEXT))
      AND (CAST(:cat AS TEXT) IS NULL OR pc.category_name = CAST(:cat AS TEXT))
    GROUP BY er.reporting_year
    ORDER BY er.reporting_year;
    """,
    {"reg": reg_param, "cat": cat_param},
)

with c1:
    if trend_df.empty:
        render_empty_state()
    else:
        trend_plot = trend_df.copy()
        trend_plot["Generated (kg)"] = trend_plot["Generated (kg)"].astype(float)
        trend_plot["Recycled (kg)"] = trend_plot["Recycled (kg)"].astype(float)
        fig = px.area(
            trend_plot,
            x="Year",
            y=["Generated (kg)", "Recycled (kg)"],
            color_discrete_sequence=["#1B4332", "#52B788"],
        )
        st.plotly_chart(style_plotly(fig, "Annual E-Waste Generated vs Recycled (kg)"), width="stretch")

cat_dist_df, _ = run_query_df(
    """
    SELECT category_name AS "Category", generated_kg AS "Generated (kg)", recycling_pct AS "Recycling Rate (%)"
    FROM analytics.vw_category_ewaste
    WHERE generated_kg > 0
    ORDER BY generated_kg DESC;
    """
)
with c2:
    if cat_dist_df.empty:
        render_empty_state()
    else:
        fig2 = px.bar(
            cat_dist_df,
            x="Category",
            y="Generated (kg)",
            color="Recycling Rate (%)",
            color_continuous_scale="Greens",
        )
        st.plotly_chart(style_plotly(fig2, "Which Product Categories Generate the Most E-Waste?"), width="stretch")

c3, c4 = st.columns(2)
reg_df, _ = run_query_df(
    """
    SELECT region_name AS "Region", generated_kg AS "Generated (kg)", recycling_pct AS "Recycling Rate (%)"
    FROM analytics.vw_regional_ewaste
    WHERE generated_kg > 0
    ORDER BY recycling_pct DESC;
    """
)
with c3:
    if not reg_df.empty:
        fig3 = px.bar(reg_df, x="Region", y="Recycling Rate (%)", color="Recycling Rate (%)", color_continuous_scale="Greens")
        st.plotly_chart(style_plotly(fig3, "Regional Recycling Efficiency (%)"), width="stretch")

lc_df, _ = run_query_df("SELECT lifecycle_status AS \"Status\", COUNT(*) AS \"Units\" FROM lifecycle.product_lifecycle GROUP BY lifecycle_status ORDER BY \"Units\" DESC;")
with c4:
    if not lc_df.empty:
        fig4 = px.pie(lc_df, names="Status", values="Units", color_discrete_sequence=FOREST_PALETTE, hole=0.45)
        st.plotly_chart(style_plotly(fig4, "Where Tracked Products Are in Their Lifecycle"), width="stretch")

with st.expander("Recent ETL & Data Pipeline Runs"):
    etl_df, _ = run_query_df(
        "SELECT pipeline_name, status, started_at, completed_at, rows_loaded, rows_rejected FROM audit.etl_runs ORDER BY etl_run_id DESC LIMIT 5;"
    )
    st.dataframe(etl_df, width="stretch", hide_index=True)

render_csv_download(trend_df, "ecocircuit_overview_ewaste_trend.csv")
