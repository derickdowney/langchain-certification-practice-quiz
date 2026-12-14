"""App settings, read from the environment and `backend/.env`.

This is the only module that reads settings. Everything else gets values passed in.
Real environment variables override `.env`, and a missing `.env` is fine: CI and
production have none.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # extra="ignore": later tasks add lines to .env before code reads them.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    app_version: str = "dev"
    database_url: str
    test_database_url: str | None = None
