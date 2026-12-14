# Conventions

This file says how code in this repo is laid out, run and checked. Phase 1 and 2 tasks set it all up, so until a task has run, the things it creates don't exist yet. If you change a convention, update this file in the same commit.

## Repository layout

```
backend/        Python API and CLI (a uv project)
frontend/       React app (an npm project)
content/        the question bank: topics.yaml, questions/**/*.yaml, README.md (author guide), SECTIONS.md
docs/           runbooks/ and postmortems/ (from phase 4)
plan/           this plan
compose.yaml    local Postgres
Makefile        every command below
```

## Commands

Run these from the repo root.

| Command | What it does |
|---|---|
| `make db-up` / `make db-down` | Start or stop local Postgres (Docker) |
| `make db-reset` | Delete all local database data and start fresh |
| `make migrate` | Apply migrations to the development database |
| `make migration name="..."` | Generate a migration from model changes |
| `make dev-backend` | Run the API on http://localhost:8000, reloading on change |
| `make dev-frontend` | Run the app on http://localhost:5173, passing `/api` calls to the API |
| `make check-content` | Validate `content/` without a database |
| `make import-questions` | Validate `content/` and sync it into the development database |
| `make check` | Everything CI runs: lint, formatting, types, tests, build and the content check |
| `make fmt` | Fix formatting and lint problems automatically where possible |

`make check` needs Postgres running (`make db-up`), and it must pass before a task is done.

## Backend (`backend/`)

- Python 3.14, managed by uv. Add packages with `uv add <pkg>` (`uv add --dev <pkg>` for tools) and commit `uv.lock`.
- Imports are absolute from `backend/`, e.g. `from shared.result import Ok`. Every folder of Python code has an `__init__.py`. Without them, pytest can't tell the many `test_handler.py` files apart.
- Settings are read from the environment (and `backend/.env`) only in `bootstrap/settings.py`. Everything else gets the values passed in.
- Layout, following [VERTICAL-SLICE-ARCHITECTURE.md](../VERTICAL-SLICE-ARCHITECTURE.md):

```
features/<verb_noun>/
  handler.py         pure logic: a class named after the slice (e.g. GetHealth) that takes its dependencies in __init__
  db.py              if needed: the slice's queries, as plain functions that take a Session
  web.py             adapter: make_router(deps: AppDeps) -> APIRouter
  cli.py             adapter: register(subparsers, deps: AppDeps)
  test_handler.py    unit tests, with fakes for the dependencies
  test_db.py         if db.py exists: tests against the test database
shared/              result.py, db.py, models.py (every table), deps.py, telemetry.py, grading.py, ...
hosts/               web.py (create_app) and cli.py (build_parser): one registration line per slice
bootstrap/           settings.py; web.py (the `app` that uvicorn runs); cli.py (`python -m bootstrap.cli`)
```

- Handlers return `Ok(value)` or `Err(error)` (from `shared/result.py`) for outcomes they expect, such as a validation failure or something not found. Exceptions are only for bugs and outages. Adapters turn an `Err` into an HTTP status code or a CLI exit code.
- Every API route is under `/api`. The host adds the prefix, so a slice's router declares `/health`, not `/api/health`.
- Tables are SQLAlchemy 2.0 models in `shared/models.py`. Every schema change is an Alembic migration in `backend/migrations/`: generate it, then read it and fix it. A test fails if the models and the migrations disagree.
- Tests use pytest. The `db_session` fixture (`backend/conftest.py`) gives each test a session on the test database. The database is rebuilt from the migrations once per run, and each test's changes are rolled back.
- Ruff does linting and formatting. Its config is in `backend/pyproject.toml`.

## Frontend (`frontend/`)

- React + TypeScript, built with Vite. Node 26 and npm.
- Import from `src/` with the `@/` alias, e.g. `import { apiGet } from "@/shared/api"`.
- Layout:

```
src/
  main.tsx                 entry: starts telemetry, then renders the app
  app/                     App.tsx (providers) and routes.tsx (one line per page)
  features/<verb_noun>/    logic.ts: pure functions and types, with no React and no browser APIs
                           logic.test.ts
                           <Name>Page.tsx and other components, each with a *.test.tsx
  shared/                  api.ts, telemetry.ts, the question bank cache, ui/ building blocks
```

- Data from the server goes through TanStack Query, and every call to the API goes through `shared/api.ts`.
- The slice rules from the backend apply here too: features don't import each other, and `shared/` stays small.
- Unit tests use Vitest and React Testing Library and sit next to the code they test. Playwright end-to-end tests go in `frontend/e2e/` (from task 3H).
- ESLint and Prettier. Styling is plain CSS for now, because the visual design is still an open question (PLAN §7).

## Telemetry

- Backend requests, SQL queries and outgoing HTTP calls are traced automatically. So are page loads, clicks and fetch calls in the browser. Fetch calls to `/api` carry a `traceparent` header, so browser and backend spans join into one trace.
- Add custom attributes with the telemetry helper in `shared/`. Every custom attribute name starts with `app.`, e.g. `app.quiz.mode`.
- Telemetry never contains personal data: no names, no emails and no text that users typed. A signed-in user appears only as `app.user.id`, an internal ID.
- A new user action isn't done until you can see it in Honeycomb with the attributes PLAN §3.5 lists.

## Secrets

- Real keys go only in git-ignored places: `backend/.env`, `frontend/.env.local` and the host's secret store. The `.env.example` files list the variable names, with values left empty or set to local-only defaults.
- Never print, log or commit a key, or ask for one in the chat. When a command needs a key, read it from the env file inside the command.
- Browser code may contain only write-only keys, such as the Honeycomb ingest key, because anything in the browser is public.

## Commits

- Make one commit per task, with the message `<KEY>: <task title>`, e.g. `3B: Grading rule in backend and frontend`.
- Stage files by name. Never commit `quiz-Q&A.md`, which holds the owner's notes.
