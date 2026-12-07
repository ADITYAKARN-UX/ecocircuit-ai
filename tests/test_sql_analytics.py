from database.queries.query_catalog import CURATED_QUERIES
from src.database.connection import run_query_df


def test_all_32_curated_queries_execute():
    assert len(CURATED_QUERIES) >= 30
    for q in CURATED_QUERIES:
        df, elapsed_ms = run_query_df(q["sql"], role="readonly")
        assert elapsed_ms >= 0
        assert df is not None


def test_ewaste_totals_and_recycling_rate():
    df, _ = run_query_df("SELECT * FROM analytics.vw_total_ewaste;")
    assert len(df) == 1
    row = df.iloc[0]
    assert row["total_generated_kg"] > 0
    assert 0 <= float(row["recycling_rate_of_generated_pct"]) <= 100
    assert row["total_recycled_kg"] <= row["total_collected_kg"]


def test_yoy_growth_view():
    df, _ = run_query_df("SELECT * FROM analytics.vw_annual_ewaste_growth ORDER BY reporting_year;")
    assert len(df) >= 2
    assert df["yoy_growth_pct"].iloc[0] is None or str(df["yoy_growth_pct"].iloc[0]) == "nan"
    assert df["cumulative_generated_kg"].is_monotonic_increasing


def test_nullable_parameterized_filters_in_psycopg3():
    """Verify CAST(:param AS TEXT) IS NULL prevents AmbiguousParameter in psycopg3."""
    from src.optimization.production_engine import get_production_recommendations

    df_all, _ = get_production_recommendations(None)
    df_comp, _ = get_production_recommendations("Computing")
    assert not df_all.empty
    assert not df_comp.empty
    assert len(df_comp) < len(df_all)

    df_ew, _ = run_query_df(
        """
        SELECT reporting_year, SUM(generated_quantity_kg) AS generated_kg
        FROM lifecycle.ewaste_records er
        JOIN core.regions r ON r.region_id = er.region_id
        WHERE er.reporting_year = ANY(:years)
          AND (CAST(:reg AS TEXT) IS NULL OR r.region_name = CAST(:reg AS TEXT))
        GROUP BY reporting_year;
        """,
        {"years": [2023, 2024, 2025], "reg": None},
    )
    assert len(df_ew) == 3
