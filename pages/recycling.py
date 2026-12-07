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
    "Recycling & Material Recovery Analytics",
    "Compare recycling facility performance, recovery methods, and the economic value of recovered Copper, Gold, Lithium, and Cobalt.",
)

fac_df, _ = run_query_df("SELECT DISTINCT facility_name FROM lifecycle.recycling_facilities ORDER BY facility_name;")
sel_fac = st.selectbox("Recycling Facility", ["All Facilities"] + fac_df["facility_name"].tolist())
fac_param = None if sel_fac == "All Facilities" else sel_fac

eff_df, _ = run_query_df(
    """
    SELECT * FROM analytics.vw_recycling_efficiency
    WHERE (CAST(:fac AS TEXT) IS NULL OR facility_name = CAST(:fac AS TEXT))
    ORDER BY recovery_efficiency_pct DESC;
    """,
    {"fac": fac_param},
)

mat_df, _ = run_query_df(
    """
    SELECT
        material_name, material_type, batches, received_kg, recovered_kg, rejected_kg,
        ROUND(recovered_kg / NULLIF(received_kg, 0) * 100, 2) AS recovery_pct,
        estimated_recovery_value_usd
    FROM analytics.mv_material_recovery_summary
    ORDER BY estimated_recovery_value_usd DESC;
    """
)

if eff_df.empty:
    render_empty_state()
else:
    tot_recv = float(eff_df["total_received_kg"].sum())
    tot_recov = float(eff_df["total_recovered_kg"].sum())
    pct = (tot_recov / tot_recv * 100) if tot_recv > 0 else 0.0

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("Total Waste Received", f"{tot_recv:,.1f} kg")
    with k2:
        render_kpi_card("Total Materials Recovered", f"{tot_recov:,.1f} kg")
    with k3:
        render_kpi_card("Overall Recovery Efficiency", f"{pct:.2f}%")

    if not mat_df.empty:
        top_mat = mat_df.iloc[0]
        render_insight_box(
            "Highest Value Recovery Stream",
            f"{top_mat['material_name']} ({top_mat['material_type']}) leads total estimated recovery value at ${float(top_mat['estimated_recovery_value_usd']):,.2f}.",
        )

    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(eff_df, x="facility_name", y="recovery_efficiency_pct", color="recycling_method", barmode="group")
        st.plotly_chart(style_plotly(fig, "Facility & Method Recovery Efficiency (%)"), use_container_width=True)
    with c2:
        fig2 = px.bar(mat_df, x="material_name", y="estimated_recovery_value_usd", color="material_type")
        st.plotly_chart(style_plotly(fig2, "Estimated Material Recovery Value (USD)"), use_container_width=True)

st.subheader("Material Recovery Report")
st.dataframe(mat_df, use_container_width=True, hide_index=True)
render_csv_download(mat_df, "material_recovery_report.csv")
