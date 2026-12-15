# Architecture

## Database: PostgreSQL
- It stores:
  - the question bank: topics, questions and revisions
  - users, identified by their WorkOS user ID
  - attempts and the answers within them
  - flags
- Why PostgreSQL:
  - The data is relational: user → attempts → answers → question revisions.
  - JSONB columns suit question choices and the answers users select.
  - SQLAlchemy and OpenTelemetry both support it well.
  - Cheap managed hosting is widely available.
- Code accesses it through SQLAlchemy 2.x. Schema changes use Alembic migrations.
- In local development, Postgres runs in Docker Compose.

## Code organization: vertical slices
All code follows the vertical-slice rules in [plan/CONVENTIONS.md](../CONVENTIONS.md#architecture-vertical-slices): code is organized by feature, not by technical layer.

```
backend/
  features/                   # one folder per user action
    get_health/               # report whether the API can reach the database (the template for every slice)
    get_question_bank/        # serve the published bank and its version
    import_questions/         # check the YAML in content/ and sync it to the database (CLI)
    submit_attempt/           # grade and save a signed-in user's attempt
    list_attempts/            # a user's attempt history
    get_attempt/              # one attempt, with every question and answer
    import_local_history/     # move attempts stored in the browser into an account
    flag_question/            # flag or unflag a question
    list_flagged_questions/
    sign_in/                  # send the user to WorkOS AuthKit
    complete_sign_in/         # handle the WorkOS callback and start a session
    sign_out/
    get_current_user/
  shared/                     # database models and session, grading rules, telemetry, session check, fault injection, Result type
  hosts/                      # FastAPI web app and CLI; they only register slices
  bootstrap/                  # settings from the environment → dependencies → host
frontend/src/
  features/                   # the same idea: one folder per user action
    configure_quiz/           # pick Exam or Practice Mode; for Practice: topics, order, length, "flagged/missed only"
    take_quiz/
    review_results/
    view_history/
    sign_in/
  shared/                     # question bank cache (IndexedDB), API client, telemetry, UI building blocks
  app/                        # router and providers; they only register features
content/                      # the question bank: topics.yaml (the course outline), tags.yaml (the approved tags) and questions/ (YAML)
docs/
  runbooks/                   # one per alert that can page
  postmortems/                # one per incident or game day
```

- Each backend slice contains at least three files (the full list is in [plan/CONVENTIONS.md](../CONVENTIONS.md#backend-backend)):
  - `handler.py`: pure logic
  - a thin adapter: `web.py` or `cli.py`
  - `test_handler.py`
- The slice list above is a starting point. To add a feature, add a folder and one registration line.
- Grading rules are a core domain rule, so they live in one place: `backend/shared/`. The frontend repeats the same small rule so it can give instant feedback, but the backend's result is the one that is saved.

## Technology stack

| Area | Choice |
|---|---|
| Frontend | React + TypeScript, built with Vite |
| Routing / server data | React Router, TanStack Query |
| Browser storage | IndexedDB (through the `idb` library) |
| Markdown and code display | react-markdown with syntax highlighting |
| Backend | Python 3.14, FastAPI, Pydantic v2 |
| Python tooling | uv (packages), Ruff (lint and format), Pyrefly (type checks), pytest |
| Database | PostgreSQL, SQLAlchemy 2.x, Alembic |
| Question content | YAML files, validated with Pydantic |
| Authentication | WorkOS AuthKit with the WorkOS Python SDK |
| Observability | OpenTelemetry → Honeycomb (OTLP) |
| On-call and incidents | PagerDuty, paged by Honeycomb triggers and SLO burn alerts |
| Study coach (future) | LangChain deep agents (managed deep agents, `mda` CLI) on LangSmith |
| Frontend tests | Vitest + React Testing Library; Playwright for end-to-end tests |
| Local development | Docker Compose (Postgres) |
| Hosting | Not decided yet |
