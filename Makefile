.PHONY: check check-backend check-content import-questions fmt db-up db-down db-reset migrate migration dev-backend check-frontend dev-frontend e2e image run-image

check: check-backend check-frontend check-content

check-backend:
	cd backend && uv run ruff check .
	cd backend && uv run ruff format --check .
	cd backend && uv run pyrefly check
	cd backend && uv run pytest -p randomly

check-frontend:
	cd frontend && npm run lint
	cd frontend && npm run format:check
	cd frontend && npm run typecheck
	cd frontend && npm test
	cd frontend && npm run build

# Checks the files in content/. Needs no database.
check-content:
	cd backend && uv run python -m bootstrap.cli import-questions --check

# Checks content/, then loads it into the development database.
import-questions:
	cd backend && uv run python -m bootstrap.cli import-questions

fmt:
	cd backend && uv run ruff check --fix .
	cd backend && uv run ruff format .
	cd frontend && npm run lint -- --fix
	cd frontend && npm run format

db-up:
	docker compose up -d --wait db

db-down:
	docker compose down

# Deletes ALL local database data (the pgdata volume), then starts a fresh Postgres.
db-reset:
	docker compose down -v
	$(MAKE) db-up

migrate:
	cd backend && uv run alembic upgrade head

# Usage: make migration name="add questions table"
migration:
	cd backend && uv run alembic revision --autogenerate -m "$(name)"

# Runs the API on http://localhost:8000 and reloads on change. Start it in the background.
dev-backend:
	cd backend && uv run fastapi dev bootstrap/web.py --port 8000

# Runs the app on http://localhost:5173 and passes /api calls to the API. Start it in the background.
dev-frontend:
	cd frontend && npm run dev

# Runs the end-to-end tests in a real browser. Needs Postgres (make db-up).
# Two -c options, because DROP DATABASE can't run in the same transaction as another command.
e2e:
	docker compose exec -T db psql -U quiz -d quiz -c 'DROP DATABASE IF EXISTS quiz_e2e WITH (FORCE)' -c 'CREATE DATABASE quiz_e2e'
	cd frontend && npx playwright install chromium --only-shell
	cd frontend && npx playwright test

# Builds the production image. The current commit is its version, even with uncommitted changes.
image:
	docker build --platform linux/arm64 --build-arg APP_VERSION=$$(git rev-parse HEAD) -t langchain-quiz:latest .

# Runs the production image on http://localhost:8080 with the development database (make db-up).
# --read-only, because Lambda's disk is read-only too. Start it in the background.
run-image:
	docker run --rm --read-only --name langchain-quiz-image -p 8080:8080 \
		-e APP_ENV=development \
		-e DATABASE_URL=postgresql+psycopg://quiz:quiz@host.docker.internal:5432/quiz \
		langchain-quiz:latest
