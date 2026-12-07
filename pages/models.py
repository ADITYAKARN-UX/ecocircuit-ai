import json
import plotly.express as px
import streamlit as st
from src.database.connection import run_query_df
from src.utilities.ui_theme import render_csv_download, render_empty_state, style_plotly

st.title("Predictive Model Performance")
st.caption("Actual Scikit-Learn training & holdout evaluation metrics persisted in PostgreSQL forecasting.model_registry.")

models_df, _ = run_query_df(
    """
    SELECT model_id, model_name, target_variable, algorithm, model_version,
           training_date, evaluation_metrics, limitations
    FROM forecasting.model_registry
    ORDER BY training_date DESC;
    """
)

if models_df.empty:
    render_empty_state("No models have been trained yet. Run `python -m src.forecasting.train_models`.")
else:
    for _, row in models_df.iterrows():
        metrics = row["evaluation_metrics"] if isinstance(row["evaluation_metrics"], dict) else json.loads(row["evaluation_metrics"])
        with st.container(border=True):
            st.subheader(f"{row['model_name']} ({row['model_version']})")
            st.caption(f"Algorithm: {row['algorithm']} | Target: `{row['target_variable']}` | Trained: {row['training_date']}")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("MAE", metrics.get("mae", "N/A"))
            c2.metric("RMSE", metrics.get("rmse", "N/A"))
            c3.metric("R²", metrics.get("r2", "N/A"))
            c4.metric(f"Baseline MAE ({metrics.get('baseline_name', 'Baseline')})", metrics.get("baseline_mae", "N/A"))
            st.info(f"Limitations: {row['limitations']}")

    st.divider()
    ew_fc_df, _ = run_query_df(
        """
        SELECT r.region_name, ef.forecast_year, ef.predicted_ewaste_kg, ef.lower_ci_kg, ef.upper_ci_kg
        FROM forecasting.ewaste_forecasts ef
        JOIN core.regions r ON r.region_id = ef.region_id
        ORDER BY ef.forecast_year, ef.predicted_ewaste_kg DESC;
        """
    )
    if not ew_fc_df.empty:
        fig = px.bar(ew_fc_df, x="region_name", y="predicted_ewaste_kg", color="forecast_year", barmode="group")
        st.plotly_chart(style_plotly(fig, "Forecasted E-Waste Generation (2026-2028) with 95% CI"), use_container_width=True)
        render_csv_download(ew_fc_df, "ewaste_forecasts_2026_2028.csv")
