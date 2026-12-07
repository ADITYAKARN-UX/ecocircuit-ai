import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from src.database.connection import get_engine, run_query_df
from src.validation.sql_safety import validate_readonly_sql


def test_sql_safety_blocks_destructive_statements():
    for bad in [
        "DROP TABLE core.products;",
        "DELETE FROM core.sales;",
        "UPDATE core.products SET brand = 'hacked';",
        "SELECT 1; DROP TABLE core.products;",
        "INSERT INTO core.regions (region_name, continent) VALUES ('x', 'y');",
    ]:
        ok, _, err = validate_readonly_sql(bad)
        assert not ok, f"Should have blocked: {bad}"
        assert err


def test_sql_safety_allows_valid_select_and_cte():
    ok, sanitized, err = validate_readonly_sql("WITH x AS (SELECT 1 AS a) SELECT * FROM x")
    assert ok, err
    assert "LIMIT" in sanitized


def test_readonly_db_role_cannot_write():
    engine = get_engine(role="readonly")
    with pytest.raises(ProgrammingError):
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO core.regions (region_name, continent) VALUES ('HackerRegion', 'None');")
            )


def test_parameterized_query_prevents_sql_injection():
    malicious_input = "India' OR '1'='1"
    df, _ = run_query_df(
        "SELECT region_name FROM core.regions WHERE region_name = :reg;",
        {"reg": malicious_input},
    )
    assert df.empty
