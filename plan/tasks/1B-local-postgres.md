# 1B: Local Postgres, settings and database sessions

**Needs:** 1A
**Implements:** plan/spec/architecture.md (database; bootstrap)
**Who:** agent

## Goal
Run PostgreSQL locally in Docker Compose, read settings from the environment, and give the backend a way to open database sessions. There are two databases: `quiz` for running the app and `quiz_test` for tests.

## Read first
- Completion notes of 1A
- plan/CONVENTIONS.md: "Backend" and "Secrets"

## Steps
1. Create `compose.yaml` at the repo root with one service, `db`:
   - image `postgres:18`
   - environment `POSTGRES_USER=quiz`, `POSTGRES_PASSWORD=quiz` and `POSTGRES_DB=quiz`. These are local-only credentials, so they can be committed.
   - port `5432:5432`
   - a named volume `pgdata` mounted at `/var/lib/postgresql`. Postgres 18 images keep their data in a version-named folder under that path, not in `/var/lib/postgresql/data` as older images did.
   - a healthcheck running `pg_isready -h 127.0.0.1 -U quiz -d quiz` every 2 seconds. Keep the `-h`: on first start the image runs the init scripts on a temporary server that listens only on a Unix socket, so without `-h` the check can pass before `quiz_test` exists.
   - `./docker/postgres/init` mounted at `/docker-entrypoint-initdb.d`, containing `create-test-db.sql` with `CREATE DATABASE quiz_test OWNER quiz;`. Init scripts run only when the volume is empty, so if a volume already exists, use `make db-reset`.
2. Add Makefile targets:
   - `db-up`: `docker compose up -d --wait db`
   - `db-down`: `docker compose down`
   - `db-reset`: `docker compose down -v`, then `db-up`. Comment that it deletes all local data.
3. Add packages: `uv add pydantic-settings sqlalchemy "psycopg[binary]"`.
4. Create `backend/.env.example` (committed), then copy it to `backend/.env` (git-ignored):
   ```
   APP_ENV=development
   APP_VERSION=dev
   DATABASE_URL=postgresql+psycopg://quiz:quiz@localhost:5432/quiz
   TEST_DATABASE_URL=postgresql+psycopg://quiz:quiz@localhost:5432/quiz_test
   ```
5. Create `bootstrap/settings.py` with `class Settings(BaseSettings)`:
   - `app_env: Literal["development", "test", "production"] = "development"`
   - `app_version: str = "dev"`
   - `database_url: str` (required)
   - `test_database_url: str | None = None`
   - It reads `backend/.env`, found relative to this file so it works from any folder, and real environment variables override the file. A missing `.env` file is not an error, because CI and production have none.
   - Set `extra="ignore"` in its `SettingsConfigDict`. By default pydantic-settings rejects any line in `.env` that isn't a field, and later tasks add lines before code reads them (task 1E adds the `OTEL_` lines before 1F adds their fields).
6. Create `shared/db.py`:
   - `make_engine(url: str) -> Engine`, with `pool_pre_ping=True` and `connect_args={"connect_timeout": 3}`, so that a database that is down fails fast instead of hanging.
   - `make_session_factory(engine) -> sessionmaker[Session]`
   - No global engine. Bootstrap creates it and passes it in.
7. Write `shared/test_db.py`: connect to `Settings().test_database_url` with `make_engine` and check that `SELECT 1` returns 1. If `test_database_url` is not set, fail with a clear message rather than skipping. Database tests must always run.

## Out of scope
- Alembic, tables and the shared test fixture (1C, 2C)
- The web app (1D)

## Done when
- `make db-up` returns once Postgres is healthy, and `docker compose ps` shows `healthy`.
- `docker compose exec -T db psql -U quiz -d quiz_test -c 'select 1'` works, which shows the test database was created. (`-T` turns off the terminal that `exec` would otherwise ask for, which the agent's shell doesn't have.)
- `make check` passes, including the new database test.
- `git status` does not show `backend/.env`.

## Completion notes
- Versions locked: pydantic-settings 2.16.4, SQLAlchemy 2.1.10, psycopg 3.3.10 (binary). Docker Compose v5.5.1.
- The healthcheck also sets `timeout: 5s` and `retries: 30` (about a minute before `--wait` gives up).
- `db-reset` runs `docker compose down -v` and then `$(MAKE) db-up`. Checked: after a reset, `quiz_test` exists again.
- `Settings` finds `.env` through `ENV_FILE`, a path built from `bootstrap/settings.py`'s own location. Pyrefly accepts `Settings()` without arguments, so no ignore comment is needed.
- `shared/test_db.py` opens a session from `make_session_factory`, not just a raw connection, so both helpers are covered. It disposes of the engine at the end.
