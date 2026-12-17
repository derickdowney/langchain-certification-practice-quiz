"""App settings, read from the environment and `backend/.env`.

This is the only module that reads settings. Everything else gets values passed in.
Real environment variables override `.env`, and a missing `.env` is fine: CI and
production have none. In production, `PARAMETER_STORE_PATH` is set, and the secrets come
from AWS Systems Manager Parameter Store instead.
"""

import os
from pathlib import Path
from typing import Literal

from pydantic_settings import (
    BaseSettings,
    InitSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"


def read_parameters(path: str) -> dict[str, str]:
    """Read every parameter directly under `path`, e.g. `<path>/DATABASE_URL` as `database_url`."""
    # Imported here because it is slow to load, and only production needs it.
    import boto3

    pages = (
        boto3.client("ssm")
        .get_paginator("get_parameters_by_path")
        .paginate(Path=path, WithDecryption=True)
    )
    return {
        parameter["Name"].rpartition("/")[2].lower(): parameter["Value"]
        for page in pages
        for parameter in page["Parameters"]
    }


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

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Earlier sources win. If reading Parameter Store fails, the app must not start."""
        path = os.environ.get("PARAMETER_STORE_PATH")
        if not path:
            return init_settings, env_settings, dotenv_settings, file_secret_settings
        parameters = InitSettingsSource(settings_cls, init_kwargs=dict(read_parameters(path)))
        return init_settings, env_settings, parameters
