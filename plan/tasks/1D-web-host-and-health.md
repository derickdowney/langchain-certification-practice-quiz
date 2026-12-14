# 1D: FastAPI app and the health check slice

**Needs:** 1C
**Implements:** plan/spec/architecture.md; groundwork for plan/spec/on-call.md
**Who:** agent

## Goal
Start the FastAPI app with the wiring pattern every later slice follows: settings, then dependencies, then the host, then slices. Add the first slice, `GET /api/health`, which reports whether the API can reach the database. Later tasks copy this slice as their template. Later still, uptime checks and alerts will use the endpoint.

## Read first
- Completion notes of 1C
- plan/CONVENTIONS.md: "Architecture: vertical slices" and "Backend"

## Steps
1. `uv add "fastapi[standard]"`.
2. Create `shared/deps.py`:
   ```python
   @dataclass(frozen=True)
   class AppDeps:
       session_factory: sessionmaker[Session]
       app_env: str
       app_version: str
   ```
   Later tasks add fields here when several slices need them.
3. Create the slice `features/get_health/`:
   - `handler.py`: a frozen dataclass `HealthReport(database_ok: bool)`, and `class GetHealth` whose `__init__(self, ping_database: Callable[[], bool])` stores the function and whose `__call__(self) -> HealthReport` uses it. No SQLAlchemy or FastAPI imports in this file. It returns the report itself, not a `Result`, because an unreachable database is a normal report here, not a failed action. Slices whose action can fail with an expected error, such as `import_questions`, return a `Result`.
   - `db.py`: `def ping(session: Session) -> bool`. It runs `SELECT 1` and returns `False` on `SQLAlchemyError`.
   - `web.py`: `def make_router(deps: AppDeps) -> APIRouter`, with `GET /health`. Inside a `with deps.session_factory() as session:` block it builds `GetHealth(lambda: ping(session))` and calls it. It returns `200 {"status": "ok", "database": "ok"}`, or `503 {"status": "degraded", "database": "unreachable"}`. Define the response as a Pydantic model in `web.py`. Use a plain `def` endpoint (sync SQLAlchemy).
   - `test_handler.py`: a fake ping that returns `True` or `False` gives the matching report.
   - `test_db.py`: `ping(db_session)` returns `True`.
4. Create `hosts/web.py` with `def create_app(deps: AppDeps) -> FastAPI`. It creates the app and registers each slice with one line, e.g. `app.include_router(get_health_web.make_router(deps), prefix="/api")`. It does nothing else.
5. Create `bootstrap/web.py`. It reads `Settings()`, builds the engine and session factory with `shared/db.py`, builds `AppDeps`, and sets a module-level `app = create_app(deps)`.
6. Write `hosts/test_web.py`: use FastAPI's `TestClient` on `create_app`, with an `AppDeps` whose session factory is built on the `db_engine` fixture. `GET /api/health` returns 200 with the "ok" body.
7. Add a Makefile target `dev-backend`: `cd backend && uv run fastapi dev bootstrap/web.py --port 8000`.

## Out of scope
- Tracing (1F)
- The frontend (1G)
- Sign-in (phase 6)

## Done when
- `make check` passes.
- With `make dev-backend` running in the background, `curl -s localhost:8000/api/health` prints `{"status":"ok","database":"ok"}`.
- After `make db-down`, the same request returns 503 with `"database":"unreachable"` within about 5 seconds. Run `make db-up` again afterwards, and stop the dev server you started.

## Completion notes
- Versions locked: FastAPI 0.168.1, Starlette 1.10.0, Uvicorn 0.57.0, httpx 0.29.0 (from `fastapi[standard]`). It also brings the `anyio` pytest plugin, which pytest now lists.
- `web.py` declares the 503 response in the route's `responses`, so the OpenAPI docs show it. The `status` field is `Literal["ok", "degraded"]` and `database` is `Literal["ok", "unreachable"]`.
- `create_app` sets the FastAPI `title` and uses `deps.app_version` as `version`.
- `hosts/test_web.py` builds `AppDeps(app_env="test", app_version="test")` on the `db_engine` fixture. Later slices can copy this test.
- Checked by hand: with Postgres stopped, `/api/health` returned 503 in about 0.03s, because the connection is refused at once, and returned 200 again after `make db-up`. Port 8000 was free after the dev server stopped.
