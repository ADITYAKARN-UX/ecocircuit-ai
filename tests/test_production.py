from src.database.connection import run_query_df


def test_production_never_negative():
    df, _ = run_query_df("SELECT * FROM analytics.vw_production_requirements;")
    assert not df.empty
    assert (df["required_production"] >= 0).all()


def test_production_formula_consistency():
    df, _ = run_query_df("SELECT * FROM analytics.vw_production_requirements;")
    for _, r in df.iterrows():
        expected = max(
            0.0,
            round(
                float(r["forecasted_demand"])
                + float(r["safety_stock"])
                - float(r["usable_existing_inventory"])
                - float(r["expected_usable_returns"])
                - float(r["recovered_usable_components"]),
                2,
            ),
        )
        assert abs(float(r["required_production"]) - expected) <= 0.05


def test_zero_inventory_edge_case():
    df, _ = run_query_df(
        "SELECT * FROM analytics.fn_calculate_recommended_production(999999, 30);"
    )
    assert df.empty
