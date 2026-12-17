"""Wires settings into telemetry, dependencies and the web host.

`fastapi dev` runs `app`. The production image runs `server`, which is the same app but sends
its traces before each response ends.
"""

from opentelemetry import trace

from bootstrap.settings import Settings
from hosts.web import create_app
from shared.db import make_engine, make_session_factory
from shared.deps import AppDeps
from shared.telemetry import (
    FlushTelemetry,
    configure_telemetry,
    instrument_app,
    instrument_engine,
    instrument_httpx,
)

settings = Settings()

tracer_provider = configure_telemetry(
    service_name=settings.otel_service_name,
    app_env=settings.app_env,
    app_version=settings.app_version,
    otlp_endpoint=settings.otel_exporter_otlp_endpoint,
    otlp_headers=settings.otel_exporter_otlp_headers,
)
trace.set_tracer_provider(tracer_provider)

engine = make_engine(settings.database_url)
instrument_engine(engine, tracer_provider)
instrument_httpx(tracer_provider)

deps = AppDeps(
    session_factory=make_session_factory(engine),
    app_env=settings.app_env,
    app_version=settings.app_version,
    content_dir=settings.content_dir,
)
app = create_app(deps, frontend_dir=settings.frontend_dir)
instrument_app(app, tracer_provider)
server = FlushTelemetry(app, tracer_provider)
