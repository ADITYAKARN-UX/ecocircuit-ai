import plotly.express as px
import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import (
    render_csv_download,
    render_empty_state,
    render_insight_box,
    render_page_header,
    style_plotly,
)

render_page_header(
    "Environmental Intelligence",
    "Monitor Air, Water, and Soil measurements separately. Documented material hazards are shown strictly for reference—correlation is never presented as causal proof.",
)

c1, c2 = st.columns(2)
medium = c1.selectbox("Environmental Medium", ["air", "water", "soil"], format_func=lambda m: {"air": "Air Quality", "water": "Water Quality", "soil": "Soil Quality"}[m])
regions_df, _ = run_query_df("SELECT region_name FROM core.regions WHERE region_name != 'Global' ORDER BY region_name;")
sel_reg = c2.selectbox("Region", ["All Regions"] + regions_df["region_name"].tolist())
reg_param = None if sel_reg == "All Regions" else sel_reg

df, _ = run_query_df(
    """
    SELECT
        region_name, measurement_date, parameter_name, measurement_value, unit,
        monitoring_station, z_score, is_statistical_outlier, source_reference, is_synthetic
    FROM analytics.vw_environmental_summary
    WHERE environmental_medium = :med
      AND (CAST(:reg AS TEXT) IS NULL OR region_name = CAST(:reg AS TEXT))
    ORDER BY measurement_date, region_name;
    """,
    {"med": medium, "reg": reg_param},
)

if df.empty:
    render_empty_state(f"No {medium} measurements available for {sel_reg}.")
else:
    real_cnt = int((~df["is_synthetic"]).sum())
    synth_cnt = int(df["is_synthetic"].sum())
    render_insight_box(
        "Data Provenance",
        f"Showing {len(df)} {medium} observations ({real_cnt} from real external APIs, {synth_cnt} synthetic demo records).",
    )

    fig = px.line(df, x="measurement_date", y="measurement_value", color="parameter_name", markers=True)
    st.plotly_chart(style_plotly(fig, f"{medium.title()} Quality Measurements Over Time"), use_container_width=True)

    outliers = df[df["is_statistical_outlier"] == True]
    if not outliers.empty:
        st.warning(f"Detected {len(outliers)} statistical outlier(s) (|Z-score| >= 2.5):")
        st.dataframe(outliers, use_container_width=True, hide_index=True)

    st.dataframe(df, use_container_width=True, hide_index=True)
    render_csv_download(df, f"environmental_{medium}_measurements.csv")

st.divider()
st.subheader("Documented Material Hazards (Literature Reference Only — Not Causal Proof)")
hazards_df, _ = run_query_df(
    """
    SELECT m.material_name, erf.environmental_medium, erf.documented_hazard, erf.exposure_pathway, erf.source_reference
    FROM environment.environmental_risk_factors erf
    JOIN core.materials m ON m.material_id = erf.material_id
    WHERE erf.environmental_medium = :med;
    """,
    {"med": medium},
)
st.dataframe(hazards_df, use_container_width=True, hide_index=True)
