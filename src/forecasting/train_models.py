"""
Python Predictive Analytics Module for EcoCircuit AI.
Trains real ML/statistical models from PostgreSQL data, evaluates against baselines
(MAE, RMSE, R2), saves joblib artifacts, and persists predictions & metadata to PostgreSQL.
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import psycopg
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.database.config import get_settings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = PROJECT_ROOT / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def _conn_str() -> str:
    s = get_settings()
    return (
        f"host={s.pg_host} port={s.pg_port} "
        f"dbname={s.pg_database} user={s.pg_admin_user} "
        f"password={s.pg_admin_password}"
    )


def _register_model(cur, payload: dict) -> int:
    cur.execute(
        """
        INSERT INTO forecasting.model_registry (
            model_name, target_variable, algorithm, training_dataset_id,
            training_date, evaluation_metrics, model_version, artifact_path, limitations
        ) VALUES (
            %(model_name)s, %(target_variable)s, %(algorithm)s, %(training_dataset_id)s,
            NOW(), %(evaluation_metrics)s::jsonb, %(model_version)s, %(artifact_path)s, %(limitations)s
        )
        ON CONFLICT (model_name, model_version) DO UPDATE SET
            training_date = NOW(),
            evaluation_metrics = EXCLUDED.evaluation_metrics,
            artifact_path = EXCLUDED.artifact_path,
            limitations = EXCLUDED.limitations
        RETURNING model_id;
        """,
        payload,
    )
    return cur.fetchone()[0]


def train_ewaste_forecaster(conn) -> dict:
    """Train regional e-waste forecaster with temporal train/test split (<=2023 vs >=2024)."""
    df = pd.read_sql(
        """
        SELECT
            er.region_id,
            r.region_name,
            er.reporting_year,
            SUM(er.generated_quantity_kg) AS generated_kg,
            MAX(er.dataset_id) AS dataset_id
        FROM lifecycle.ewaste_records er
        JOIN core.regions r ON r.region_id = er.region_id
        GROUP BY er.region_id, r.region_name, er.reporting_year
        ORDER BY er.region_id, er.reporting_year;
        """,
        conn,
    )
    if len(df) < 12:
        return {"status": "skipped", "reason": "Insufficient e-waste records"}

    train_df = df[df["reporting_year"] <= 2023].copy()
    test_df = df[df["reporting_year"] >= 2024].copy()

    pre = ColumnTransformer([
        ("reg", OneHotEncoder(handle_unknown="ignore"), ["region_name"]),
        ("num", StandardScaler(), ["reporting_year"]),
    ])
    pipe = Pipeline([("pre", pre), ("model", Ridge(alpha=1.0))])
    pipe.fit(train_df[["region_name", "reporting_year"]], train_df["generated_kg"])

    preds = pipe.predict(test_df[["region_name", "reporting_year"]])
    y_true = test_df["generated_kg"].values

    # Baseline: 2023 region value carried forward
    last_vals = train_df[train_df["reporting_year"] == 2023].set_index("region_name")["generated_kg"].to_dict()
    baseline_preds = test_df["region_name"].map(last_vals).fillna(train_df["generated_kg"].mean()).values

    mae = float(mean_absolute_error(y_true, preds))
    rmse = float(root_mean_squared_error(y_true, preds))
    r2 = float(r2_score(y_true, preds))
    base_mae = float(mean_absolute_error(y_true, baseline_preds))

    artifact_path = MODELS_DIR / "ewaste_ridge_v1.joblib"
    joblib.dump(pipe, artifact_path)

    residual_std = float(np.std(y_true - preds))
    metrics = {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "r2": round(r2, 4),
        "baseline_name": "Last-Year Carry-Forward (2023)",
        "baseline_mae": round(base_mae, 2),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
    }

    with conn.cursor() as cur:
        model_id = _register_model(cur, {
            "model_name": "EWasteRegionalForecaster",
            "target_variable": "generated_kg",
            "algorithm": "Ridge Regression (OneHot Region + Year)",
            "training_dataset_id": int(df["dataset_id"].dropna().iloc[0]) if df["dataset_id"].notna().any() else None,
            "evaluation_metrics": json.dumps(metrics),
            "model_version": "v1.0",
            "artifact_path": str(artifact_path),
            "limitations": "Trained on synthetic calibrated annual regional e-waste demo (2018-2023). Linear trend assumption.",
        })
        cur.execute("DELETE FROM forecasting.ewaste_forecasts WHERE model_id = %s;", (model_id,))
        regions = df[["region_id", "region_name"]].drop_duplicates()
        for f_year in [2026, 2027, 2028]:
            X_fut = regions[["region_name"]].copy()
            X_fut["reporting_year"] = f_year
            y_fut = pipe.predict(X_fut)
            for (_, rrow), yhat in zip(regions.iterrows(), y_fut):
                yhat_c = max(0.0, float(yhat))
                cur.execute(
                    """
                    INSERT INTO forecasting.ewaste_forecasts (
                        region_id, forecast_year, predicted_ewaste_kg, lower_ci_kg, upper_ci_kg, model_id
                    ) VALUES (%s, %s, %s, %s, %s, %s);
                    """,
                    (
                        int(rrow["region_id"]),
                        f_year,
                        round(yhat_c, 2),
                        round(max(0.0, yhat_c - 1.96 * residual_std), 2),
                        round(yhat_c + 1.96 * residual_std, 2),
                        model_id,
                    ),
                )
    conn.commit()
    return {"model": "EWasteRegionalForecaster", "metrics": metrics}


def train_battery_degradation_model(conn) -> dict:
    """Train GradientBoostingRegressor to predict remaining battery capacity."""
    df = pd.read_sql(
        """
        SELECT
            battery_record_id, battery_age_months, charge_cycles,
            initial_capacity, current_capacity, temperature, dataset_id
        FROM lifecycle.battery_health
        ORDER BY observation_date, battery_record_id;
        """,
        conn,
    )
    if len(df) < 30:
        return {"status": "skipped", "reason": "Insufficient battery records"}

    features = ["battery_age_months", "charge_cycles", "initial_capacity", "temperature"]
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    model = GradientBoostingRegressor(n_estimators=120, max_depth=3, random_state=42)
    model.fit(train_df[features], train_df["current_capacity"])

    preds = model.predict(test_df[features])
    y_true = test_df["current_capacity"].values
    baseline = np.full_like(y_true, train_df["current_capacity"].mean())

    metrics = {
        "mae": round(float(mean_absolute_error(y_true, preds)), 4),
        "rmse": round(float(root_mean_squared_error(y_true, preds)), 4),
        "r2": round(float(r2_score(y_true, preds)), 4),
        "baseline_name": "Training Mean Capacity",
        "baseline_mae": round(float(mean_absolute_error(y_true, baseline)), 4),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
    }

    artifact_path = MODELS_DIR / "battery_gbr_v1.joblib"
    joblib.dump(model, artifact_path)

    with conn.cursor() as cur:
        model_id = _register_model(cur, {
            "model_name": "BatteryCapacityDegradationGBR",
            "target_variable": "current_capacity",
            "algorithm": "GradientBoostingRegressor",
            "training_dataset_id": int(df["dataset_id"].dropna().iloc[0]) if df["dataset_id"].notna().any() else None,
            "evaluation_metrics": json.dumps(metrics),
            "model_version": "v1.0",
            "artifact_path": str(artifact_path),
            "limitations": "Trained on synthetic physics-inspired Li-ion 18650 aging data; not field telemetry.",
        })
        cur.execute("DELETE FROM forecasting.battery_degradation_predictions WHERE model_id = %s;", (model_id,))
        all_preds = model.predict(df[features])
        for (_, row), yhat in zip(df.iterrows(), all_preds):
            actual = float(row["current_capacity"])
            pred_val = float(yhat)
            cur.execute(
                """
                INSERT INTO forecasting.battery_degradation_predictions (
                    battery_record_id, predicted_capacity, actual_capacity, residual, model_id
                ) VALUES (%s, %s, %s, %s, %s);
                """,
                (int(row["battery_record_id"]), round(pred_val, 4), round(actual, 4), round(actual - pred_val, 4), model_id),
            )
    conn.commit()
    return {"model": "BatteryCapacityDegradationGBR", "metrics": metrics}


def train_demand_forecaster(conn) -> dict:
    """Train Ridge demand forecaster on product sales history."""
    df = pd.read_sql(
        """
        SELECT
            s.product_id,
            p.product_name,
            DATE_TRUNC('month', s.sale_date)::date AS sale_month,
            SUM(s.quantity) AS monthly_qty,
            MAX(s.dataset_id) AS dataset_id
        FROM core.sales s
        JOIN core.products p ON p.product_id = s.product_id
        GROUP BY s.product_id, p.product_name, DATE_TRUNC('month', s.sale_date)::date
        ORDER BY s.product_id, sale_month;
        """,
        conn,
    )
    if len(df) < 30:
        return {"status": "skipped", "reason": "Insufficient sales history"}

    df["month_idx"] = (pd.to_datetime(df["sale_month"]) - pd.to_datetime(df["sale_month"].min())).dt.days // 30
    df["month_of_year"] = pd.to_datetime(df["sale_month"]).dt.month

    cutoff = df["month_idx"].max() - 3
    train_df = df[df["month_idx"] <= cutoff]
    test_df = df[df["month_idx"] > cutoff]

    pre = ColumnTransformer([
        ("prod", OneHotEncoder(handle_unknown="ignore"), ["product_name"]),
        ("num", StandardScaler(), ["month_idx", "month_of_year"]),
    ])
    pipe = Pipeline([("pre", pre), ("model", Ridge(alpha=1.0))])
    pipe.fit(train_df[["product_name", "month_idx", "month_of_year"]], train_df["monthly_qty"])

    preds = pipe.predict(test_df[["product_name", "month_idx", "month_of_year"]])
    y_true = test_df["monthly_qty"].values
    prod_means = train_df.groupby("product_name")["monthly_qty"].mean().to_dict()
    baseline = test_df["product_name"].map(prod_means).fillna(train_df["monthly_qty"].mean()).values

    metrics = {
        "mae": round(float(mean_absolute_error(y_true, preds)), 2),
        "rmse": round(float(root_mean_squared_error(y_true, preds)), 2),
        "r2": round(float(r2_score(y_true, preds)), 4),
        "baseline_name": "Product Historical Mean",
        "baseline_mae": round(float(mean_absolute_error(y_true, baseline)), 2),
        "train_rows": len(train_df),
        "test_rows": len(test_df),
    }

    artifact_path = MODELS_DIR / "demand_ridge_v1.joblib"
    joblib.dump(pipe, artifact_path)

    with conn.cursor() as cur:
        _register_model(cur, {
            "model_name": "ProductDemandRidge",
            "target_variable": "monthly_qty",
            "algorithm": "Ridge Regression (Product + Trend + Seasonality)",
            "training_dataset_id": int(df["dataset_id"].dropna().iloc[0]) if df["dataset_id"].notna().any() else None,
            "evaluation_metrics": json.dumps(metrics),
            "model_version": "v1.0",
            "artifact_path": str(artifact_path),
            "limitations": "Trained on synthetic 18-month sales demo; assumes smooth seasonality.",
        })
    conn.commit()
    return {"model": "ProductDemandRidge", "metrics": metrics}


def train_all_models() -> list[dict]:
    results = []
    with psycopg.connect(_conn_str()) as conn:
        results.append(train_ewaste_forecaster(conn))
        results.append(train_battery_degradation_model(conn))
        results.append(train_demand_forecaster(conn))
    return results


if __name__ == "__main__":
    print(json.dumps(train_all_models(), indent=2))
