from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind
from sqlalchemy import Engine

from hosts.web import create_app
from shared.db import make_engine, make_session_factory
from shared.deps import AppDeps
from shared.telemetry import instrument_app, instrument_engine, parse_headers


@pytest.fixture
def traced_engine(db_engine: Engine) -> Iterator[tuple[Engine, TracerProvider]]:
    # A fresh engine, not db_engine: the instrumentor is a process-wide singleton, so its
    # listeners would stay on for later tests.
    provider = TracerProvider()
    engine = make_engine(db_engine.url.render_as_string(hide_password=False))
    instrument_engine(engine, provider)
    yield engine, provider
    SQLAlchemyInstrumentor().uninstrument()
    engine.dispose()


def test_health_request_is_traced(traced_engine: tuple[Engine, TracerProvider]) -> None:
    engine, provider = traced_engine
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    app = create_app(
        AppDeps(
            session_factory=make_session_factory(engine),
            app_env="test",
            app_version="test",
            content_dir=Path("unused"),
        )
    )
    instrument_app(app, provider)

    with TestClient(app, client=("203.0.113.7", 50000)) as client:
        assert client.get("/api/health").status_code == 200

    spans = exporter.get_finished_spans()
    [server] = [s for s in spans if s.kind is SpanKind.SERVER]
    assert server.name == "GET /api/health"
    assert (server.attributes or {}).get("app.health.database_ok") is True

    # The caller's IP address is personal data, so no span may contain it.
    assert all("203.0.113.7" not in str(dict(s.attributes or {})) for s in spans)

    [query] = [s for s in spans if s.name.startswith("SELECT")]
    attributes = query.attributes or {}
    assert attributes.get("db.system.name", attributes.get("db.system")) == "postgresql"
    assert query.parent is not None
    assert query.parent == server.context


def test_parse_headers() -> None:
    assert parse_headers("a=1, b=x=y") == {"a": "1", "b": "x=y"}
    assert parse_headers("") == {}
    assert parse_headers(None) == {}
