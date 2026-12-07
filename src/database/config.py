"""
Database configuration loader using Pydantic Settings and environment variables.
Never hardcodes credentials in source code.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """PostgreSQL connection and security settings loaded from .env."""

    pg_host: str = "localhost"
    pg_port: int = 5433
    pg_database: str = "ecocircuit_ai"

    pg_admin_user: str = "postgres"
    pg_admin_password: str = ""

    pg_app_user: str = "ecocircuit_app"
    pg_app_password: str = ""

    pg_readonly_user: str = "ecocircuit_readonly"
    pg_readonly_password: str = ""

    sql_explorer_timeout_ms: int = 5000
    sql_explorer_max_rows: int = 500

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def get_dsn(self, role: str = "readonly") -> str:
        """Return SQLAlchemy psycopg3 connection URL for the requested role."""
        if role == "admin":
            user, pwd = self.pg_admin_user, self.pg_admin_password
        elif role == "app":
            user, pwd = self.pg_app_user, self.pg_app_password
        elif role == "readonly":
            user, pwd = self.pg_readonly_user, self.pg_readonly_password
        else:
            raise ValueError(f"Unknown database role: {role}")

        return f"postgresql+psycopg://{user}:{pwd}@{self.pg_host}:{self.pg_port}/{self.pg_database}"


@lru_cache(maxsize=1)
def get_settings() -> DatabaseSettings:
    return DatabaseSettings()
