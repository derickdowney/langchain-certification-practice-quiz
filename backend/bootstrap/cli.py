"""Wires settings into dependencies and the CLI host. Run it with `python -m bootstrap.cli`."""

import sys

from bootstrap.settings import Settings
from hosts.cli import main
from shared.db import make_engine, make_session_factory
from shared.deps import AppDeps

if __name__ == "__main__":
    settings = Settings()
    deps = AppDeps(
        # Creating the engine doesn't connect, so commands that need no database work without one.
        session_factory=make_session_factory(make_engine(settings.database_url)),
        app_env=settings.app_env,
        app_version=settings.app_version,
        content_dir=settings.content_dir,
    )
    sys.exit(main(sys.argv[1:], deps))
