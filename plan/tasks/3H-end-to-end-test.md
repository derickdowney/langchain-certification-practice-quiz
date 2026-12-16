# 3H: End-to-end test of the skeleton

**Needs:** 1I, 3F, 3I, 3J
**Implements:** plan/spec/architecture.md (technology stack), plan/spec/question-bank.md ("Placeholder questions"), plan/spec/disclaimer.md
**Who:** agent, with one step for the owner

## Goal
One command takes a real browser through the whole app: the disclaimer, the quiz and the results, with the real API and a real database. CI runs it on every push. It covers what unit tests can't, such as IndexedDB, the `304` and the Escape key.

## Read first
- Completion notes of 1B, 1I, 2D, 3A, 3C, 3E, 3F, 3I and 3J. This file was written before 3A, 3C, 3E and 3F were done. Where a name or a text here differs from their notes, use theirs.
- `Makefile`, `compose.yaml`, `docker/postgres/init/create-test-db.sql`, `.github/workflows/ci.yml`
- `frontend/vite.config.ts`, `frontend/tsconfig.node.json`
- plan/CONVENTIONS.md: "Commands" and "Tests and content"

## How it runs
`make e2e` creates an empty database, then runs Playwright. Playwright starts both servers, waits for them, runs the tests and stops the servers. The tests use their own ports, database and content, so they can run while the dev servers are up.

| | Development | End-to-end tests |
|---|---|---|
| API | port 8000 | port 8001 |
| App | port 5173, dev server | port 4173, the production build (`vite preview`) |
| Database | `quiz` | `quiz_e2e` |
| Content | `content/` | `frontend/e2e/content/` |
| Telemetry | sent if there is a key | always off |

## Steps
1. Run `npm install -D @playwright/test`.
2. Copy `content/topics.yaml`, `content/tags.yaml` and `content/questions/` (without `.gitkeep`) into `frontend/e2e/content/`. Change the comments at the top of the first two: this copy belongs to the end-to-end tests, and phase 8 doesn't remove it.
3. Create the database in two ways:
   - Add `CREATE DATABASE quiz_e2e OWNER quiz;` to `docker/postgres/init/create-test-db.sql`, and name it in the comment in `compose.yaml`. This only runs on an empty volume.
   - `make e2e` drops and creates it on every run, so it also works on an existing volume, and each run starts clean.
4. In `vite.config.ts`:
   - The proxy's target becomes `process.env.API_URL ?? "http://127.0.0.1:8000"`. `vite preview` uses the same proxy.
   - Add `include: ["src/**/*.test.{ts,tsx}"]` under `test`. Otherwise Vitest also picks up the Playwright files and fails.
5. Create `frontend/playwright.config.ts`:
   - `testDir: "e2e"`, only the `chromium` project, `baseURL: "http://127.0.0.1:4173"`, `trace: "retain-on-failure"`. When `CI` is set: `forbidOnly`, 1 retry, and the `list` and `html` reporters (`open: "never"`).
   - `webServer` with two entries. Leave `reuseExistingServer` off, so a run can't use a server that was started with other settings.
     - **API:** `cwd: "../backend"`, and the command `uv run alembic upgrade head && uv run python -m bootstrap.cli import-questions --content-dir ../frontend/e2e/content && uv run uvicorn bootstrap.web:app --port 8001`. `url` is `http://127.0.0.1:8001/api/health`. `env` sets `APP_ENV=test`, the `DATABASE_URL` of `quiz_e2e`, and an empty `OTEL_EXPORTER_OTLP_ENDPOINT`.
     - **App:** `npm run build && npx vite preview --host 127.0.0.1 --port 4173 --strictPort`. `url` is `http://127.0.0.1:4173`. `env` sets `API_URL=http://127.0.0.1:8001` and an empty `VITE_HONEYCOMB_API_KEY`.

   Set the empty values on purpose. Real environment variables win over `backend/.env` and `frontend/.env.local`, so without them the tests would send traces with the owner's keys, and the API would use the development database.
