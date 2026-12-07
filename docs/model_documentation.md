# EcoCircuit AI — Predictive Model Documentation

All models are trained in Python (`src/forecasting/train_models.py`) using data queried directly from PostgreSQL, evaluated on holdout splits against explicit baselines, and persisted in `forecasting.model_registry` alongside `models/*.joblib`.

1. **EWasteRegionalForecaster (`v1.0`)**
   - **Algorithm:** Ridge Regression with One-Hot Region encoding & standardized year
   - **Target:** `generated_kg`
   - **Split:** Temporal holdout (`<= 2023` train, `>= 2024` test)
   - **Baseline:** Last-Year Carry-Forward (`2023`)
   - **Outputs:** 2026–2028 forecasts with 95% residual-based confidence intervals stored in `forecasting.ewaste_forecasts`.

2. **BatteryCapacityDegradationGBR (`v1.0`)**
   - **Algorithm:** `GradientBoostingRegressor`
   - **Target:** `current_capacity` (Ah)
   - **Features:** `battery_age_months`, `charge_cycles`, `initial_capacity`, `temperature`
   - **Baseline:** Training mean capacity
   - **Outputs:** Predicted capacity & residuals stored in `forecasting.battery_degradation_predictions`.

3. **ProductDemandRidge (`v1.0`)**
   - **Algorithm:** Ridge Regression with Product encoding, trend index, and month-of-year seasonality
   - **Target:** `monthly_qty`
   - **Baseline:** Product historical mean
