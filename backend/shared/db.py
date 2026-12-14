"""Database engine and sessions. Bootstrap creates the engine and passes it in."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker


def make_engine(url: str) -> Engine:
    # pre_ping and a short connect timeout: a database that is down fails fast instead of hanging.
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine)
