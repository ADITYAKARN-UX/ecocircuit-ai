import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from src.database.connection import get_engine, run_scalar, test_connection as check_db_conn


def test_database_connectivity():
    ok_ro, msg_ro = check_db_conn(role="readonly")
    ok_app, msg_app = check_db_conn(role="app")
    assert ok_ro, f"Readonly connection failed: {msg_ro}"
    assert ok_app, f"App connection failed: {msg_app}"


def test_required_schemas_and_tables_exist():
    cnt = run_scalar(
        """
        SELECT COUNT(*)
        FROM information_schema.tables
        WHERE table_schema IN ('core', 'inventory', 'lifecycle', 'environment', 'analytics', 'forecasting', 'audit', 'staging');
        """
    )
    assert cnt >= 24


def test_foreign_key_integrity_prevents_orphan_product():
    engine = get_engine(role="app")
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO core.products (product_name, category_id, brand, model_number, estimated_lifespan_months, product_weight_kg)
                    VALUES ('OrphanTest', 999999, 'TestBrand', 'ORPHAN-01', 12, 1.0);
                    """
                )
            )


def test_transaction_rollback_on_error():
    before = run_scalar("SELECT COUNT(*) FROM core.regions;")
    engine = get_engine(role="app")
    with pytest.raises(Exception):
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO core.regions (region_name, continent) VALUES ('RollbackTestRegion', 'Test');")
            )
            raise RuntimeError("Simulated failure")
    after = run_scalar("SELECT COUNT(*) FROM core.regions;")
    assert before == after
