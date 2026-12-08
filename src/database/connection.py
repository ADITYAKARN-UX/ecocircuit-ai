"""
Database connection pooling, parameterized query execution, and transaction helpers.
Separates read-only explorer access from read-write application access.
Compatible with both local Docker PostgreSQL and cloud poolers (Neon/Supabase/Render).
"""
from contextlib import contextmanager
from decimal import Decimal
from typing import Any, Generator, Mapping, Optional
import time
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.database.config import get_settings

_ENGINES: dict[str, Engine] = {}


def get_engine(role: str = "readonly") -> Engine:
    """Get or create a pooled SQLAlchemy engine for the specified role."""
    if role not in _ENGINES:
        settings = get_settings()
        dsn = settings.get_dsn(role=role)
        _ENGINES[role] = create_engine(
            dsn,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            pool_recycle=1800,
            connect_args={"connect_timeout": 5},
        )
    return _ENGINES[role]


@contextmanager
def get_transaction(role: str = "app") -> Generator[Any, None, None]:
    """Provide a transactional connection that commits on success and rolls back on error."""
    engine = get_engine(role=role)
    with engine.begin() as conn:
        yield conn


def run_query_df(
    sql: str,
    params: Optional[Mapping[str, Any]] = None,
    role: str = "readonly",
    enforce_timeout: bool = False,
) -> tuple[pd.DataFrame, float]:
    """
    Execute a parameterized SQL query and return (DataFrame, execution_time_ms).
    Always uses bound parameters to prevent SQL injection.
    """
    engine = get_engine(role=role)
    settings = get_settings()
    start = time.perf_counter()
    with engine.connect() as conn:
        if enforce_timeout:
            conn.execute(text(f"SET statement_timeout = {int(settings.sql_explorer_timeout_ms)};"))
        result = conn.execute(text(sql), params or {})
        rows = result.fetchall()
        columns = list(result.keys())
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    df = pd.DataFrame(rows, columns=columns)
    for col in df.columns:
        if df[col].dtype == object:
            non_null = df[col].dropna()
            if not non_null.empty and isinstance(non_null.iloc[0], Decimal):
                df[col] = df[col].astype(float)
    return df, elapsed_ms


def run_scalar(
    sql: str,
    params: Optional[Mapping[str, Any]] = None,
    role: str = "readonly",
) -> Any:
    """Execute a parameterized query and return a single scalar value."""
    engine = get_engine(role=role)
    with engine.connect() as conn:
        return conn.execute(text(sql), params or {}).scalar()


def test_connection(role: str = "readonly") -> tuple[bool, str]:
    """Verify PostgreSQL connectivity and return (ok, server_version_or_error)."""
    try:
        version = run_scalar("SELECT version();", role=role)
        return True, str(version)
    except Exception as exc:
        return False, str(exc)
