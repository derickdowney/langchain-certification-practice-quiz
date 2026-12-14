.PHONY: check check-backend fmt

check: check-backend

check-backend:
	cd backend && uv run ruff check .
	cd backend && uv run ruff format --check .
	cd backend && uv run pyrefly check
	cd backend && uv run pytest -p randomly

fmt:
	cd backend && uv run ruff check --fix .
	cd backend && uv run ruff format .
