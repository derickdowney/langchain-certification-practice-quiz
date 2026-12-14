# 1A: Backend project

**Needs:** nothing
**Implements:** plan/spec/architecture.md
**Who:** agent

## Goal
Create the Python backend project that every later backend task builds on. It needs the vertical-slice folder layout, the tooling (uv, Ruff, pytest) and the `Result` type that handlers return. When this task is done, `make check` exists and passes.

## Read first
- plan/CONVENTIONS.md: "Architecture: vertical slices", "Repository layout", "Commands" and "Backend"

## Steps
1. Create `backend/` as a uv project for an application, not a library:
   - `uv init --app` inside `backend/`, then set `[tool.uv] package = false` in `pyproject.toml`. Delete any `main.py` or `README.md` that `uv init` creates.
   - Put `3.14` in `.python-version` and set `requires-python = ">=3.14"`.
   - Add dev tools with `uv add --dev pytest ruff`. Add no runtime packages yet: each later task adds what it uses.
   - Commit `uv.lock`.
2. Configure Ruff in `pyproject.toml`: `line-length = 100`, `target-version = "py314"` and lint `select = ["E", "F", "I", "B", "UP", "SIM"]`. Keep the default formatter settings.
3. Configure pytest in `pyproject.toml`:
   ```toml
   [tool.pytest.ini_options]
   pythonpath = ["."]
   addopts = "-ra"
   ```
4. Create these folders, each with an empty `__init__.py`: `features/`, `shared/`, `hosts/`, `bootstrap/`. Every slice will have a file named `test_handler.py`, and the `__init__.py` files keep pytest from mixing them up.
5. Create `shared/result.py`:
   ```python
   from dataclasses import dataclass

   @dataclass(frozen=True, slots=True)
   class Ok[T]:
       value: T

   @dataclass(frozen=True, slots=True)
   class Err[E]:
       error: E

   type Result[T, E] = Ok[T] | Err[E]
   ```
   Add a short docstring: handlers return `Ok` or `Err` for expected outcomes and raise exceptions only for bugs and outages. Callers use `match`.
6. Write `shared/test_result.py`. It should cover building `Ok` and `Err`, matching on them with `match`, and equality.
7. Create a root `.gitignore` covering:
   - Python: `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`
   - Node: `node_modules/`, `dist/`
   - env files: `.env`, `.env.*` and `!.env.example`
   - `.DS_Store`
   Leave the committed `session.vim` alone.
8. Create a root `Makefile` with `.PHONY` targets:
   - `check-backend`: in `backend/`, run `uv run ruff check .`, `uv run ruff format --check .` and `uv run pytest`
   - `check`: runs `check-backend` for now. Later tasks add the frontend and content checks.
   - `fmt`: in `backend/`, run `uv run ruff check --fix .` and `uv run ruff format .`

## Out of scope
- Docker, Postgres and settings (1B)
- Migrations (1C)
- The web app (1D)
- The frontend (1G)
- CI (1I)

## Done when
- `make check` passes and runs the `Result` tests.
- `cd backend && uv run python -c "from shared.result import Ok, Err"` exits without error.
- `git status` shows no `.venv/` and no cache folders.

## Completion notes
_Not started._
