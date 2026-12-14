import pytest
from sqlalchemy import text

from bootstrap.settings import Settings
from shared.db import make_engine, make_session_factory


def test_connects_to_the_test_database() -> None:
    url = Settings().test_database_url
    if url is None:
        pytest.fail("TEST_DATABASE_URL is not set: database tests must always run.")

    engine = make_engine(url)
    try:
        with make_session_factory(engine)() as session:
            assert session.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        engine.dispose()
