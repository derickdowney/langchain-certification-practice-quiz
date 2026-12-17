# Conventions

This file says how code in this repo is organized, laid out, run and checked. Read it whenever a task touches code. Phase 1 and 2 tasks set most of it up, so until a task has run, the things it creates don't exist yet. If you change a convention, update this file in the same commit.

## Architecture: vertical slices

Organize code by **feature**, not by technical layer. Optimize for the fewest files an agent must read to make a change. These rules apply to the backend and the frontend alike. The planned slices are listed in [spec/architecture.md](spec/architecture.md).

1. **A feature is a folder.** Adding one means adding a new `features/` folder plus one registration line per host. Don't edit other slices.
2. **Handlers are pure.** No framework imports (HTTP, CLI, ORM sessions) in `handler.py`. Dependencies come in through the constructor.
3. **Adapters are thin.** They parse input, call the handler and format output. No business logic.
4. **Slices own their models.** Request, response and error types live in the slice. No global `dtos/`, `view_models/` or `presenters/`.
5. **Prefer duplication over coupling.** Two similar slices may repeat code. Extract to `shared/` only when there are 3 or more real users and the concept is truly shared.
6. **Keep `shared/` small.** Put core domain rules and invariants there (one source of truth), plus infrastructure every slice needs.
7. **Add interfaces only when there are 2+ implementations.** No speculative ABCs, ports or factories.
8. **Slices don't import each other.** If they need to, move the shared piece to `shared/` or let the host compose them.
9. **Make dependencies explicit.** Pass dependencies in. Reach for global/app state only inside adapters.
10. **Keep names predictable.** Every slice uses the same filenames, so paths can be guessed without searching.

### When a slice grows

If one slice gets large (a few hundred lines with real business rules), add internal structure *inside that slice only*, e.g. `domain.py` / `handler.py`, or `schema.py` for the file formats a slice reads (as in `import_questions`). Never add app-wide layers.

### Don't

- Add app-wide layers (`domain/`, `application/`, `interfaces/`, `infrastructure/`)
- Add controllers, presenters or mapping layers between handler and adapter
- Put DI containers or registries in place of plain constructor wiring

## Repository layout

```
backend/        Python API and CLI (a uv project)
frontend/       React app (an npm project)
content/        the question bank (placeholder questions until phase 8): questions/*.md, tags.txt,
                README.md (author guide), SECTIONS.md (from phase 8)
docs/           runbooks/ and postmortems/ (from phase 4)
plan/           the spec (spec/), the build plan and this file
infra/          Terraform for the AWS setup (from task 4L)
docker/         local Postgres setup, e.g. the script that creates the test database
.github/        CI workflows (from task 1I)
compose.yaml    local Postgres
Dockerfile      the production image: the built frontend and the API, from one server
.dockerignore   lists what the image build may see. A new root folder it needs must be let in here
Makefile        every command below
```

## Commands

Run `make` from the repo root. Run `uv` commands (`uv add`, `uv run`) in `backend/` and `npm` commands in `frontend/`. From the repo root they fail, or change the wrong project.

An agent's shell may keep the folder from one command to the next, so a `cd backend` can leave later `make` commands failing with "No rule to make target". Wrap one-off commands in parentheses, which runs them in a subshell: `(cd backend && uv run pytest)`.

The Makefile must work with GNU Make 3.81, the version macOS ships. Each recipe line runs in its own shell, so start every line that runs in a subfolder with `cd backend &&` or `cd frontend &&`. Don't use `.ONESHELL` or other features of newer versions: Make 3.81 ignores them without an error, and the recipe then runs in the wrong folder.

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
| `make e2e` | The end-to-end tests, in a real browser, with their own servers, ports and database. CI runs them too, as a separate job |
| `make check` | Everything else CI runs: lint, formatting, type checks (backend and frontend), tests, build and the content check. It runs the three targets below |
| `make check-backend` / `make check-frontend` / `make check-content` | One part of `make check` each. In CI, the backend and frontend run as separate jobs, and the content check is a step in the backend job |
| `make image` | Build the production image, `langchain-quiz:latest` |
| `make run-image` | Run that image on http://localhost:8080 with the development database. Like the dev servers, start it in the background. Stop it with `docker stop langchain-quiz-image` |
| `make fmt` | Fix formatting and lint problems automatically where possible |

