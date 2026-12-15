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

# Where the instrumentation records the caller's IP address, which is personal data:
# the current attribute name, then the names in the newer semantic conventions.
CLIENT_IP_ATTRIBUTES = ("net.peer.ip", "client.address", "network.peer.address")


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
        app, tracer_provider=provider, server_request_hook=_redact_client_ip
    )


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
