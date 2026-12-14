# 1A: Backend project

**Needs:** nothing
**Implements:** plan/spec/architecture.md
**Who:** agent

## Goal
Create the Python backend project that every later backend task builds on. It needs the vertical-slice folder layout, the tooling (uv, Ruff, Pyrefly, pytest) and the `Result` type that handlers return. When this task is done, `make check` exists and passes.

## Read first
- plan/CONVENTIONS.md: "Architecture: vertical slices", "Repository layout", "Commands" and "Backend"

## Steps
1. Create `backend/` as a uv project for an application, not a library:
   - From the repo root, run `uv init --app --no-package --no-readme --vcs none --python 3.14 backend`. Without `--no-package`, current uv versions build a `src/` package layout, which this project doesn't use. The command writes `pyproject.toml` (with `requires-python = ">=3.14"`), `.python-version` (`3.14`) and `main.py`. Delete `main.py`.
   - Add `[tool.uv] package = false` to `pyproject.toml`, so uv never tries to build the project.
   - In `backend/`, add dev tools with `uv add --dev pytest ruff pyrefly`. Run every later `uv` command in `backend/` too: there is no `pyproject.toml` at the repo root. Add no runtime packages yet: each later task adds what it uses.
   - Commit `uv.lock`.
2. Configure Ruff in `pyproject.toml`: `line-length = 100`, `target-version = "py314"` and lint `select = ["E", "F", "I", "B", "UP", "SIM"]`. Keep the default formatter settings.
3. Configure Pyrefly: in `backend/`, run `uv run pyrefly init`. It asks nothing and writes a `[tool.pyrefly]` table into `pyproject.toml`. It then runs a first check, which prints `ERROR Failed to run pyrefly check: No Python files matched` because there are none yet. That's expected: the exit code is 0 and the config is written. Keep its defaults: they already make `backend/` the import root (so `from shared.result import Ok` resolves), skip `.venv/`, and take the Python version from `requires-python`. The *Done when* checks below confirm this.
4. Configure pytest in `pyproject.toml`:
   ```toml
   [tool.pytest.ini_options]
   pythonpath = ["."]
   addopts = "-ra"
   ```
5. Create these folders, each with an empty `__init__.py`: `features/`, `shared/`, `hosts/`, `bootstrap/`. Every slice will have a file named `test_handler.py`, and the `__init__.py` files keep pytest from mixing them up.
6. Create `shared/result.py`:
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
7. Write `shared/test_result.py`. It should cover building `Ok` and `Err`, matching on them with `match`, and equality.
8. Create a root `.gitignore` covering:
   - Python: `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`
   - Node: `node_modules/`, `dist/`
   - env files: `.env`, `.env.*` and `!.env.example`
   - `.DS_Store`
   Leave the committed `session.vim` alone.
9. Create a root `Makefile` with `.PHONY` targets. Follow the Makefile rules under "Commands" in plan/CONVENTIONS.md: each recipe line runs in its own shell, so start each line that runs in `backend/` with `cd backend &&`. Don't use `.ONESHELL`: macOS ships GNU Make 3.81, which ignores it.
   - `check-backend`: in `backend/`, run `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyrefly check` and `uv run pytest`
   - `check`: runs `check-backend` for now. Later tasks add the frontend and content checks.
   - `fmt`: in `backend/`, run `uv run ruff check --fix .` and `uv run ruff format .`

## Out of scope
- Docker, Postgres and settings (1B)
- Migrations (1C)
- The web app (1D)
- The frontend (1G)
- CI (1I)

## Done when
- `make check` passes, runs the `Result` tests, and Pyrefly reports no errors.
- Adding a deliberate type error (e.g. `x: int = "a"`) to `shared/result.py` makes `make check` fail. Remove it afterwards.
- `(cd backend && uv run python -c "from shared.result import Ok, Err")` exits without error.
- `git status` shows no `.venv/` and no cache folders.

## Completion notes
- Tool versions locked: uv 0.13.6, Python 3.14.7 (Homebrew), pytest 9.2.0, Ruff 0.17.7, Pyrefly 1.5.3.
- `pyrefly init` wrote only `project-includes = ["**/*.py*", "**/*.ipynb"]`; kept as is. It already skips `.venv/` and resolves `from shared.result import Ok` from `backend/`.
- Replaced uv's placeholder `description` in `pyproject.toml` with a one-line one.
- `shared/test_result.py` has 6 tests: building `Ok`/`Err`, matching through a small `divide`/`describe` pair, and equality (including `Ok(x) != Err(x)`).
- Added on the owner's request: the dev dependency `pytest-randomly` (5.1.0). `check-backend` runs `uv run pytest -p randomly`, so tests always run in random order, and the run fails if the plugin is missing. Noted under "Backend" in plan/CONVENTIONS.md.
- Checked: a deliberate `x: int = "a"` in `shared/result.py` makes `make check` exit 2 on Pyrefly's `bad-assignment`.
