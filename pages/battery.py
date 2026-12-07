import plotly.express as px
import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import FOREST_PALETTE, render_csv_download, render_empty_state, render_kpi_card, style_plotly

st.title("Battery Health Analytics")
st.caption("Module 6: Li-ion capacity degradation, charge cycles, thermal stress, and predicted vs actual capacity.")

df, _ = run_query_df("SELECT * FROM analytics.vw_battery_health_summary ORDER BY charge_cycles;")
if df.empty:
    render_empty_state("No battery health observations loaded.")
    st.stop()

if df["is_synthetic"].all():
    st.warning("Synthetic Demonstration Data: Physics-inspired Li-ion 18650 aging curves (not real NASA field telemetry).")

k1, k2, k3 = st.columns(3)
with k1:
    render_kpi_card("Observations", f"{len(df):,}", "Li-ion cells tracked")
with k2:
    render_kpi_card("Mean State of Health", f"{df['state_of_health_pct'].mean():.1f}%", "Current / Initial capacity")
with k3:
    eol_cnt = int((df["failure_status"] == "DEGRADED_EOL").sum())
    render_kpi_card("Degraded EOL Records", f"{eol_cnt}", "Capacity < 1.40 Ah")

c1, c2 = st.columns(2)
with c1:
    fig = px.scatter(df, x="charge_cycles", y="state_of_health_pct", color="failure_status",
                     color_discrete_sequence=["#2D6A4F", "#D97706", "#DC2626"])
    st.plotly_chart(style_plotly(fig, "State of Health (%) vs Charge Cycles"), use_container_width=True)

with c2:
    dist_df = df.groupby("failure_status", as_index=False).size()
    fig2 = px.pie(dist_df, names="failure_status", values="size", color_discrete_sequence=FOREST_PALETTE, hole=0.45)
    st.plotly_chart(style_plotly(fig2, "Battery Failure Status Distribution"), use_container_width=True)

st.dataframe(df, use_container_width=True, hide_index=True)
render_csv_download(df, "battery_health_analytics.csv")