6. Add `playwright.config.ts` and `e2e` to `include` in `tsconfig.node.json`. Add `test-results/` and `playwright-report/` to `frontend/.gitignore`, which Prettier also follows. Add `e2e/content/` to `frontend/.prettierignore`, so that it stays an exact copy.
7. Add a Makefile target, `e2e`:
   ```make
   # Runs the end-to-end tests in a real browser. Needs Postgres (make db-up).
   e2e:
   	docker compose exec -T db psql -U quiz -d quiz -c 'DROP DATABASE IF EXISTS quiz_e2e WITH (FORCE)' -c 'CREATE DATABASE quiz_e2e'
   	cd frontend && npx playwright install chromium --only-shell
   	cd frontend && npx playwright test
   ```
   The install takes about a second when the browser is already there. Keep the two SQL commands in separate `-c` options: in one, Postgres would run them in a transaction, which `DROP DATABASE` doesn't allow.

   `make check` doesn't run it, so that `make check` stays fast and needs no browser.
8. Write `frontend/e2e/quiz.spec.ts`. Each test starts in a clean browser, so each must click "I understand" first. Find elements by role and text, as a visitor would.
   - **The whole quiz:** the dialog covers the page, and pressing Escape twice doesn't close it. After "I understand", start the quiz and answer all 10 questions, two of them wrong on purpose. To answer, click the choice, which is a button, or for multiple select tick the boxes and click "Submit". Check the feedback after each answer, then "Your score: 80%" and "Out of 10 total questions, you got 8 correct and 2 wrong.", and the rows in each of the two topic sections. The order is random, so keep a map from each prompt to its right choices, and look up the prompt on screen. Check that all 10 were seen.
   - **A second visit:** after a reload there is no dialog, and `GET /api/question-bank` answers `304`.
   - **The API is down:** after a first visit, block `**/api/**` with `page.route`, reload, and start a quiz from the stored copy.
9. In `.github/workflows/ci.yml`, add an `e2e` job on `ubuntu-latest`. It sets up uv and Node as the other two jobs do, then runs:
   - `uv sync --locked` in `backend/` and `npm ci` in `frontend/`
   - `npx playwright install --with-deps chromium --only-shell` in `frontend/`. `--with-deps` adds the system libraries that a fresh Linux machine lacks.
   - `docker/login-action@v4`, with the secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`, as the backend job's `postgres` service uses. It must come before `make db-up`, because Docker Hub often refuses downloads without an account from GitHub's runners (`429 Too Many Requests`).
   - `make db-up`, which starts Postgres from `compose.yaml`, then `make e2e`. The job needs no `services:` block, because it runs the same commands as a developer.
   - if it fails, `actions/upload-artifact` with `frontend/playwright-report/` (`v7` was the current major in December 2026)
10. Update plan/CONVENTIONS.md: add `make e2e` to the commands, say that CI runs it as well as `make check`, and that a task that changes a page or the API it uses must pass both.

## Out of scope
- Tests for Exam Mode, filters, flags and retry (5J), and for signing in (6J)
- Other browsers
- Checking production (7E)

## Done when
- `make check` passes, and `npm test` runs no Playwright files.
- `make e2e` passes twice in a row, on the owner's existing database volume. Afterwards ports 8001 and 4173 are free.
- `make import-questions` still reports no changes, which shows that the development database wasn't touched.
- The test really checks something: with one expected score changed, `make e2e` fails. Change it back.
- After the commit, the owner pushes (or asks you to, as in 1I step 3), and confirms that all three CI jobs pass on GitHub. If the new job fails, fix it, ask the owner to stage the fix, and commit it as `3H: Fix CI`.

## Completion notes
- `make e2e` takes about 10 seconds. The tests are in `frontend/e2e/quiz.spec.ts`, and the servers' settings in `frontend/playwright.config.ts`. Playwright 1.66.0.
- `QUESTIONS` in `quiz.spec.ts` lists each prompt in `e2e/content/` with the choices to pick. The two wrong answers are the even numbers (only one of the two right choices) and "The sun is cold."
- Every test starts in a clean browser, so it calls `acceptDisclaimer` first.
- `make e2e` builds into `frontend/dist/`, as `make check` does. That build has no Honeycomb key.
- ESLint also ignores `test-results/` and `playwright-report/`, which wasn't in the steps.
- Checked on the owner's existing volume: `make e2e` passed each time, failed with one expected score changed, and left ports 8001 and 4173 free. `make import-questions` still reported no changes.
- The CI job `e2e` runs only on GitHub, so it couldn't be tried before the push. If it fails, its Playwright report is attached to the run.
