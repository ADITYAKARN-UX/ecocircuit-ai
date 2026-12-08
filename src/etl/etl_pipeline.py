"""
EcoCircuit AI ETL Pipeline: Extract -> Validate -> Transform -> Load -> Audit.
Uses PostgreSQL staging tables, duplicate detection, transactional writes,
and provenance registration in audit.dataset_registry & audit.etl_runs.
"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path, PureWindowsPath
import json
import uuid
import numpy as np
import pandas as pd
import psycopg

from src.database.init_db import get_admin_psycopg_dsn

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
SYNTH_DIR = PROJECT_ROOT / "data" / "synthetic_demo"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def compute_quality_score(df: pd.DataFrame) -> tuple[int, int, int, int, float]:
    """Calculate row_count, col_count, missing_values, duplicate_count, and quality_score (0-100)."""
    rows, cols = df.shape
    if rows == 0 or cols == 0:
        return 0, cols, 0, 0, 0.0
    missing = int(df.isna().sum().sum())
    dups = int(df.duplicated().sum())
    completeness = 1.0 - (missing / (rows * cols))
    uniqueness = 1.0 - (dups / rows)
    score = round(max(0.0, min(100.0, (0.65 * completeness + 0.35 * uniqueness) * 100.0)), 2)
    return rows, cols, missing, dups, score


def upsert_dataset_registry(cur, meta: dict, df: pd.DataFrame) -> int:
    """Register or update dataset metadata and quality metrics in audit.dataset_registry."""
    rows, cols, missing, dups, score = compute_quality_score(df)
    cur.execute(
        """
        INSERT INTO audit.dataset_registry (
            dataset_name, publisher, source_url, download_date, license_information,
            data_period, geographic_coverage, data_quality_status, synthetic_or_real,
            row_count, column_count, missing_values_count, duplicate_count, data_quality_score, notes
        ) VALUES (
            %(dataset_name)s, %(publisher)s, %(source_url)s, NOW(), %(license_information)s,
            %(data_period)s, %(geographic_coverage)s, %(data_quality_status)s, %(synthetic_or_real)s,
            %(row_count)s, %(column_count)s, %(missing)s, %(dups)s, %(score)s, %(notes)s
        )
        ON CONFLICT (dataset_name) DO UPDATE SET
            download_date = NOW(),
            row_count = EXCLUDED.row_count,
            column_count = EXCLUDED.column_count,
            missing_values_count = EXCLUDED.missing_values_count,
            duplicate_count = EXCLUDED.duplicate_count,
            data_quality_score = EXCLUDED.data_quality_score,
            data_quality_status = EXCLUDED.data_quality_status,
            notes = EXCLUDED.notes
        RETURNING dataset_id;
        """,
        {
            "dataset_name": meta["dataset_name"],
            "publisher": meta["publisher"],
            "source_url": meta["source_url"],
            "license_information": meta["license_information"],
            "data_period": meta.get("data_period", "N/A"),
            "geographic_coverage": meta.get("geographic_coverage", "Global"),
            "data_quality_status": "verified" if score >= 85 else "needs_review",
            "synthetic_or_real": meta["synthetic_or_real"],
            "row_count": rows,
            "column_count": cols,
            "missing": missing,
            "dups": dups,
            "score": score,
            "notes": meta.get("notes", ""),
        },
    )
    return cur.fetchone()[0]


def load_ewaste_via_staging(cur, csv_path: Path, dataset_id: int) -> tuple[int, int]:
    """Stage, validate, and load e-waste records idempotently."""
    df = pd.read_csv(csv_path)
    df.to_csv(PROCESSED_DIR / "cleaned_ewaste_records.csv", index=False)
    batch_id = f"ewaste_{uuid.uuid4().hex[:10]}"

    # Lookup product and region maps
    cur.execute("SELECT model_number, product_id FROM core.products;")
    product_map = dict(cur.fetchall())
    cur.execute("SELECT region_name, region_id FROM core.regions;")
    region_map = dict(cur.fetchall())

    staged_rows = []
    for _, r in df.iterrows():
        staged_rows.append((
            batch_id,
            r["region_name"],
            int(r["reporting_year"]),
            r["model_number"],
            float(r["generated_quantity_kg"]),
            float(r["collected_quantity_kg"]),
            float(r["recycled_quantity_kg"]),
            float(r["disposed_quantity_kg"]),
            r["source_reference"],
        ))

    cur.executemany(
        """
        INSERT INTO staging.raw_ewaste_import (
            batch_id, country_or_region, reporting_year, category_name,
            generated_quantity_kg, collected_quantity_kg, recycled_quantity_kg,
            disposed_quantity_kg, source_reference
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
        """,
        staged_rows,
    )

    # Validate & insert into production
    loaded = 0
    rejected = 0
    for _, r in df.iterrows():
        pid = product_map.get(r["model_number"])
        rid = region_map.get(r["region_name"])
        if pid is None or rid is None or r["generated_quantity_kg"] < 0:
            rejected += 1
            continue
        cur.execute(
            """
            INSERT INTO lifecycle.ewaste_records (
                product_id, reporting_year, region_id,
                generated_quantity_kg, collected_quantity_kg,
                recycled_quantity_kg, disposed_quantity_kg,
                source_reference, is_synthetic, dataset_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s)
            ON CONFLICT (product_id, reporting_year, region_id, source_reference) DO NOTHING;
            """,
            (
                pid,
                int(r["reporting_year"]),
                rid,
                float(r["generated_quantity_kg"]),
                float(r["collected_quantity_kg"]),
                float(r["recycled_quantity_kg"]),
                float(r["disposed_quantity_kg"]),
                r["source_reference"],
                dataset_id,
            ),
        )
        loaded += cur.rowcount

    cur.execute(
        "UPDATE staging.raw_ewaste_import SET validation_status = 'validated' WHERE batch_id = %s;",
        (batch_id,),
    )
    return loaded, rejected


def load_environment_via_staging(cur, csv_path: Path, dataset_id: int, is_synthetic: bool) -> tuple[int, int]:
    """Stage, validate, and load environmental measurements idempotently."""
    if not csv_path.exists():
        return 0, 0
    df = pd.read_csv(csv_path).drop_duplicates()
    batch_id = f"env_{uuid.uuid4().hex[:10]}"

    cur.execute("SELECT region_name, region_id FROM core.regions;")
    region_map = dict(cur.fetchall())

    staged = [
        (
            batch_id,
            r["region_name"],
            r["measurement_date"],
            r["environmental_medium"],
            r["parameter_name"],
            float(r["measurement_value"]),
            r["unit"],
            r["monitoring_station"],
            r["source_reference"],
        )
        for _, r in df.iterrows()
    ]
    cur.executemany(
        """
        INSERT INTO staging.raw_environment_import (
            batch_id, region_name, measurement_date, environmental_medium,
            parameter_name, measurement_value, unit, monitoring_station, source_reference
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
        """,
        staged,
    )

    loaded = 0
    rejected = 0
    for _, r in df.iterrows():
        rid = region_map.get(r["region_name"])
        if rid is None or r["environmental_medium"] not in ("air", "water", "soil"):
            rejected += 1
            continue
        # Deduplicate using natural check
        cur.execute(
            """
            SELECT 1 FROM environment.environmental_measurements
            WHERE region_id = %s AND measurement_date = %s AND environmental_medium = %s
              AND parameter_name = %s AND monitoring_station = %s;
            """,
            (rid, r["measurement_date"], r["environmental_medium"], r["parameter_name"], r["monitoring_station"]),
        )
        if cur.fetchone():
            continue
        cur.execute(
            """
            INSERT INTO environment.environmental_measurements (
                region_id, measurement_date, environmental_medium, parameter_name,
                measurement_value, unit, monitoring_station, source_reference,
                is_synthetic, dataset_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """,
            (
                rid,
                r["measurement_date"],
                r["environmental_medium"],
                r["parameter_name"],
                float(r["measurement_value"]),
                r["unit"],
                r["monitoring_station"],
                r["source_reference"],
                is_synthetic,
                dataset_id,
            ),
        )
        loaded += 1

    cur.execute(
        "UPDATE staging.raw_environment_import SET validation_status = 'validated' WHERE batch_id = %s;",
        (batch_id,),
    )
    return loaded, rejected


def load_battery_via_staging(cur, csv_path: Path, dataset_id: int) -> tuple[int, int]:
    """Stage, validate, and load battery health observations."""
    df = pd.read_csv(csv_path)
    batch_id = f"bat_{uuid.uuid4().hex[:10]}"
    cur.execute("SELECT model_number, product_id FROM core.products;")
    product_map = dict(cur.fetchall())

    staged = [
        (
            batch_id,
            r["model_number"],
            float(r["battery_age_months"]),
            int(r["charge_cycles"]),
            float(r["initial_capacity"]),
            float(r["current_capacity"]),
            float(r["temperature"]),
            r["observation_date"],
            r["failure_status"],
            r["source_reference"],
        )
        for _, r in df.iterrows()
    ]
    cur.executemany(
        """
        INSERT INTO staging.raw_battery_import (
            batch_id, product_name, battery_age_months, charge_cycles,
            initial_capacity, current_capacity, temperature, observation_date,
            failure_status, source_reference
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """,
        staged,
    )

    loaded = 0
    rejected = 0
    for _, r in df.iterrows():
        pid = product_map.get(r["model_number"])
        if pid is None or r["initial_capacity"] <= 0:
            rejected += 1
            continue
        cur.execute(
            """
            SELECT 1 FROM lifecycle.battery_health
            WHERE product_id = %s AND charge_cycles = %s AND observation_date = %s AND temperature = %s;
            """,
            (pid, int(r["charge_cycles"]), r["observation_date"], float(r["temperature"])),
        )
        if cur.fetchone():
            continue
        cur.execute(
            """
            INSERT INTO lifecycle.battery_health (
                product_id, battery_age_months, charge_cycles, initial_capacity,
                current_capacity, temperature, observation_date, failure_status,
                source_reference, is_synthetic, dataset_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s);
            """,
            (
                pid,
                float(r["battery_age_months"]),
                int(r["charge_cycles"]),
                float(r["initial_capacity"]),
                float(r["current_capacity"]),
                float(r["temperature"]),
                r["observation_date"],
                r["failure_status"],
                r["source_reference"],
                dataset_id,
            ),
        )
        loaded += 1

    cur.execute(
        "UPDATE staging.raw_battery_import SET validation_status = 'validated' WHERE batch_id = %s;",
        (batch_id,),
    )
    return loaded, rejected


def seed_operational_circular_data(cur, dataset_id: int) -> None:
    """
    Seed sales, inventory transactions, product lifecycle, repair records,
    recycling records, and baseline demand forecasts (clearly marked synthetic)
    if not already populated.
    """
    cur.execute("SELECT COUNT(*) FROM core.sales;")
    if cur.fetchone()[0] > 0:
        return

    rng = np.random.default_rng(101)
    cur.execute("SELECT product_id, model_number FROM core.products ORDER BY product_id;")
    products = cur.fetchall()
    cur.execute("SELECT region_id FROM core.regions WHERE region_name != 'Global';")
    region_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT warehouse_id FROM inventory.warehouses;")
    warehouse_ids = [w[0] for w in cur.fetchall()]
    cur.execute("SELECT material_id FROM core.materials;")
    material_ids = [m[0] for m in cur.fetchall()]
    cur.execute("SELECT facility_id FROM lifecycle.recycling_facilities;")
    facility_ids = [f[0] for f in cur.fetchall()]

    # 1. Sales (24 months of monthly sales per product)
    segments = ["Enterprise", "Consumer", "Government", "Education"]
    base_prices = {
        "EC-LAP-1500": 1150, "EC-SRV-4000": 4200, "NM-PHN-14P": 899,
        "VC-BAT-18650": 45, "LM-TV-55OLED": 1299, "GH-REF-320": 950,
        "NP-RTR-6E": 180, "VC-CHG-65W": 39, "PE-PRT-420": 420, "MC-PLC-900": 780,
    }
    today = date.today()
    for pid, model in products:
        price = base_prices.get(model, 250)
        for m_offset in range(18, 0, -1):
            sdate = today - timedelta(days=30 * m_offset)
            qty = int(rng.integers(35, 180))
            cur.execute(
                """
                INSERT INTO core.sales (product_id, sale_date, quantity, unit_price, region_id, customer_segment, is_synthetic, dataset_id)
                VALUES (%s, %s, %s, %s, %s, %s, TRUE, %s);
                """,
                (pid, sdate, qty, price, int(rng.choice(region_ids)), str(rng.choice(segments)), dataset_id),
            )

    # 2. Inventory via inventory_transactions (trigger auto-updates inventory.inventory!)
    for pid, _ in products:
        for wid in warehouse_ids:
            receipt_qty = int(rng.integers(60, 220))
            reserve_qty = int(rng.integers(5, 25))
            dmg_qty = int(rng.integers(1, 8))
            cur.execute(
                """
                INSERT INTO inventory.inventory_transactions (product_id, warehouse_id, transaction_type, quantity, reference_id, notes)
                VALUES (%s, %s, 'RECEIPT', %s, %s, 'Initial circular warehouse stock');
                """,
                (pid, wid, receipt_qty, f"INIT-{pid}-{wid}"),
            )
            cur.execute(
                """
                INSERT INTO inventory.inventory_transactions (product_id, warehouse_id, transaction_type, quantity, reference_id, notes)
                VALUES (%s, %s, 'RESERVE', %s, %s, 'Customer order allocation');
                """,
                (pid, wid, reserve_qty, f"RES-{pid}-{wid}"),
            )
            cur.execute(
                """
                INSERT INTO inventory.inventory_transactions (product_id, warehouse_id, transaction_type, quantity, reference_id, notes)
                VALUES (%s, %s, 'DAMAGE', %s, %s, 'Transit inspection damage');
                """,
                (pid, wid, dmg_qty, f"DMG-{pid}-{wid}"),
            )

    # 3. Product Lifecycle & Repair Records
    statuses = ["IN_USE", "IN_USE", "IN_REPAIR", "RETURNED", "DISPOSED", "RECYCLED"]
    components = ["Battery Pack", "Power Supply", "Motherboard", "Display Panel", "Cooling Fan"]
    for idx in range(1, 121):
        pid = products[idx % len(products)][0]
        rid = region_ids[idx % len(region_ids)]
        st = statuses[idx % len(statuses)]
        pdate = today - timedelta(days=int(rng.integers(180, 1400)))
        idate = pdate + timedelta(days=int(rng.integers(2, 20)))
        ddate = (pdate + timedelta(days=int(rng.integers(360, 1100)))) if st in ("DISPOSED", "RECYCLED") else None
        if ddate and ddate > today:
            ddate = today - timedelta(days=5)
        usable_ret = (st == "RETURNED" and (idx % 2 == 0))
        cur.execute(
            """
            INSERT INTO lifecycle.product_lifecycle (
                product_id, serial_reference, purchase_date, installation_date,
                disposal_date, lifecycle_status, region_id, is_usable_return, is_synthetic, dataset_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s)
            RETURNING lifecycle_id;
            """,
            (pid, f"SN-ECO-{2024000 + idx}", pdate, idate, ddate, st, rid, usable_ret, dataset_id),
        )
        lid = cur.fetchone()[0]
        # Add 1-3 repairs for some units
        n_repairs = 2 if idx % 4 == 0 else (1 if idx % 2 == 0 else 0)
        for r_i in range(n_repairs):
            rdate = pdate + timedelta(days=int(rng.integers(60, 300)) + r_i * 90)
            if rdate > today:
                rdate = today - timedelta(days=2)
            cur.execute(
                """
                INSERT INTO lifecycle.repair_records (
                    lifecycle_id, repair_date, component_name, repair_cost, repair_status, replacement_required, is_synthetic
                ) VALUES (%s, %s, %s, %s, 'COMPLETED', %s, TRUE);
                """,
                (lid, rdate, str(rng.choice(components)), round(float(rng.uniform(25, 240)), 2), bool(r_i > 0)),
            )

    # 4. Recycling Records
    methods = ["Hydrometallurgical", "Pyrometallurgical", "Mechanical Shredding", "Direct Component Harvest"]
    for idx in range(1, 81):
        pid = products[idx % len(products)][0]
        mid = material_ids[idx % len(material_ids)]
        fid = facility_ids[idx % len(facility_ids)]
        method = methods[idx % len(methods)]
        pdate = today - timedelta(days=int(rng.integers(1, 90)))
        recv = round(float(rng.uniform(120, 1500)), 2)
        recov = round(recv * float(rng.uniform(0.55, 0.90)), 2)
        rej = round(recv - recov, 2)
        usable_comp = (method == "Direct Component Harvest" or idx % 5 == 0)
        cur.execute(
            """
            INSERT INTO lifecycle.recycling_records (
                product_id, material_id, processing_date, received_quantity_kg,
                recovered_quantity_kg, rejected_quantity_kg, recycling_method,
                facility_id, is_usable_component, source_reference, is_synthetic, dataset_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'EcoCircuit Synthetic Recycling Demo', TRUE, %s);
            """,
            (pid, mid, pdate, recv, recov, rej, method, fid, usable_comp, dataset_id),
        )

    # 5. Baseline Demand Forecasts (next 30 days)
    for pid, _ in products:
        for d_off in [5, 15, 25]:
            fdate = today + timedelta(days=d_off)
            pred_q = round(float(rng.uniform(80, 260)), 2)
            cur.execute(
                """
                INSERT INTO forecasting.demand_forecasts (
                    product_id, forecast_date, forecast_horizon, predicted_quantity, model_name, model_version
                ) VALUES (%s, %s, 30, %s, 'BaselineMovingAvg', 'v1.0');
                """,
                (pid, fdate, pred_q),
            )


def run_etl() -> dict:
    """Execute full ETL pipeline and return summary."""
    conn_str = get_admin_psycopg_dsn()

    manifest_path = RAW_DIR / "acquisition_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError("Run acquire_datasets.py before running ETL.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    summary = {"loaded": {}, "errors": []}
    with psycopg.connect(conn_str) as conn:
        with conn.cursor() as cur:
            # Start ETL run log
            cur.execute(
                "INSERT INTO audit.etl_runs (pipeline_name, status) VALUES ('EcoCircuit_Full_ETL', 'running') RETURNING etl_run_id;"
            )
            etl_run_id = cur.fetchone()[0]
            total_loaded = 0
            total_rejected = 0

            # 1. Real environmental datasets (Open-Meteo Air, USGS Water)
            for ds in manifest.get("real_datasets", []):
                if ds.get("status") == "acquired" and ds.get("file_path"):
                    fpath = Path(ds["file_path"])
                    if not fpath.exists():
                        fpath = RAW_DIR / PureWindowsPath(ds["file_path"]).name
                    df = pd.read_csv(fpath)
                    ds_id = upsert_dataset_registry(cur, ds, df)
                    if "air_quality" in fpath.name or "water_quality" in fpath.name:
                        ld, rj = load_environment_via_staging(cur, fpath, ds_id, is_synthetic=False)
                        summary["loaded"][ds["dataset_name"]] = ld
                        total_loaded += ld
                        total_rejected += rj
                    else:
                        summary["loaded"][ds["dataset_name"]] = len(df)
                else:
                    # Document unavailable source honestly
                    cur.execute(
                        """
                        INSERT INTO audit.dataset_registry (
                            dataset_name, publisher, source_url, license_information,
                            data_quality_status, synthetic_or_real, notes
                        ) VALUES (%s, %s, %s, %s, 'unavailable', %s, %s)
                        ON CONFLICT (dataset_name) DO UPDATE SET
                            data_quality_status = 'unavailable',
                            notes = EXCLUDED.notes;
                        """,
                        (
                            ds["dataset_name"], ds["publisher"], ds["source_url"],
                            ds["license_information"], ds["synthetic_or_real"],
                            f"Unavailable during acquisition: {ds.get('error')}",
                        ),
                    )

            # 2. Synthetic demo datasets
            synth_meta = {
                "ewaste": {
                    "dataset_name": "EcoCircuit Synthetic E-Waste Demo (2018-2025)",
                    "publisher": "EcoCircuit AI",
                    "source_url": "local://data/synthetic_demo/synthetic_ewaste_records.csv",
                    "license_information": "MIT / Synthetic Demo",
                    "data_period": "2018-2025",
                    "geographic_coverage": "9 Major Economies",
                    "synthetic_or_real": "synthetic",
                    "notes": "Clearly labeled synthetic e-waste generation/recycling demo.",
                },
                "battery": {
                    "dataset_name": "EcoCircuit Synthetic Li-Ion Battery Aging Demo",
                    "publisher": "EcoCircuit AI",
                    "source_url": "local://data/synthetic_demo/synthetic_battery_health.csv",
                    "license_information": "MIT / Synthetic Demo",
                    "data_period": "2024-2026",
                    "geographic_coverage": "Lab Simulation",
                    "synthetic_or_real": "synthetic",
                    "notes": "Physics-inspired synthetic Li-ion 18650 capacity fade dataset.",
                },
                "soil": {
                    "dataset_name": "EcoCircuit Synthetic Soil Monitoring Demo",
                    "publisher": "EcoCircuit AI",
                    "source_url": "local://data/synthetic_demo/synthetic_soil_measurements.csv",
                    "license_information": "MIT / Synthetic Demo",
                    "data_period": "2025",
                    "geographic_coverage": "India, USA, Germany, Nigeria",
                    "synthetic_or_real": "synthetic",
                    "notes": "Synthetic soil Lead (Pb) monitoring with injected outlier.",
                },
            }

            synth_paths = manifest.get("synthetic_demo_datasets", {})
            for key, meta in synth_meta.items():
                fpath = Path(synth_paths[key])
                if not fpath.exists():
                    fpath = SYNTH_DIR / PureWindowsPath(synth_paths[key]).name
                df = pd.read_csv(fpath)
                ds_id = upsert_dataset_registry(cur, meta, df)
                if key == "ewaste":
                    ld, rj = load_ewaste_via_staging(cur, fpath, ds_id)
                elif key == "battery":
                    ld, rj = load_battery_via_staging(cur, fpath, ds_id)
                else:
                    ld, rj = load_environment_via_staging(cur, fpath, ds_id, is_synthetic=True)
                summary["loaded"][meta["dataset_name"]] = ld
                total_loaded += ld
                total_rejected += rj

            # 3. Seed operational circular data (sales, inventory, lifecycle, repairs, recycling)
            ops_meta = {
                "dataset_name": "EcoCircuit Synthetic Circular Operations Demo",
                "publisher": "EcoCircuit AI",
                "source_url": "local://generated_operational_demo",
                "license_information": "MIT / Synthetic Demo",
                "data_period": "2023-2026",
                "geographic_coverage": "Global Warehouses & Facilities",
                "synthetic_or_real": "synthetic",
                "notes": "Synthetic sales, inventory transactions, lifecycle, repairs, recycling.",
            }
            ops_ds_id = upsert_dataset_registry(cur, ops_meta, pd.DataFrame({"row": range(120)}))
            seed_operational_circular_data(cur, ops_ds_id)

            # Refresh materialized views
            cur.execute("CALL analytics.sp_refresh_materialized_views();")

            # Complete ETL audit log
            cur.execute(
                """
                UPDATE audit.etl_runs
                SET completed_at = NOW(), status = 'completed',
                    rows_extracted = %s, rows_validated = %s,
                    rows_loaded = %s, rows_rejected = %s
                WHERE etl_run_id = %s;
                """,
                (total_loaded + total_rejected, total_loaded, total_loaded, total_rejected, etl_run_id),
            )
        conn.commit()
    return summary


if __name__ == "__main__":
    print(json.dumps(run_etl(), indent=2))
