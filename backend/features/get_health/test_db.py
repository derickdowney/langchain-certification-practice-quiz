from sqlalchemy.orm import Session

from features.get_health.db import ping


def test_ping_succeeds_on_the_test_database(db_session: Session) -> None:
    assert ping(db_session) is True
