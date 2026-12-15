"""Dependencies that the hosts pass to every slice's adapters."""

from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker


@dataclass(frozen=True)
class AppDeps:
    session_factory: sessionmaker[Session]
    app_env: str
    app_version: str
    content_dir: Path
