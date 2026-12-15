# 1F: Backend tracing to Honeycomb

**Needs:** 1D, 1E
**Implements:** plan/spec/observability.md
**Who:** agent

## Goal
Every API request produces a trace in Honeycomb, with its database queries as child spans. Slices also get one small helper for adding custom attributes. From here on, every backend slice is traced as it is built, instead of having tracing added later.

## Read first
- Completion notes of 1D and 1E
- `backend/bootstrap/web.py`, `backend/features/get_health/web.py`
- Optional reference: the `honeycomb:otel-instrumentation` skill

## Steps
1. Add packages: `uv add opentelemetry-sdk opentelemetry-exporter-otlp-proto-http opentelemetry-instrumentation-fastapi opentelemetry-instrumentation-sqlalchemy opentelemetry-instrumentation-httpx greenlet`. The SQLAlchemy instrumentation imports SQLAlchemy's asyncio module, which needs `greenlet`, and SQLAlchemy 2.1 no longer installs it. Without it, instrumenting fails with an `ImportError` that names `greenlet`.
2. Add these fields to `Settings`:
   - `otel_exporter_otlp_endpoint: str | None = None`
   - `otel_exporter_otlp_headers: str | None = None`
   - `otel_service_name: str = "langchain-quiz-api"`

   Settings reads `backend/.env` without copying it into `os.environ`, so the exporter can't find these values on its own. Pass them in explicitly (step 3).
3. Create `shared/telemetry.py`:
   - `configure_telemetry(*, service_name, app_env, app_version, otlp_endpoint, otlp_headers) -> TracerProvider`:
     - Builds a `Resource` with `service.name`, `service.version` (= `APP_VERSION`) and `deployment.environment.name` (= `APP_ENV`).
     - If `otlp_endpoint` is set, it adds a `BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{otlp_endpoint}/v1/traces", headers=...))`. The headers are parsed from the `k=v,k2=v2` format. When you pass the endpoint explicitly, you must add `/v1/traces` yourself; only the environment variable adds it for you.
     - If `otlp_endpoint` is not set (tests, CI), it adds no exporter: spans are created but sent nowhere. An empty string counts as not set, because `.env.example` lists `OTEL_EXPORTER_OTLP_ENDPOINT=` with an empty value, so test `if otlp_endpoint:`, not `is not None`.
     - It returns the provider. Bootstrap makes it the global provider.
   - `instrument_app(app, provider)`, `instrument_engine(engine, provider)` and `instrument_httpx(provider)`, wrapping `FastAPIInstrumentor.instrument_app`, `SQLAlchemyInstrumentor().instrument(engine=...)` and `HTTPXClientInstrumentor().instrument()`, each passed `tracer_provider=provider`. httpx is for later outgoing calls, such as to WorkOS.
   - FastAPI now has its own OpenTelemetry support as well. Use `FastAPIInstrumentor` anyway: FastAPI detects it and turns its own tracing off, so no span is recorded twice. Don't switch to FastAPI's own tracing. It runs each endpoint inside a child `fastapi.endpoint` span, so `set_attributes` would land on that span instead of the request's server span, and step 6's test would fail.
   - `set_attributes(attrs: Mapping[str, str | bool | int | float]) -> None`. It adds each attribute to the current span with an `app.` prefix, so `set_attributes({"health.database_ok": True})` sets `app.health.database_ok`. The docstring says never to pass personal data.
4. Wire it up in `bootstrap/web.py`: configure telemetry first, set the global tracer provider, then instrument the engine, httpx and the app. Telemetry setup lives only in bootstrap; slices only ever call `set_attributes`.
5. In `features/get_health/web.py`, call `set_attributes({"health.database_ok": report.database_ok})`. This is the first example of a custom attribute.
6. Write `shared/test_telemetry.py`. Use a `TracerProvider` with an `InMemorySpanExporter` and a `SimpleSpanProcessor`, passed in explicitly rather than set globally, because the global provider can only be set once per process. Instrument a `create_app(...)` app and a fresh engine on the test database URL, then call `GET /api/health` through `TestClient`. Don't instrument the shared `db_engine`: `SQLAlchemyInstrumentor` is a process-wide singleton, so its listeners would stay on for every later test. Call its `uninstrument()` when the test ends. Don't call `instrument_httpx` here either, because it also patches every client in the process. Check that:
   - there is a server span for `GET /api/health`
   - there is a span with `db.system` = `postgresql` (newer instrumentation versions name the attribute `db.system.name`; accept either)
   - the server span has `app.health.database_ok` = `True`

## Out of scope
- Browser tracing (1H)
- Custom quiz spans (3G)
- Boards, SLOs and alerts (phases 4 and 7)

## Done when
- `make check` passes, including the telemetry test.
- With `make dev-backend` running, `curl localhost:8000/api/health` creates a trace in Honeycomb's `development` environment, in the `langchain-quiz-api` dataset. The trace has the `GET /api/health` span, a child `SELECT` span, and `app.health.database_ok = true`. Use the `honeycomb:verify-recent-trace` skill if Honeycomb is connected; otherwise ask the owner to check in the Honeycomb UI.
- With telemetry switched off, the app still starts and serves requests. Don't edit `backend/.env` to test this, because it holds the owner's key. Override the value instead, since real environment variables win over the file. Stop the server from the previous check so that port 8000 is free, start `OTEL_EXPORTER_OTLP_ENDPOINT= make dev-backend` in the background, and check that `curl -s localhost:8000/api/health` returns the "ok" body. Then stop this server too.

## Completion notes
- Versions locked: OpenTelemetry SDK and OTLP exporter 1.46.1, instrumentation packages 0.67b1, greenlet 3.5.6.
- The owner saw the trace in Honeycomb (`development`, dataset `langchain-quiz-api`) with the `SELECT quiz` child span and `app.health.database_ok = true`. With `OTEL_EXPORTER_OTLP_ENDPOINT=` the app still starts and serves requests.
- Added at the owner's request: caller IP addresses are never sent. The instrumentation records them on the server span, and a span's attributes can't be removed, so a request hook in `instrument_app` overwrites them with `redacted`. It covers the current name (`net.peer.ip`) and the newer ones (`client.address`, `network.peer.address`). `shared/test_telemetry.py` fails if an IP reaches any span. plan/CONVENTIONS.md now lists IP addresses as personal data. Traces sent before this change hold only localhost addresses.
- `parse_headers` is our own small parser, because OpenTelemetry's logs entries it can't read, which could log a key.
- A trace also has a `connect` span (SQLAlchemy) and `http send` spans (ASGI). These are normal.
- This version still uses the older attribute names, e.g. `http.status_code`, `http.route`, `db.system` and `db.statement`. Use these in Honeycomb queries and alerts (4H, 7A).
- `http.url` and `http.target` can include the query string, so never put personal data or secrets in one. 6B must handle this for the sign-in callback, whose URL carries a one-time code.
