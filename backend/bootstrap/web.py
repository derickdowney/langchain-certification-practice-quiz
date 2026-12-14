"""Wires settings into dependencies and the web host. Uvicorn runs `app`."""

from bootstrap.settings import Settings
from hosts.web import create_app
from shared.db import make_engine, make_session_factory
from shared.deps import AppDeps

settings = Settings()
deps = AppDeps(
    session_factory=make_session_factory(make_engine(settings.database_url)),
    app_env=settings.app_env,
    app_version=settings.app_version,
)
app = create_app(deps)
