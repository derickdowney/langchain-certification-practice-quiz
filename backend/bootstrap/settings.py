"""App settings, read from the environment and `backend/.env`.

This is the only module that reads settings. Everything else gets values passed in.
Real environment variables override `.env`, and a missing `.env` is fine: CI and
production have none.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    # extra="ignore": later tasks add lines to .env before code reads them.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    app_version: str = "dev"
    database_url: str
    test_database_url: str | None = None
    content_dir: Path = BACKEND_DIR.parent / "content"
    # The built frontend. Set only in the production image: in development, Vite serves it.
    frontend_dir: Path | None = None
    # Telemetry is sent only when the endpoint is set. These aren't copied into os.environ,
    # so bootstrap passes them to the exporter.
    otel_exporter_otlp_endpoint: str | None = None
    otel_exporter_otlp_headers: str | None = None
    otel_service_name: str = "langchain-quiz-api"
