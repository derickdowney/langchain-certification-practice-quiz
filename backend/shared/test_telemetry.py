import asyncio
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    SimpleSpanProcessor,
    SpanExportResult,
)
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import SpanKind
from sqlalchemy import Engine
from starlette.types import Message, Receive, Scope, Send

from hosts.web import create_app
from shared.db import make_engine, make_session_factory
from shared.deps import AppDeps
from shared.telemetry import FlushTelemetry, instrument_app, instrument_engine, parse_headers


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


class RecordingExporter(InMemorySpanExporter):
    """Notes each export in `events`, next to the messages the fake `send` gets."""

    def __init__(self, events: list[str]) -> None:
        super().__init__()
        self.events = events

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        self.events.extend(f"exported {span.name}" for span in spans)
        return super().export(spans)


@pytest.mark.parametrize(
    ("path", "status", "body"),
    [("/api/ok", 200, b"hello"), ("/api/unchanged", 304, b""), ("/api/crash", 500, None)],
)
def test_spans_are_sent_before_the_response(path: str, status: int, body: bytes | None) -> None:
    app = FastAPI()

    @app.get("/api/ok")
    def ok() -> Response:
        return Response("hello")

    @app.get("/api/unchanged")
    def unchanged() -> Response:
        return Response(status_code=304)

    @app.get("/api/crash")
    def crash() -> Response:
        raise RuntimeError("crashed on purpose")

    events: list[str] = []
    messages: list[Message] = []
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(RecordingExporter(events)))
    instrument_app(app, provider)

    requests: list[Message] = [{"type": "http.request", "body": b"", "more_body": False}]

    async def receive() -> Message:
        if requests:
            return requests.pop()
        # Like a real server: the next message comes only when the client goes away.
        await asyncio.Event().wait()
        raise AssertionError("unreachable")

    async def send(message: Message) -> None:
        events.append("sent")
        messages.append(message)

    scope: Scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"test")],
        "client": ("203.0.113.7", 50000),
        "server": ("test", 80),
    }
    request = FlushTelemetry(app, provider)(scope, receive, send)
    if path == "/api/crash":
        with pytest.raises(RuntimeError, match="crashed on purpose"):
            asyncio.run(request)
    else:
        asyncio.run(request)

    first_sent = events.index("sent")
    assert f"exported GET {path}" in events[:first_sent]
    assert set(events[first_sent:]) == {"sent"}

    assert messages[0]["type"] == "http.response.start"
    assert messages[0]["status"] == status
    assert messages[-1].get("more_body", False) is False
    if body is not None:
        assert b"".join(m["body"] for m in messages[1:]) == body
    provider.shutdown()


def test_a_streamed_response_is_not_held_back_until_its_end() -> None:
    sent_while_running: list[int] = []
    messages: list[Message] = []

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"a", "more_body": True})
        sent_while_running.append(len(messages))
        await send({"type": "http.response.body", "body": b"b"})
        sent_while_running.append(len(messages))

    async def receive() -> Message:
        raise AssertionError("not used")

    async def send(message: Message) -> None:
        messages.append(message)

    asyncio.run(FlushTelemetry(app, TracerProvider())({"type": "http"}, receive, send))
    assert sent_while_running == [2, 2]
    assert [m.get("body") for m in messages] == [None, b"a", b"b"]


def test_only_the_api_is_traced() -> None:
    app = FastAPI()

    @app.get("/")
    def page() -> str:
        return "page"

    @app.get("/api/health")
    def health() -> str:
        return "ok"

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    instrument_app(app, provider)

    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert exporter.get_finished_spans() == ()
        assert client.get("/api/health").status_code == 200
    assert "GET /api/health" in [span.name for span in exporter.get_finished_spans()]
