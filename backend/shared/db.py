"""Database engine and sessions. Bootstrap creates the engine and passes it in."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def make_engine(url: str) -> Engine:
    # In production the database sleeps when nobody uses it. pre_ping replaces connections that
    # it closed meanwhile, and the timeout (seconds) leaves it time to wake up.
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 10})


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine)