`make check` needs Postgres running (`make db-up`), and it must pass before a task is done. A task that changes a page, or the API a page uses, must pass `make e2e` as well. If Docker isn't running, ask the owner to start Docker Desktop.

**Dev servers.** Start `make dev-backend` and `make dev-frontend` in the background, never in the foreground, because they don't exit on their own. Stop the ones you started when your check is done. Both start child processes, so afterwards check that ports 8000 and 5173 are free (`lsof -i :8000`). Stop only servers you started.

## Backend (`backend/`)

- Python 3.14, managed by uv. Add packages with `uv add <pkg>` (`uv add --dev <pkg>` for tools) and commit `uv.lock`.
- Pyrefly checks types (`uv run pyrefly check`), and `make check` runs it. Annotate the parameters and return type of every function outside tests. When a package ships no types, add its stubs package as a dev dependency, often named `types-<package>`. If no stubs exist, silence only that import, with a comment saying why.
- Imports are absolute from `backend/`, e.g. `from shared.result import Ok`. Every folder of Python code has an `__init__.py`. Without them, pytest can't tell the many `test_handler.py` files apart.
- Settings are read from the environment (and `backend/.env`) only in `bootstrap/settings.py`. Everything else gets the values passed in.
- Layout:

```
features/<verb_noun>/   one folder per user action
  handler.py            pure logic, plus the slice's own request/response/error types.
                        Its entry point is a class named after the slice (e.g. GetHealth, ImportQuestions)
                        that takes its dependencies in __init__. Steps that need no dependencies can be
                        plain functions (e.g. validate_content in import_questions)
  db.py                 if needed: the slice's queries, as plain functions that take a Session
  web.py                thin adapter: make_router(deps: AppDeps) -> APIRouter, plus the Pydantic
                        models for its HTTP request and response bodies
  cli.py                thin adapter: register(subparsers, deps: AppDeps)
  test_handler.py       tests live with the slice: unit tests, with fakes for the dependencies
  test_db.py            if db.py exists: tests against the test database
  test_web.py           if needed: tests of the web adapter itself (status codes, response bodies)
  test_cli.py           if needed: tests of the CLI adapter itself (exit codes, output)
shared/                 small kernel: core domain rules, persistence, telemetry, Result type
                        (result.py, db.py, models.py with every table, deps.py, telemetry.py, grading.py, ...)
hosts/                  app shells that only register slices, one line each:
                        web.py (create_app) and cli.py (build_parser)
bootstrap/              config and wiring: settings → dependencies → host.
                        settings.py; web.py (the `app` that uvicorn runs); cli.py (`python -m bootstrap.cli`)
```

- Handlers return `Ok(value)` or `Err(error)` (from `shared/result.py`) for outcomes they expect, such as a validation failure or something not found. Exceptions are only for bugs and outages. Adapters turn an `Err` into an HTTP status code or a CLI exit code.
- Every API route is under `/api`. The host adds the prefix, so a slice's router declares `/health`, not `/api/health`.
- Tables are SQLAlchemy 2.x models in `shared/models.py`. Every schema change is an Alembic migration in `backend/migrations/`: generate it, then read it and fix it. A test fails if the models and the migrations disagree.
- Tests use pytest, in random order: `make check` loads pytest-randomly (`pytest -p randomly`), so every test must pass on its own, without relying on another test running first. Each run prints its seed. To repeat a failing order, run `(cd backend && uv run pytest -p randomly --randomly-seed=<seed>)`. The `db_session` fixture (`backend/conftest.py`) gives each test a session on the test database. The database is rebuilt from the migrations once per run, and each test's changes are rolled back.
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
  shared/                  api.ts, telemetry.ts, grading.ts, question_bank/ (the bank, kept in IndexedDB), ui/ building blocks
