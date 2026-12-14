# 1I: Continuous integration on GitHub Actions

**Needs:** 1D, 1G
**Implements:** plan/spec/architecture.md (technology stack); groundwork for deploys (4D)
**Who:** agent, with one step for the owner

## Goal
Every push and pull request runs the same checks as `make check`, against a real Postgres, so a broken change is caught before it ships. CI calls the Makefile targets, so CI and local checks can never drift apart.

## Read first
- Completion notes of 1D and 1G
- The root `Makefile`, `backend/bootstrap/settings.py` and `frontend/.nvmrc`

## Steps
1. Create `.github/workflows/ci.yml`, triggered on `push` and `pull_request`, with two jobs:
   - **backend** on `ubuntu-latest`:
     - a `postgres:18` service container with `POSTGRES_USER=quiz`, `POSTGRES_PASSWORD=quiz` and `POSTGRES_DB=quiz_test`, port `5432:5432`, and a `pg_isready` health check
     - set up uv with `astral-sh/setup-uv` (with caching enabled)
     - run `make check-backend`
     - job environment: `APP_ENV=test`, plus `DATABASE_URL` and `TEST_DATABASE_URL`, both pointing at `postgresql+psycopg://quiz:quiz@localhost:5432/quiz_test`. Set no `OTEL_` variables, so telemetry stays off in CI.
   - **frontend** on `ubuntu-latest`:
     - set up Node with `actions/setup-node` (`node-version-file: frontend/.nvmrc`, `cache: npm`, `cache-dependency-path: frontend/package-lock.json`)
     - run `npm ci` in `frontend/`
     - run `make check-frontend`
2. Use the current major version of each action. `make check-backend` runs `uv run`, which syncs the environment itself. If CI needs an explicit sync step, use `uv sync --locked`, so that a stale `uv.lock` fails the build.
3. CI runs on the pushed commit, so this task commits before its last check. Do README steps 7–9 (completion notes, tick, commit) once `make check` passes locally. Then ask the owner whether to push `main` to `origin`, or whether they'll push it themselves. The `gh` CLI isn't installed, so the owner confirms the result in the repository's Actions tab. If a job fails, fix it and commit the fix as `1I: Fix CI`, then ask for another push.

## Out of scope
- The content check (2B adds it)
- Playwright (3H)
- Deploys (4D)

## Done when
- `make check` still passes locally.
- After the push, both CI jobs pass on GitHub, as confirmed by the owner.

## Completion notes
_Not started._
