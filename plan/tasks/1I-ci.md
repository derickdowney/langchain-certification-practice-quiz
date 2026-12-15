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
     - run `uv sync --locked` in `backend/`. Without it, `uv run` would update a stale `uv.lock` and carry on. With it, the build fails instead
     - run `make check-backend`
     - job environment: `APP_ENV=test`, plus `DATABASE_URL` and `TEST_DATABASE_URL`, both pointing at `postgresql+psycopg://quiz:quiz@localhost:5432/quiz_test`. Set no `OTEL_` variables, so telemetry stays off in CI.
   - **frontend** on `ubuntu-latest`:
     - set up Node with `actions/setup-node` (`node-version-file: frontend/.nvmrc`, `cache: npm`, `cache-dependency-path: frontend/package-lock.json`)
     - run `npm ci` in `frontend/`
     - run `make check-frontend`
2. Use the current major version of each action, looked up rather than recalled: `git ls-remote --tags --refs https://github.com/actions/checkout` lists an action's tags, and the highest `vN` is its current major.
3. CI runs on the pushed commit, so this task commits before its last check. Do README steps 7–10 (completion notes, tick, hand the changes to the owner to stage, then commit what they staged) once `make check` passes locally. Then ask the owner whether to push `main` to `origin`, or whether they'll push it themselves. If you push, use `GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o BatchMode=yes" git push origin main`, so that a key or login that needs typing fails at once instead of waiting for input. If the push fails, ask the owner to push. The `gh` CLI isn't installed, so the owner confirms the result in the repository's Actions tab. If a job fails, fix it, ask the owner to stage the fix, commit it as `1I: Fix CI`, then ask for another push.

## Out of scope
- The content check (2B adds it)
- Playwright (3H)
- Deploys (4D)

## Done when
- `make check` still passes locally.
- After the push, both CI jobs pass on GitHub, as confirmed by the owner.

## Completion notes
- `.github/workflows/ci.yml` has two jobs, `backend` and `frontend`, with read-only access to the repository.
- Actions: `actions/checkout@v7`, `actions/setup-node@v7` and `astral-sh/setup-uv@v10.4.2`. `setup-uv` is pinned to an exact release because it has had no major-version tags since v8: its highest `vN` tag is the old `v7`, so step 2's rule doesn't work for it. Check for exact tags too when adding an action.
- The Postgres health check uses `-h 127.0.0.1`, for the same reason as in `compose.yaml` (1B).
- Before the push, both jobs' commands passed in clean Linux containers, with only the files git tracks and no `.env` files. The actions themselves and the service container run only on GitHub.
