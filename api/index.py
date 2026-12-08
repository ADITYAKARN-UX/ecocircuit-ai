"""
Vercel Serverless Entrypoint for EcoCircuit AI.
Lightweight Python BaseHTTPRequestHandler using only stdlib + psycopg[binary]
to stay well below Vercel's 250 MB serverless bundle limit.
"""
from http.server import BaseHTTPRequestHandler
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import psycopg

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from database.queries.query_catalog import CURATED_QUERIES
from src.validation.sql_safety import validate_readonly_sql


def _get_db_url() -> str:
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or ""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def _query_rows(sql: str, timeout_ms: int = 5000) -> tuple[list[dict], str | None]:
    db_url = _get_db_url()
    if not db_url:
        return [], "DATABASE_URL is not configured in Vercel Environment Variables."
    try:
        with psycopg.connect(db_url, connect_timeout=8) as conn:
            with conn.cursor() as cur:
                cur.execute(f"SET statement_timeout = {int(timeout_ms)};")
                cur.execute(sql)
                if cur.description is None:
                    return [], None
                cols = [d.name for d in cur.description]
                rows = []
                for r in cur.fetchall():
                    row_dict = {}
                    for k, v in zip(cols, r):
                        row_dict[k] = float(v) if hasattr(v, "as_tuple") else (str(v) if hasattr(v, "isoformat") else v)
                    rows.append(row_dict)
                return rows, None
    except Exception as exc:
        return [], str(exc)


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>EcoCircuit AI | E-Waste &amp; Circular Intelligence</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {
      --forest: #1B4332;
      --pine: #2D6A4F;
      --sage: #52B788;
      --mint: #D8F3DC;
      --bg: #F7F9F6;
      --card: #FFFFFF;
      --border: #DCE5DC;
      --text: #1F2933;
      --muted: #52606D;
    }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); }
    header { background: var(--forest); color: #fff; padding: 20px 32px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
    header h1 { margin: 0; font-size: 1.45rem; }
    header p { margin: 4px 0 0; font-size: 0.9rem; color: var(--mint); }
    .badge { background: rgba(255,255,255,0.14); padding: 6px 12px; border-radius: 999px; font-size: 0.82rem; }
    main { max-width: 1240px; margin: 24px auto; padding: 0 20px 48px; }
    .hero { background: var(--card); border: 1px solid var(--border); border-left: 5px solid var(--pine); border-radius: 12px; padding: 18px 22px; margin-bottom: 18px; }
    .steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; margin-bottom: 20px; }
    .step { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; }
    .step-tag { display: inline-block; background: var(--mint); color: var(--forest); font-weight: 700; font-size: 0.74rem; padding: 2px 9px; border-radius: 999px; margin-bottom: 6px; }
    .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 20px; }
    .kpi { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }
    .kpi-label { font-size: 0.75rem; font-weight: 600; text-transform: uppercase; color: var(--muted); letter-spacing: 0.04em; }
    .kpi-val { font-size: 1.65rem; font-weight: 700; color: var(--forest); margin: 6px 0 4px; }
    .kpi-sub { font-size: 0.8rem; color: var(--pine); }
    .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px; margin-bottom: 22px; }
    .panel { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; }
    .banner-warn { background: #FEF3C7; border: 1px solid #F59E0B; color: #92400E; padding: 14px 18px; border-radius: 10px; margin-bottom: 18px; display: none; }
    select, textarea, button { font-family: inherit; }
    select, textarea { width: 100%; padding: 10px; border: 1px solid var(--border); border-radius: 8px; margin-top: 6px; }
    button { background: var(--pine); color: #fff; border: none; padding: 10px 18px; border-radius: 8px; font-weight: 600; cursor: pointer; margin-top: 10px; }
    button:hover { background: var(--forest); }
    table { width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 0.85rem; }
    th, td { border-bottom: 1px solid var(--border); padding: 8px 10px; text-align: left; }
    th { background: #F1F5F2; color: var(--forest); }
    .scroll-table { overflow-x: auto; max-height: 360px; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>🌿 EcoCircuit AI</h1>
      <p>Predict Pollution. Optimize Production. Eliminate Avoidable E-Waste.</p>
    </div>
    <div id="db-status" class="badge">Connecting to PostgreSQL...</div>
  </header>
  <main>
    <div id="db-banner" class="banner-warn"></div>

    <div class="hero">
      <strong>SQL-First Circular Electronics Intelligence</strong>
      <p style="margin:6px 0 0;color:var(--muted);">Track product lifecycles, measure material recovery, and offset virgin manufacturing using usable inventory, verified returns, and harvested components—without double-counting.</p>
    </div>

    <div class="steps">
      <div class="step"><span class="step-tag">STEP 1 · TRACK</span><div><strong>Monitor Product Lifecycles</strong></div><p style="margin:4px 0 0;font-size:.86rem;color:var(--muted);">Follow electronics from sale through repairs, returns, and end-of-life e-waste across 9 categories.</p></div>
      <div class="step"><span class="step-tag">STEP 2 · RECOVER</span><div><strong>Measure Recycling &amp; Hazards</strong></div><p style="margin:4px 0 0;font-size:.86rem;color:var(--muted);">Audit material recovery and keep real environmental readings separate from literature hazards.</p></div>
      <div class="step"><span class="step-tag">STEP 3 · OPTIMIZE</span><div><strong>Cut Avoidable Production</strong></div><p style="margin:4px 0 0;font-size:.86rem;color:var(--muted);">Compute net production via PostgreSQL stored functions after circular offsets.</p></div>
    </div>

    <div class="kpis">
      <div class="kpi"><div class="kpi-label">Total E-Waste Generated</div><div id="kpi-gen" class="kpi-val">—</div><div class="kpi-sub">PostgreSQL lifecycle.ewaste_records</div></div>
      <div class="kpi"><div class="kpi-label">Total E-Waste Recycled</div><div id="kpi-rec" class="kpi-val">—</div><div id="kpi-rate" class="kpi-sub">—</div></div>
      <div class="kpi"><div class="kpi-label">Usable Warehouse Stock</div><div id="kpi-inv" class="kpi-val">—</div><div class="kpi-sub">Excludes reserved &amp; damaged</div></div>
      <div class="kpi"><div class="kpi-label">Recommended 30d Production</div><div id="kpi-prod" class="kpi-val">—</div><div class="kpi-sub">Net of returns &amp; recovered parts</div></div>
    </div>

    <div class="grid-2">
      <div class="panel"><div id="chart-annual" style="height:340px;"></div></div>
      <div class="panel"><div id="chart-category" style="height:340px;"></div></div>
    </div>

    <div class="panel">
      <h3 style="margin-top:0;color:var(--forest);">💻 Read-Only SQL Query Explorer (32-Query Portfolio)</h3>
      <label for="curated-select" style="font-size:.85rem;font-weight:600;">Choose a Curated Analytical Query:</label>
      <select id="curated-select"></select>
      <p id="query-desc" style="font-size:.86rem;color:var(--muted);margin:8px 0;"></p>
      <textarea id="sql-input" rows="5"></textarea>
      <button onclick="runCustomSql()">Execute Read-Only Query</button>
      <div id="sql-meta" style="font-size:.82rem;color:var(--pine);margin-top:8px;"></div>
      <div class="scroll-table" id="sql-result"></div>
    </div>
  </main>

  <script>
    let curated = [];

    function renderTable(elId, rows) {
      const el = document.getElementById(elId);
      if (!rows || rows.length === 0) { el.innerHTML = "<p style='color:#52606D'>No rows returned.</p>"; return; }
      const cols = Object.keys(rows[0]);
      let html = "<table><thead><tr>" + cols.map(c => `<th>${c}</th>`).join("") + "</tr></thead><tbody>";
      for (const r of rows) {
        html += "<tr>" + cols.map(c => `<td>${r[c] ?? ""}</td>`).join("") + "</tr>";
      }
      html += "</tbody></table>";
      el.innerHTML = html;
    }

    async function loadDashboard() {
      const res = await fetch("/api/overview");
      const data = await res.json();
      const statusEl = document.getElementById("db-status");
      const bannerEl = document.getElementById("db-banner");

      if (data.error) {
        statusEl.textContent = "DB Setup Needed";
        bannerEl.style.display = "block";
        bannerEl.innerHTML = `<strong>PostgreSQL Connection Notice:</strong> ${data.error}<br/>Add <code>DATABASE_URL</code> in Vercel Project Settings → Environment Variables (e.g. Neon PostgreSQL) and redeploy.`;
      } else {
        statusEl.textContent = "PostgreSQL Connected";
        const t = data.totals[0] || {};
        document.getElementById("kpi-gen").textContent = Number(t.total_generated_kg || 0).toLocaleString() + " kg";
        document.getElementById("kpi-rec").textContent = Number(t.total_recycled_kg || 0).toLocaleString() + " kg";
        document.getElementById("kpi-rate").textContent = (t.recycling_rate_of_generated_pct || 0) + "% recycling rate";
        document.getElementById("kpi-inv").textContent = Number(data.usable_inventory || 0).toLocaleString() + " units";
        document.getElementById("kpi-prod").textContent = Number(data.required_production || 0).toLocaleString() + " units";

        if (data.annual && data.annual.length) {
          Plotly.newPlot("chart-annual", [
            { x: data.annual.map(r => r.reporting_year), y: data.annual.map(r => r.generated_kg), name: "Generated (kg)", type: "scatter", fill: "tozeroy", line: { color: "#1B4332" } },
            { x: data.annual.map(r => r.reporting_year), y: data.annual.map(r => r.recycled_kg), name: "Recycled (kg)", type: "scatter", fill: "tozeroy", line: { color: "#52B788" } }
          ], { title: "Annual E-Waste Generated vs Recycled (kg)", margin: { t: 42, l: 55, r: 20, b: 35 } }, { responsive: true });
        }
        if (data.categories && data.categories.length) {
          Plotly.newPlot("chart-category", [{
            x: data.categories.map(r => r.category_name),
            y: data.categories.map(r => r.generated_kg),
            type: "bar",
            marker: { color: "#2D6A4F" }
          }], { title: "E-Waste by Product Category (kg)", margin: { t: 42, l: 55, r: 20, b: 80 } }, { responsive: true });
        }
      }

      const qRes = await fetch("/api/queries");
      curated = await qRes.json();
      const sel = document.getElementById("curated-select");
      curated.forEach((q, i) => {
        const opt = document.createElement("option");
        opt.value = i;
        opt.textContent = `${q.id}: ${q.title} (${q.sql_feature})`;
        sel.appendChild(opt);
      });
      sel.onchange = () => {
        const q = curated[sel.value];
        document.getElementById("query-desc").textContent = `${q.business_problem} — ${q.explanation}`;
        document.getElementById("sql-input").value = q.sql;
      };
      if (curated.length) sel.onchange();
    }

    async function runCustomSql() {
      const sql = document.getElementById("sql-input").value;
      const metaEl = document.getElementById("sql-meta");
      metaEl.textContent = "Running...";
      const res = await fetch("/api/sql", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sql })
      });
      const data = await res.json();
      if (data.error) {
        metaEl.style.color = "#B91C1C";
        metaEl.textContent = "Error: " + data.error;
        document.getElementById("sql-result").innerHTML = "";
      } else {
        metaEl.style.color = "#2D6A4F";
        metaEl.textContent = `Returned ${data.rows.length} row(s).`;
        renderTable("sql-result", data.rows);
      }
    }

    loadDashboard();
  </script>
</body>
</html>
"""


class handler(BaseHTTPRequestHandler):
    """Vercel Python Serverless HTTP Handler."""

    def _send_json(self, status: int, payload: object) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/api/health":
            rows, err = _query_rows("SELECT version() AS postgres_version;")
            if err:
                self._send_json(503, {"status": "unavailable", "error": err})
            else:
                self._send_json(200, {"status": "ok", "postgres": rows[0]})
            return

        if path == "/api/queries":
            self._send_json(200, CURATED_QUERIES)
            return

        if path == "/api/overview":
            totals, err = _query_rows("SELECT * FROM analytics.vw_total_ewaste;")
            if err:
                self._send_json(200, {"error": err})
                return
            annual, _ = _query_rows("SELECT reporting_year, generated_kg, recycled_kg FROM analytics.vw_annual_ewaste_growth ORDER BY reporting_year;")
            cats, _ = _query_rows("SELECT category_name, generated_kg, recycling_pct FROM analytics.vw_category_ewaste WHERE generated_kg > 0 ORDER BY generated_kg DESC;")
            inv, _ = _query_rows("SELECT COALESCE(SUM(available_quantity), 0) AS usable_inventory FROM analytics.vw_inventory_summary;")
            prod, _ = _query_rows("SELECT COALESCE(SUM(required_production), 0) AS required_production FROM analytics.vw_production_requirements;")
            self._send_json(200, {
                "totals": totals,
                "annual": annual,
                "categories": cats,
                "usable_inventory": inv[0]["usable_inventory"] if inv else 0,
                "required_production": prod[0]["required_production"] if prod else 0,
            })
            return

        self._send_html(200, HTML_PAGE)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path != "/api/sql":
            self._send_json(404, {"error": "Not found"})
            return

        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        max_rows = int(os.environ.get("SQL_EXPLORER_MAX_ROWS", "500"))
        timeout_ms = int(os.environ.get("SQL_EXPLORER_TIMEOUT_MS", "5000"))
        ok, sanitized_sql, err = validate_readonly_sql(body.get("sql", ""), max_rows=max_rows)
        if not ok:
            self._send_json(400, {"error": err})
            return

        rows, db_err = _query_rows(sanitized_sql, timeout_ms=timeout_ms)
        if db_err:
            self._send_json(400, {"error": db_err})
            return
        self._send_json(200, {"rows": rows})
