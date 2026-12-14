.PHONY: check check-backend fmt db-up db-down db-reset migrate migration

check: check-backend

check-backend:
	cd backend && uv run ruff check .
	cd backend && uv run ruff format --check .
	cd backend && uv run pyrefly check
	cd backend && uv run pytest -p randomly

fmt:
	cd backend && uv run ruff check --fix .
	cd backend && uv run ruff format .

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
