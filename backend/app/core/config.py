"""
Personal Finance Management System (PFMS)
Application settings

Purpose:
    Defines the settings the application needs and reads them from the .env
    file in the project root. This is the only module that reads .env, so
    every other module imports its settings from here.

Notes:
    Values are converted to their proper types (for example, the port is a
    number) and checked when the settings are loaded, so a missing or invalid
    setting stops the application at start-up with a clear message.

Security:
    Passwords are held as secret values and are never printed or logged.
"""

# Standard library imports
from functools import lru_cache
from pathlib import Path

# Third-party imports
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# The .env file is in the project root: core -> app -> backend -> project root.
ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Application and database settings, loaded from the .env file."""

    # Keys in .env that are not declared here (logging, defaults, ...) are ignored.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore"
    )

    # Application details and the frontend address allowed by CORS.
    app_name: str
    app_version: str
    cors_origins: str

    # PostgreSQL connection: where the server is, the two databases, and the
    # schema that holds the tables.
    db_host: str
    db_port: int = Field(ge=1, le=65535)
    db_name: str
    db_test_name: str
    db_schema: str

    # Runtime role used by the API.
    db_user: str
    db_password: SecretStr

    # Owner role used by Alembic migrations.
    pfms_admin_name: str
    pfms_admin_password: SecretStr


@lru_cache
def get_settings() -> Settings:
    """Return the settings, created once and reused on every later call."""
    return Settings()  # pyright: ignore[reportCallIssue]
