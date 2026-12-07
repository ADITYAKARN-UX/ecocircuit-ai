"""
Smart Production Optimization Wrapper.
Delegates core calculation to PostgreSQL function analytics.fn_calculate_recommended_production
and supports policy updates inside explicit transactions.
"""
import pandas as pd
from src.database.connection import run_query_df, get_transaction
from sqlalchemy import text


def get_production_recommendations(category_name: str | None = None) -> tuple[pd.DataFrame, float]:
    """Fetch production recommendations directly from PostgreSQL view."""
    sql = """
    SELECT
        product_id,
        product_name,
        category_name,
        brand,
        forecasted_demand,
        safety_stock,
        usable_existing_inventory,
        reserved_inventory,
        damaged_inventory,
        expected_usable_returns,
        recovered_usable_components,
        required_production
    FROM analytics.vw_production_requirements
    WHERE (CAST(:cat AS TEXT) IS NULL OR category_name = CAST(:cat AS TEXT))
    ORDER BY required_production DESC, product_name;
    """
    return run_query_df(sql, {"cat": category_name}, role="readonly")


def update_category_policy(
    category_id: int,
    safety_stock_days: int,
    min_safety_stock_units: int,
    return_usability_rate: float,
    component_recovery_rate: float,
) -> None:
    """Update safety stock & circular recovery policy inside an explicit transaction."""
    with get_transaction(role="app") as conn:
        conn.execute(
            text(
                """
                UPDATE inventory.production_policies
                SET safety_stock_days = :days,
                    min_safety_stock_units = :min_units,
                    return_usability_rate = :ret_rate,
                    component_recovery_rate = :comp_rate,
                    effective_from = CURRENT_DATE
                WHERE category_id = :cat_id AND product_id IS NULL;
                """
            ),
            {
                "days": safety_stock_days,
                "min_units": min_safety_stock_units,
                "ret_rate": return_usability_rate,
                "comp_rate": component_recovery_rate,
                "cat_id": category_id,
            },
        )
