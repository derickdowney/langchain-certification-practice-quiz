# 1C: Migrations and the test-database fixture

**Needs:** 1B
**Implements:** plan/spec/architecture.md (database)
**Who:** agent

## Goal
Set up Alembic so that every schema change is a migration. Also give tests a database session that starts from the migrated schema and is rolled back after each test. Add a test that fails whenever the models and the migrations disagree, so they can never drift apart.

## Read first
- Completion notes of 1B
- `backend/shared/db.py`, `backend/bootstrap/settings.py`

## Steps
1. `uv add alembic`.
2. Create `shared/models.py` with the declarative base and a constraint naming convention, so generated constraint names stay stable. Don't add any tables yet: every table will live in this file later.
   ```python
   class Base(DeclarativeBase):
       metadata = MetaData(naming_convention={
           "ix": "ix_%(column_0_label)s",
           "uq": "uq_%(table_name)s_%(column_0_name)s",
           "ck": "ck_%(table_name)s_%(constraint_name)s",
           "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
           "pk": "pk_%(table_name)s",
       })
   ```
3. In `backend/`, run `uv run alembic init migrations`. Then:
   - In `alembic.ini`, remove the `sqlalchemy.url` line and set `file_template = %%(year)d%%(month).2d%%(day).2d_%%(rev)s_%%(slug)s`, so that migration files sort by date.
   - In `migrations/env.py`, use `config.get_main_option("sqlalchemy.url")` if a caller set one (the tests will), otherwise `Settings().database_url`. If you pass a URL to `config.set_main_option`, double every `%` in it first (`url.replace("%", "%%")`). Alembic's config treats `%` as special, and production passwords are often URL-encoded, which puts `%` in the URL. Set `target_metadata = Base.metadata` and `compare_type=True`. Call `fileConfig(..., disable_existing_loggers=False)`, because the tests run migrations in-process and the default switches off pytest's loggers.
   - Make generated migrations pass `make check` without hand edits. The default `migrations/script.py.mako` imports `Union` and `Sequence` from `typing`, which Ruff's `UP` rules reject. Change it to `str | None` and `collections.abc.Sequence`. Then enable the `[post_write_hooks]` in `alembic.ini` to run `ruff check --fix` and `ruff format` on each new revision file. That section of the generated `alembic.ini` has a commented-out `ruff` example to copy; you need two hooks, one per command.
   - Run `make fmt`, then fix by hand anything Ruff or Pyrefly still reports in the files `alembic init` wrote.
4. Add Makefile targets:
   - `migrate`: `cd backend && uv run alembic upgrade head`
   - `migration`: `cd backend && uv run alembic revision --autogenerate -m "$(name)"`
5. Create `backend/conftest.py`:
   - A session-scoped `db_engine` fixture. It uses `make_engine` on `Settings().test_database_url`, wipes the schema (`DROP SCHEMA public CASCADE; CREATE SCHEMA public;`), then runs `alembic.command.upgrade(cfg, "head")`, where `cfg` points at `backend/alembic.ini` with `sqlalchemy.url` set to the test URL. Tests always start from the real migrations.
   - A function-scoped `db_session` fixture. It opens a connection, begins a transaction, binds a `Session` to that connection with `join_transaction_mode="create_savepoint"`, yields the session, then rolls back. (This is the "joining a Session into an external transaction" recipe from the SQLAlchemy 2.x docs.)
   - Change `shared/test_db.py` from 1B to use `db_engine`.
6. Write `shared/test_migrations.py`:
   - after the upgrade, the `alembic_version` table exists
   - `alembic.command.check(cfg)` raises nothing, which means the models match the migrations

## Out of scope
- Any table (2C)
- The web app (1D)

## Done when
- `make migrate` runs against the development database without errors.
- `make check` passes, including the migration test.
- Running `make check` twice in a row passes both times, because the test database is rebuilt on every run.
- `make migration name="probe"` writes a file that passes `uv run ruff check` and `uv run ruff format --check` untouched. Delete the probe file afterwards.

## Completion notes
- Alembic 1.20.1. `alembic init` also wrote `migrations/README`, which I kept. `migrations/versions/` holds only a `.gitkeep` so the folder exists in a fresh clone. There are no revisions yet: 2C writes the first one.
- `alembic.ini` post-write hooks are named `ruff_lint` and `ruff_format`, both `type = module`, so they use the venv's Ruff. On the probe revision they removed the unused `op` and `sa` imports, and the file passed Ruff and Pyrefly untouched.
- `env.py` sets `compare_type=True` in both the online and offline modes. Ruff sorts `from alembic import ...` among the first-party imports, because the `migrations/` folder sits next to the code. That's harmless.
- `conftest.py` has a session-scoped `alembic_cfg` fixture (the Alembic `Config` for the test database) next to `db_engine` and `db_session`. `shared/test_migrations.py` uses it for `command.check`.
- Even with no revisions, `alembic upgrade head` creates the `alembic_version` table.
- Checked: a model with no migration (a temporary `probe` table) makes `test_models_match_the_migrations` fail with `AutogenerateDiffsDetected`.
