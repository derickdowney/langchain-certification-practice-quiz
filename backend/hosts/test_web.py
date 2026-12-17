from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from hosts.web import create_app
from shared.db import make_session_factory
from shared.deps import AppDeps

INDEX_HTML = "<!doctype html><title>The app</title>"


def make_deps(db_engine: Engine) -> AppDeps:
    return AppDeps(
        session_factory=make_session_factory(db_engine),
        app_env="test",
        app_version="test",
        content_dir=Path("unused"),
    )


@pytest.fixture
def site(db_engine: Engine, tmp_path: Path) -> Iterator[TestClient]:
    """The app with a small built frontend, as in the production image."""
    (tmp_path / "index.html").write_text(INDEX_HTML)
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log('hi')")
    with TestClient(create_app(make_deps(db_engine), frontend_dir=tmp_path)) as client:
        yield client


def test_health_reports_ok(db_engine: Engine) -> None:
    with TestClient(create_app(make_deps(db_engine))) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_without_a_frontend_only_the_api_is_served(db_engine: Engine) -> None:
    with TestClient(create_app(make_deps(db_engine))) as client:
        assert client.get("/", headers={"Accept": "text/html"}).status_code == 404


@pytest.mark.parametrize("path", ["/", "/quiz"])
def test_pages_get_index_html_and_are_checked_each_time(site: TestClient, path: str) -> None:
    response = site.get(path, headers={"Accept": "text/html"})
    assert response.status_code == 200
    assert response.text == INDEX_HTML
    assert response.headers["cache-control"] == "no-cache"


def test_assets_are_kept_for_a_year(site: TestClient) -> None:
    forever = "public, max-age=31536000, immutable"
    response = site.get("/assets/index-abc123.js")
    assert response.status_code == 200
    assert response.headers["cache-control"] == forever

    again = site.get("/assets/index-abc123.js", headers={"If-None-Match": response.headers["etag"]})
    assert again.status_code == 304
    assert again.headers["cache-control"] == forever


def test_a_missing_asset_is_a_404_that_is_not_kept(site: TestClient) -> None:
    response = site.get("/assets/index-old.js")
    assert response.status_code == 404
    assert response.headers["cache-control"] == "no-cache"


def test_the_api_still_answers_and_its_headers_are_unchanged(site: TestClient) -> None:
    response = site.get("/api/health")
    assert response.json() == {"status": "ok", "database": "ok"}
    assert "cache-control" not in response.headers


def test_an_unknown_api_path_is_a_404(site: TestClient) -> None:
    response = site.get("/api/no-such-thing", headers={"Accept": "application/json"})
    assert response.status_code == 404
    assert "cache-control" not in response.headers
