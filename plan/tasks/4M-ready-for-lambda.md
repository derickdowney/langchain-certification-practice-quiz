# 4M: Make the backend work well on Lambda

**Needs:** 1F, 4B
**Implements:** plan/spec/architecture.md ("What this means for the app"), plan/spec/observability.md ("Telemetry setup")
**Who:** agent

## Goal
Lambda differs from a normal server in three ways that would hurt this app: it has no `.env` file, it pauses the app the moment a response has been sent, and its database may be asleep. After this task the backend reads its secrets from Parameter Store, sends its traces before each response ends, and waits long enough for Neon to wake up. Nothing changes in development.

## Read first
- Completion notes of 1B, 1F and 4B
- `backend/bootstrap/settings.py`, `backend/bootstrap/web.py`, `backend/shared/telemetry.py`, `backend/shared/db.py`, `Dockerfile`

## Steps
1. **Secrets.** `uv add boto3`. In `bootstrap/settings.py`:
   - Add `read_parameters(path: str) -> dict[str, str]`. It calls `get_parameters_by_path(Path=path, WithDecryption=True)` through boto3's paginator (one page holds only 10), and returns each value under its name without the path, in lower case: `/langchain-quiz/production/DATABASE_URL` becomes `database_url`. Import `boto3` inside the function, because it takes over 0.1 s to load and development never needs it.
   - Override `settings_customise_sources`. When the environment variable `PARAMETER_STORE_PATH` is set, the sources are the arguments, the environment, then `InitSettingsSource(settings_cls, init_kwargs=read_parameters(path))`. Otherwise they stay as they are now. Real environment variables still win, and names without a matching setting are ignored.
   - If reading fails, let the error stop the app. It must not start half-configured.
2. **Traces.** Lambda freezes the app once the response is complete, so spans still waiting to be sent are lost or arrive minutes later. In `shared/telemetry.py`, add an ASGI wrapper, `FlushTelemetry(app, provider)`:
   - For an HTTP request, it runs the app and holds back the end of the response: the last `http.response.body` message (the one without `more_body`), and also `http.response.start` if it hasn't been sent yet. A `304` has no body, so its response is complete as soon as the headers are out. Holding only the body would be too late.
   - Then, in a `finally`, it calls `provider.force_flush()` with `run_in_threadpool`, and sends what it held back. The `finally` matters: after a crash, FastAPI sends a `500` and raises the exception again, and those are the traces we need most.
   - Other kinds of requests (`lifespan`) pass straight through.

   It must wrap the finished app from outside. `app.add_middleware` would put it inside the tracing, and it would flush before the request's own span has ended.
3. In `bootstrap/web.py`, keep `app` as it is, because `fastapi dev` looks for it, and add `server = FlushTelemetry(app, tracer_provider)`. Change the Dockerfile's `CMD` to `bootstrap.web:server`.
4. Give `OTLPSpanExporter` `timeout=2` (seconds). `force_flush` ignores its own timeout argument, so this is the only limit. It covers the retries too. If Honeycomb is down, each API request takes at most 2 seconds longer instead of 10.
5. Trace only the API: pass `excluded_urls="^(?!.*/api/)"` to `FastAPIInstrumentor.instrument_app`. Files of the frontend would otherwise each make a trace, and wait for it to be sent. The browser already traces page loads (1H).
6. **Waking the database.** In `shared/db.py`, raise `connect_timeout` from 3 to 10 seconds, which is what Neon's own examples use. Neon says it wakes "within a few hundred milliseconds", but starting the app and connecting add to that. API Gateway gives up after 30 seconds. Keep `pool_pre_ping`: after a pause, Neon has usually closed the old connection.
7. Write the tests. None of them calls AWS or Honeycomb:
   - `bootstrap/test_settings.py`, with `read_parameters` replaced: a value comes from Parameter Store; an environment variable wins over it; without `PARAMETER_STORE_PATH` it isn't called. Test `read_parameters` itself with `botocore.stub.Stubber`, including a second page.
   - `shared/test_telemetry.py`, with a `BatchSpanProcessor` and an in-memory exporter, calling the wrapper directly with fake `receive` and `send` functions that record the order. For a `200`, a `304` and a crash, every span is exported before anything is sent, and the whole response still arrives. The fake `receive` must wait forever on its second call, as a real one does, or the test hangs.
   - A request for `/` makes no span, and one for `/api/health` does.
8. In plan/CONVENTIONS.md, under "Secrets", say where production settings come from: secrets in `/langchain-quiz/production/`, everything else as environment variables in Terraform.

## Out of scope
- Creating the parameters (4C) and the Lambda function (4L)
- Sending the browser's traces, which Lambda doesn't affect

## Done when
- `make check` passes.
- `make dev-backend` works as before, and its traces still arrive in Honeycomb.
- `make run-image` (4B) still works, now through `server`.
- With the backend started as `(cd backend && OTEL_EXPORTER_OTLP_ENDPOINT=http://10.255.255.1 uv run uvicorn bootstrap.web:server --port 8002)`, an address that never answers, `curl -s -w '%{time_total}\n' localhost:8002/api/health` takes about 2 seconds and still succeeds. Stop the server afterwards.

## Completion notes
- boto3 1.45.2. It makes the image bigger: 516 MB uncompressed and 116 MB compressed.
- `FlushTelemetry` holds back the headers until the first part of the body, and sends every part except the last straight away. A response that is streamed therefore still streams.
- Measured: with Honeycomb unreachable, `/api/health` took 2.1 s and still succeeded. With Honeycomb reachable, the first `/api/question-bank` request from the Mac took 0.26 s in all.
- Only URLs with `/api/` in them are traced, so a request for the frontend's files never shows up in Honeycomb. An alert on the API (4H) can't notice that those files are broken.
- With the database unreachable without refusing the connection, `/api/health` now takes up to 10 seconds to answer `503`, instead of 3.
- For 4L: the Lambda function needs `PARAMETER_STORE_PATH=/langchain-quiz/production`, and permission for `ssm:GetParametersByPath` on that path. boto3 takes its region from `AWS_DEFAULT_REGION`, not `AWS_REGION`. Lambda sets both by itself, but anywhere else it must be set by hand. If the parameters can't be read, the app doesn't start, and the log has the reason.
- For 4C: the parameters are `DATABASE_URL` (starting with `postgresql+psycopg://`) and `OTEL_EXPORTER_OTLP_HEADERS`. Upper or lower case doesn't matter, and unknown names are ignored.
