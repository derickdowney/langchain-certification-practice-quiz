from sqlalchemy import Engine, text

from shared.db import make_session_factory


def test_connects_to_the_test_database(db_engine: Engine) -> None:
    with make_session_factory(db_engine)() as session:
        assert session.execute(text("SELECT 1")).scalar_one() == 1