```

- Data from the server goes through TanStack Query, and every call to the API goes through `shared/api.ts`.
- When one slice's screen must show another's, the host passes it in as a prop. `routes.tsx` does this with `TakeQuizPage`'s `renderResults`.
- Screens get the question bank only through `useQuestionBank()` in `shared/question_bank/`. `BANK_FORMAT` in its `bank.ts` and in `backend/features/get_question_bank/handler.py` always change together.
- The slice rules above apply here too: features don't import each other, and `shared/` stays small.
- Unit tests use Vitest and React Testing Library and sit next to the code they test. Playwright end-to-end tests go in `frontend/e2e/` (from task 3H).
- The site is unofficial. Every page shows the banner from [spec/disclaimer.md](spec/disclaimer.md) (from task 3I), and no text may suggest a connection with LangChain or the real exam.
- ESLint and Prettier. Styling is plain CSS for now, because the visual design is still an open question ([spec/scope.md](spec/scope.md)).

## Tests and content

- Unit tests never read `content/`: they build their own fixtures, such as a few questions in a string. The content will change from placeholders to real questions, and tests must not break when it does.
- End-to-end tests (`frontend/e2e/`, run with `make e2e`) never read `content/`. They use their own copy of the placeholder content in `frontend/e2e/content/`, imported with `import-questions --content-dir` into their own database, `quiz_e2e`. Real questions added in phase 8 therefore never change what they see, and they never touch the development database.
- The grading rule exists in both languages: `backend/shared/grading.py` and `frontend/src/shared/grading.ts`. Both are tested against `frontend/src/shared/grading-cases.json`, so a change to the rule starts with that file.

## Telemetry

- Backend requests, SQL queries and outgoing HTTP calls are traced automatically. So are page loads, clicks and fetch calls in the browser. Fetch calls to `/api` carry a `traceparent` header, so browser and backend spans join into one trace.
- Add custom attributes with the telemetry helper in `shared/`: `set_attributes` in the backend, and `recordAction` in the frontend, which records a user action as a span. Call `recordAction` in event handlers or effects, never while rendering. Every custom attribute name starts with `app.`, e.g. `app.quiz.mode`.
- In the frontend, `npm ls @opentelemetry/api` must show a single version. Install `@opentelemetry/*` packages at the versions `@honeycombio/opentelemetry-web` depends on, not the latest. A second, newer copy makes the app's tracing silently do nothing: no custom spans, and no `traceparent` header on calls to `/api` (task 1H explains).
- Telemetry never contains personal data: no names, no emails, no IP addresses and no text that users typed. The tracing library records each caller's IP address, so `instrument_app` overwrites it with `redacted`. A signed-in user appears only as `app.user.id`, an internal ID.
- A new user action isn't done until you can see it in Honeycomb with the attributes listed in [spec/observability.md](spec/observability.md). Check with the Honeycomb MCP tools if they're connected; otherwise ask the owner to look.

## Secrets

- Real keys go only in git-ignored places: `backend/.env`, `frontend/.env.local` and, for production, AWS Systems Manager Parameter Store. They never go in Terraform files or variables, because Terraform would save them in its state. The `.env.example` files list the variable names, with values left empty or set to local-only defaults.
- Never print, log or commit a key, or ask for one in the chat. When a command needs a key, read it from the env file inside the command.
- In production, the backend reads its secrets at startup from Parameter Store, under `/langchain-quiz/production/`. Each parameter has the name of its environment variable, e.g. `/langchain-quiz/production/DATABASE_URL`. Every other production setting is an environment variable of the Lambda function, set in Terraform. One of them, `PARAMETER_STORE_PATH`, turns the reading on. An environment variable wins over a parameter.
- Browser code may contain only write-only keys, such as the Honeycomb ingest key, because anything in the browser is public.

## Deploys

From task 4D on, every push to `main` deploys to production. The owner usually pushes later, so every commit must be safe to deploy as soon as it is pushed:
- A new setting that the backend needs in order to start must already be in Parameter Store before the push. Otherwise, give it a default that is safe in production. If your task adds such a setting, ask the owner to add the production value. Say in your report that the value must be there before the next push.
- The deploy runs migrations while the old code is still serving. Adding tables and columns is safe. To rename or drop one, stop the code from using it in one deploy, and change the schema in a later one.

## Commits

- Make one commit per task. The message is the task file's first heading without the `# ` and without `[you]`, e.g. `1D: FastAPI app and the health check slice`.
- The owner stages every change, so they can review it first. Agents never stage (`git add`, `git commit -a`, `git commit <paths>`). They list the files the task changed, wait until the owner has staged them, check `git diff --cached --name-status`, then run `git commit`. README steps 9 and 10 give the details.
- Never commit changes to `content/questions/langchain-academy.md`, which holds the owner's notes, unless your task finishes questions (phase 8). If it is staged in any other task, ask the owner before you commit.
