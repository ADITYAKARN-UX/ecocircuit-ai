# EcoCircuit AI — Data & Model Limitations

1. **Real vs. Synthetic Data Separation**:
   - **Real Open APIs**: World Bank Regional Context (`SP.URB.TOTL.IN.ZS`, 2018–2023) and Open-Meteo Copernicus CAMS Air Quality Observations (PM2.5, PM10, NO2, SO2) are real external observations.
   - **Unavailable External Endpoints**: During automated acquisition, USGS NWIS returned an empty time series for the selected site/window; this is recorded honestly in `audit.dataset_registry` (`data_quality_status = 'unavailable'`).
   - **Synthetic Demonstration Datasets**: Product-level annual e-waste (`lifecycle.ewaste_records`), Li-ion 18650 battery aging (`lifecycle.battery_health`), soil Lead (Pb) monitoring (`environment.environmental_measurements` where `is_synthetic = TRUE`), sales, inventory, lifecycle repairs, and recycling batches are clearly labeled `is_synthetic = TRUE` / `synthetic_or_real = 'synthetic'`. They are never presented as real-world field measurements.

2. **Non-Causal Environmental Reporting**:
   - `environment.environmental_risk_factors` documents known material hazards from literature (e.g., WHO, US EPA, UNEP).
   - Measured air/water/soil observations in `environment.environmental_measurements` are never attributed to a specific e-waste facility or material as causal proof.

3. **Predictive Model Scope**:
   - Models in `forecasting.model_registry` are trained on the loaded historical/synthetic datasets and evaluated on temporal holdouts.
   - Predictions are for circular-economy planning demonstration and should be re-trained before production deployment on enterprise ERP/telemetry feeds.
