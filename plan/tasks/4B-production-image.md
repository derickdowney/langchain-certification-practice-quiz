# 4B: Production container image

**Needs:** 1H
**Implements:** plan/spec/architecture.md ("Hosting")
**Who:** agent

## Goal
One container image holds the whole app: the built frontend, and the API under `/api`, from one server on one port. It runs on AWS Lambda through the Lambda Web Adapter, and unchanged on any computer with Docker, so the app isn't tied to Lambda. The image contains no secrets.

## Read first
- Completion notes of 1D, 1G, 1H and 3A, plus 3H if it is done
- `backend/hosts/web.py`, `backend/bootstrap/web.py`, `backend/bootstrap/settings.py`
- `frontend/.env.example`, `frontend/package.json`

## Decisions
- **FastAPI serves the frontend** with its own `app.frontend("/", directory=..., fallback="index.html")`. API routes are matched first. A browser that opens an address such as `/quiz` gets `index.html`, and a missing file gets a `404`. Don't write a catch-all route for this.
- **`Cache-Control` must be added,** because `app.frontend` sends none. Browsers then guess how long to keep `index.html`, and after a deploy an old copy could ask for JavaScript files that no longer exist.
- **Compression:** the Lambda Web Adapter does it (`AWS_LWA_ENABLE_COMPRESSION=true`), because API Gateway's HTTP APIs can't. This settles the question 3A left open. The app needs no code for it.
- **No access log.** Uvicorn's log has each visitor's IP address, which this project never records (plan/CONVENTIONS.md, "Telemetry"). The traces hold the same information without it.
- **ARM** (`linux/arm64`): the same as the owner's Mac, and cheaper on Lambda.

## Steps
1. Add `frontend_dir: Path | None = None` to `Settings`. Give `create_app` a `frontend_dir: Path | None = None` parameter, which calls `app.frontend` after the API routers are registered. `bootstrap/web.py` passes the setting in. In development it stays empty, and Vite serves the frontend.
2. In `hosts/web.py`, add a small middleware that sets `Cache-Control` when `frontend_dir` is set:
   - `/assets/...`: `public, max-age=31536000, immutable`. Vite puts a hash of the content in these names. Only for a `200` or `304`, never for a `404`.
   - anything else outside `/api/`: `no-cache`, so the browser checks `index.html` each time
   - `/api/...`: unchanged. The question bank sets its own header (3A).
3. Write the root `.dockerignore` as a list of what to let in: `*`, then `!backend` and `!frontend`, then exclude again `**/.env`, `**/.env.*`, `**/.venv`, `**/node_modules`, `**/dist`, `**/__pycache__`, `**/.ruff_cache`, `**/.pytest_cache`, `**/test_*.py` and `**/conftest.py`. A new file at the root then can't get into the image by accident. `frontend/.env.local` matters most: Vite would build the owner's development key into the site.
4. Write the root `Dockerfile` in three stages:
   - **frontend**, from `node:26-slim`: `npm ci`, then `npm run build`. Its build arguments `VITE_HONEYCOMB_API_KEY`, `VITE_APP_ENV` (default `production`) and `APP_VERSION` (passed on as `VITE_APP_VERSION`) become part of the public JavaScript. Docker warns about a secret in an `ARG`. That is expected: it is the browser's write-only ingest key.
   - **backend**, from `python:3.14-slim`, with `uv` copied from `ghcr.io/astral-sh/uv:<the version in use>`: `uv sync --locked --no-dev`. Set `UV_COMPILE_BYTECODE=1` and compile the app's own code with `python -m compileall`. Lambda's disk is read-only, so Python can't save compiled files there, and every cold start would be slower.
   - **the final image**, from `python:3.14-slim`: copy in `/app/backend` with its `.venv`, the built frontend, and the adapter:
     `COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:1.1.0 /lambda-adapter /opt/extensions/lambda-adapter`
     - Environment: the `.venv/bin` folder on `PATH`, `APP_ENV=production`, `APP_VERSION` from the build argument, `FRONTEND_DIR`, `AWS_LWA_ENABLE_COMPRESSION=true`.
     - `USER nobody`, and `CMD ["uvicorn", "bootstrap.web:app", "--host", "0.0.0.0", "--port", "8080", "--no-access-log"]`. Port 8080 is the adapter's default. Don't start it with `uv run`, which writes to the disk.

   The adapter waits until `GET /` answers before it sends requests. Leave that as it is. Don't point it at `/api/health`, which answers `503` when the database is down: the app would then never start, and couldn't even report the problem.
5. Add Makefile targets:
   - `image`: builds `langchain-quiz:latest` with `APP_VERSION` set to the current commit
   - `run-image`: runs it on port 8080 with `--rm --read-only`, `APP_ENV=development` and `DATABASE_URL` pointing at `host.docker.internal:5432/quiz`
6. Write tests for `hosts/web.py`, with a temporary folder as the frontend: the three `Cache-Control` cases, `/quiz` with `Accept: text/html` gives `index.html`, a missing asset gives `404`, and an unknown `/api/...` path gives `404` for code that asks for JSON.
7. Add the two `make` commands and the new root files to plan/CONVENTIONS.md.

## Out of scope
- Reading secrets from Parameter Store, and sending traces on Lambda (4M)
- Anything in AWS (4L), and building the image in CI (4D)
- Migrations and the content import, which run from GitHub Actions and not from the image (4D, 4E)

## Done when
- `make check` passes.
- `make image` works. When this was planned, a trial image built in 20 seconds and came to 515 MB uncompressed. Most of it is Python and its packages.
- `docker run --rm --entrypoint sh langchain-quiz -c 'find / -name ".env*" -not -path "/proc/*" 2>/dev/null'` prints nothing.
- With Postgres running and `make run-image` in the background, http://localhost:8080 shows the app, a whole quiz works, and a reload on `/quiz` works. `curl -sI localhost:8080/` shows `cache-control: no-cache`. The container's log has no IP addresses. Stop the container afterwards.
- The adapter only does something on Lambda. It is checked there, in 4L.

## Completion notes
- The image is 456 MB uncompressed and 97 MB compressed, and the first build took 19 seconds.
- `FrontendCacheControl` in `hosts/web.py` is plain ASGI middleware, added only when `frontend_dir` is set. The setting is the environment variable `FRONTEND_DIR`.
- A browser that opens an unknown `/api/...` address gets `index.html`, because it asks for HTML. Code that asks for JSON gets a `404`. 6A and 6B: a sign-in callback that isn't registered would therefore show the app, not an error.
- `make image` passes no `VITE_HONEYCOMB_API_KEY`, so the local image's browser code sends no traces. Its version is the current commit, even with uncommitted changes.
- `make image` keeps Docker's default attestations. Lambda doesn't accept those, so pushes to ECR need `--provenance=false --sbom=false`, as 4D and 4L already say.
- The uv version is pinned in the `Dockerfile` (0.13.6). Nothing updates it automatically.
- `content/` isn't in the image, so `import-questions` can't run from it. 4E runs it from GitHub Actions.
- Checked in the running container, with a read-only disk: the three end-to-end tests pass against port 8080, a reload on `/quiz` works, the three `Cache-Control` values are right, there are no `.env` files, and the log has no visitor's IP address.
