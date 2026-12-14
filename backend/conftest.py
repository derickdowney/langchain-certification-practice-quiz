"""Shared pytest fixtures: the test database, rebuilt from the migrations once per run."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from bootstrap.settings import Settings
from shared.db import make_engine

ALEMBIC_INI = Path(__file__).resolve().parent / "alembic.ini"


def require_test_database_url() -> str:
    url = Settings().test_database_url
    if url is None:
        pytest.fail("TEST_DATABASE_URL is not set: database tests must always run.")
    return url


def alembic_config(url: str) -> Config:
    cfg = Config(str(ALEMBIC_INI))
    # Alembic's config treats % as special, so double it.
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


@pytest.fixture(scope="session")
def alembic_cfg() -> Config:
    return alembic_config(require_test_database_url())


@pytest.fixture(scope="session")
def db_engine(alembic_cfg: Config) -> Iterator[Engine]:
    """The test database, wiped and migrated to head once per run."""
    engine = make_engine(require_test_database_url())
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_cfg, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine: Engine) -> Iterator[Session]:
    """A session whose changes, commits included, are rolled back after the test."""
    with db_engine.connect() as conn:
        transaction = conn.begin()
        session = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()
