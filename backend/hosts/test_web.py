from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import Engine

from hosts.web import create_app
from shared.db import make_session_factory
from shared.deps import AppDeps


def test_health_reports_ok(db_engine: Engine) -> None:
    deps = AppDeps(
        session_factory=make_session_factory(db_engine),
        app_env="test",
        app_version="test",
        content_dir=Path("unused"),
    )
    with TestClient(create_app(deps)) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
