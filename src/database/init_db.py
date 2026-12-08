"""
Database initializer: executes all SQL schema, constraint, index, role,
function, trigger, procedure, view, and seed files in deterministic order.
Supports both local Docker PostgreSQL and cloud DATABASE_URL.
"""
from pathlib import Path
import psycopg
from psycopg import sql
from src.database.config import get_settings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_DIR = PROJECT_ROOT / "database"

EXECUTION_ORDER = [
    DB_DIR / "schema" / "01_create_schemas.sql",
    DB_DIR / "schema" / "02_create_tables.sql",
    DB_DIR / "schema" / "03_constraints.sql",
    DB_DIR / "schema" / "04_indexes.sql",
    DB_DIR / "schema" / "05_roles_security.sql",
    DB_DIR / "functions" / "01_lifecycle_and_production_functions.sql",
    DB_DIR / "triggers" / "01_audit_and_inventory_triggers.sql",
    DB_DIR / "procedures" / "01_production_and_etl_procedures.sql",
    DB_DIR / "views" / "01_ewaste_views.sql",
    DB_DIR / "views" / "02_lifecycle_and_recycling_views.sql",
    DB_DIR / "views" / "03_environment_and_battery_views.sql",
    DB_DIR / "seeds" / "01_master_reference_seed.sql",
]


def get_admin_psycopg_dsn() -> str:
    settings = get_settings()
    if settings.database_url and not settings.pg_admin_password:
        return settings.database_url
    return (
        f"host={settings.pg_host} port={settings.pg_port} "
        f"dbname={settings.pg_database} user={settings.pg_admin_user} "
        f"password={settings.pg_admin_password} sslmode={settings.pg_sslmode}"
    )


def initialize_database() -> None:
    settings = get_settings()
    conn_str = get_admin_psycopg_dsn()

    with psycopg.connect(conn_str, autocommit=True) as conn:
        with conn.cursor() as cur:
            for sql_file in EXECUTION_ORDER:
                if not sql_file.exists():
                    raise FileNotFoundError(f"Missing SQL file: {sql_file}")
                print(f"Executing {sql_file.relative_to(PROJECT_ROOT)} ...")
                cur.execute(sql_file.read_text(encoding="utf-8"))

            # Set role passwords from environment variables safely (skip if managed DB)
            try:
                if settings.pg_app_password:
                    cur.execute(
                        sql.SQL("ALTER ROLE ecocircuit_app WITH PASSWORD {}").format(
                            sql.Literal(settings.pg_app_password)
                        )
                    )
                if settings.pg_readonly_password:
                    cur.execute(
                        sql.SQL("ALTER ROLE ecocircuit_readonly WITH PASSWORD {}").format(
                            sql.Literal(settings.pg_readonly_password)
                        )
                    )
            except psycopg.errors.InsufficientPrivilege:
                print("Managed DB detected: skipping ALTER ROLE password assignment.")

    print("Database initialization completed successfully.")


if __name__ == "__main__":
    initialize_database()
