"""
Database configuration loader using Pydantic Settings, environment variables,
and optional Streamlit Cloud secrets (st.secrets).
Supports both local Docker PostgreSQL (role-separated) and cloud PostgreSQL
via DATABASE_URL (Neon, Supabase, Render).
"""
from functools import lru_cache
import os
import re
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


def _load_streamlit_secrets() -> None:
    """Populate missing env vars from Streamlit Cloud st.secrets if available."""
    try:
        import streamlit as st
        if hasattr(st, "secrets"):
            for key in (
                "DATABASE_URL",
                "PG_HOST",
                "PG_PORT",
                "PG_DATABASE",
                "PG_ADMIN_USER",
                "PG_ADMIN_PASSWORD",
                "PG_APP_USER",
                "PG_APP_PASSWORD",
                "PG_READONLY_USER",
                "PG_READONLY_PASSWORD",
                "PG_SSLMODE",
            ):
                if key in st.secrets and key not in os.environ:
                    os.environ[key] = str(st.secrets[key])
    except Exception:
        pass


class DatabaseSettings(BaseSettings):
    """PostgreSQL connection and security settings loaded from .env / environment."""

    database_url: Optional[str] = None
    pg_host: str = "localhost"
    pg_port: int = 5433
    pg_database: str = "ecocircuit_ai"
    pg_sslmode: str = "prefer"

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

    def _normalize_url(self, url: str) -> str:
        cleaned = url.strip().strip('"').strip("'")
        # Handle accidental copy-paste of Neon's `psql 'postgresql://...'` CLI snippet
        m = re.search(r"(postgres(?:ql)?(?:\+\w+)?://[^\s'\"]+)", cleaned)
        if m:
            cleaned = m.group(1)
        if cleaned.startswith("postgres://"):
            cleaned = "postgresql+psycopg://" + cleaned[len("postgres://"):]
        elif cleaned.startswith("postgresql://"):
            cleaned = "postgresql+psycopg://" + cleaned[len("postgresql://"):]
        return cleaned

    def get_dsn(self, role: str = "readonly") -> str:
        """Return SQLAlchemy psycopg3 connection URL for the requested role."""
        # Cloud priority: if DATABASE_URL is explicitly set, always use it
        if self.database_url:
            return self._normalize_url(self.database_url)

        if role == "admin":
            user, pwd = self.pg_admin_user, self.pg_admin_password
        elif role == "app":
            user, pwd = self.pg_app_user, self.pg_app_password
        elif role == "readonly":
            user, pwd = self.pg_readonly_user, self.pg_readonly_password
        else:
            raise ValueError(f"Unknown database role: {role}")

        return (
            f"postgresql+psycopg://{user}:{pwd}@{self.pg_host}:{self.pg_port}"
            f"/{self.pg_database}?sslmode={self.pg_sslmode}"
        )


@lru_cache(maxsize=1)
def get_settings() -> DatabaseSettings:
    _load_streamlit_secrets()
    return DatabaseSettings()
