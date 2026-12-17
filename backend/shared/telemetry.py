"""OpenTelemetry setup, and the helper slices use to add custom attributes.

Only bootstrap configures telemetry. Slices only ever call `set_attributes`.
"""

from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Span
from sqlalchemy import Engine
from starlette.concurrency import run_in_threadpool
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# Where the instrumentation records the caller's IP address, which is personal data:
# the current attribute name, then the names in the newer semantic conventions.
CLIENT_IP_ATTRIBUTES = ("net.peer.ip", "client.address", "network.peer.address")

# Matches every URL without /api/ in it. The browser already traces page loads.
NOT_THE_API = "^(?!.*/api/)"


def parse_headers(headers: str | None) -> dict[str, str]:
    """Parse the `k=v,k2=v2` format of OTEL_EXPORTER_OTLP_HEADERS.

    OpenTelemetry's own parser logs entries it can't read, which could log a key.
    """
    parsed: dict[str, str] = {}
    for entry in (headers or "").split(","):
        name, separator, value = entry.partition("=")
        if separator:
            parsed[name.strip()] = value.strip()
    return parsed


def configure_telemetry(
    *,
    service_name: str,
    app_env: str,
    app_version: str,
    otlp_endpoint: str | None,
    otlp_headers: str | None,
) -> TracerProvider:
    """Build the tracer provider. Without an endpoint, spans are created but sent nowhere."""
    provider = TracerProvider(
        resource=Resource.create(
            {
                "service.name": service_name,
                "service.version": app_version,
                "deployment.environment.name": app_env,
            }
        )
    )
    # An empty string counts as not set: .env.example lists the name with an empty value.
    if otlp_endpoint:
        exporter = OTLPSpanExporter(
            # Only the environment variable gets /v1/traces added automatically.
            endpoint=f"{otlp_endpoint}/v1/traces",
            headers=parse_headers(otlp_headers),
            # Seconds, retries included. FlushTelemetry makes each response wait for this, and
            # force_flush ignores its own timeout, so this is the only limit.
            timeout=2,
        )
        provider.add_span_processor(BatchSpanProcessor(exporter))
    return provider


def _redact_client_ip(span: Span, scope: dict[str, Any]) -> None:
    """Overwrite the caller's IP address. A span's attributes can't be removed, only replaced."""
    recorded = span.attributes if isinstance(span, ReadableSpan) else None
    for name in CLIENT_IP_ATTRIBUTES:
        if name in (recorded or {}):
            span.set_attribute(name, "redacted")


def instrument_app(app: FastAPI, provider: TracerProvider) -> None:
    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=provider,
        server_request_hook=_redact_client_ip,
        excluded_urls=NOT_THE_API,
    )


class FlushTelemetry:
    """Sends all waiting spans before each response ends.

    Lambda pauses the app as soon as a response is complete, so spans sent later would be lost
    or arrive minutes late. Wrap the finished app in this. With `app.add_middleware` it would
    run inside the tracing, before the request's own span has ended.
    """

    def __init__(self, app: ASGIApp, provider: TracerProvider) -> None:
        self.app = app
        self.provider = provider

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        held: list[Message] = []

        async def hold_back_the_end(message: Message) -> None:
            # The headers wait too: a 304 has no body, so it is complete once they are out.
            held.append(message)
            if message["type"] == "http.response.body" and message.get("more_body", False):
                await send_held()

        async def send_held() -> None:
            while held:
                await send(held.pop(0))

        try:
            await self.app(scope, receive, hold_back_the_end)
        finally:
            # After a crash too: FastAPI sends a 500, then raises the exception again.
            await run_in_threadpool(self.provider.force_flush)
            await send_held()


def instrument_engine(engine: Engine, provider: TracerProvider) -> None:
    SQLAlchemyInstrumentor().instrument(engine=engine, tracer_provider=provider)


def instrument_httpx(provider: TracerProvider) -> None:
    """Trace outgoing HTTP calls. This patches every httpx client in the process."""
    HTTPXClientInstrumentor().instrument(tracer_provider=provider)


def set_attributes(attrs: Mapping[str, str | bool | int | float]) -> None:
    """Add attributes to the current span, each name prefixed with `app.`.

    Never pass personal data: no names, no emails and no text that users typed.
    """
    span = trace.get_current_span()
    for name, value in attrs.items():
        span.set_attribute(f"app.{name}", value)
