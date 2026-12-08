# EcoCircuit AI — Cloud Deployment Guide

> **Why not Vercel?**  
> Vercel runs stateless serverless functions (250 MB bundle limit, no persistent WebSockets, no Docker Compose). Streamlit requires a persistent WebSocket server (`/_stcore/stream`) and scientific Python packages (`pandas`, `scikit-learn`, `statsmodels`, `plotly`).  
> The recommended free cloud stack is **Neon (Cloud PostgreSQL)** + **Streamlit Community Cloud** (or **Render**).

---

## Option 1: Streamlit Community Cloud + Neon PostgreSQL (Recommended, Free)

### Step 1: Create a Free Cloud PostgreSQL Database on Neon
1. Go to [https://neon.tech](https://neon.tech) and sign in with GitHub.
2. Create a new project named `ecocircuit-ai` and copy the **Connection String** (e.g. `postgresql://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require`).

### Step 2: Initialize the Cloud Database & Load Data
Run these 3 commands once from your local terminal (pointing `DATABASE_URL` to your Neon connection string):
```powershell
$env:DATABASE_URL="postgresql://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require"
python -m src.database.init_db
python -m src.etl.etl_pipeline
python -m src.forecasting.train_models
```

### Step 3: Deploy on Streamlit Community Cloud
1. Go to [https://share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **New app** → Select repository `ADITYAKARN-UX/ecocircuit-ai`, branch `main`, main file `streamlit_app.py`.
3. Open **Advanced settings → Secrets** and paste:
   ```toml
   DATABASE_URL = "postgresql://user:pass@ep-xxx.aws.neon.tech/neondb?sslmode=require"
   SQL_EXPLORER_TIMEOUT_MS = "5000"
   SQL_EXPLORER_MAX_ROWS = "500"
   ```
4. Click **Deploy!**

---

## Option 2: One-Click Render Blueprint (`render.yaml`)
1. Go to [https://dashboard.render.com](https://dashboard.render.com) → **New → Blueprint**.
2. Connect `ADITYAKARN-UX/ecocircuit-ai` (Render automatically detects `render.yaml`).
3. Once provisioned, run `init_db`, `etl_pipeline`, and `train_models` once against the Render External Database URL.
