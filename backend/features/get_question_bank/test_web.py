from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from hosts.web import create_app
from shared.deps import AppDeps
from shared.models import BankPublication, Question, QuestionRevision, Topic

URL = "/api/question-bank"


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    """The app's own sessions join the test's transaction, so they see its unsaved rows."""
    factory = sessionmaker(bind=db_session.connection(), join_transaction_mode="create_savepoint")
    deps = AppDeps(
        session_factory=factory, app_env="test", app_version="test", content_dir=Path("unused")
    )
    with TestClient(create_app(deps)) as client:
        yield client


@pytest.fixture
def revision(db_session: Session) -> QuestionRevision:
    """The only question in a bank published as version `abc`."""
    topic = Topic(path=["Course", "Sums"], position=1)
    db_session.add_all(
        [
            Topic(path=["Course"], position=0),
            topic,
            Question(id="one-plus-one", tags=["easy"]),
            BankPublication(version="abc", question_count=1),
        ]
    )
    db_session.flush()
    revision = QuestionRevision(
        question_id="one-plus-one",
        number=1,
        content_hash="hash",
        topic_id=topic.id,
        type="true_false",
        section="test",
        prompt="1 + 1 is 2.",
        choices=[
            {"id": 0, "text": "True", "correct": True},
            {"id": 1, "text": "False", "correct": False},
        ],
        sources=["a book"],
    )
    db_session.add(revision)
    db_session.flush()
    return revision


def test_sends_the_whole_bank(client: TestClient, revision: QuestionRevision) -> None:
    response = client.get(URL)

    assert response.status_code == 200
    assert response.headers["etag"] == '"1-abc"'
    assert response.headers["cache-control"] == "no-cache"
    assert response.json() == {
        "format": 1,
        "version": "abc",
        "topics": [["Course"], ["Course", "Sums"]],
        "questions": [
            {
                "id": "one-plus-one",
                "revision_id": revision.id,
                "type": "true_false",
                "section": "test",
                "topic": ["Course", "Sums"],
                "prompt": "1 + 1 is 2.",
                "choices": [
                    {"id": 0, "text": "True", "correct": True},
                    {"id": 1, "text": "False", "correct": False},
                ],
                "tags": ["easy"],
            }
        ],
    }


@pytest.mark.usefixtures("revision")
@pytest.mark.parametrize("header", ['"1-abc"', 'W/"1-abc"', '"1-old", W/"1-abc"'])
def test_current_etag_gets_not_modified(client: TestClient, header: str) -> None:
    response = client.get(URL, headers={"If-None-Match": header})

    assert response.status_code == 304
    assert response.content == b""
    assert response.headers["etag"] == '"1-abc"'
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.usefixtures("revision")
def test_old_etag_gets_the_bank(client: TestClient) -> None:
    response = client.get(URL, headers={"If-None-Match": '"1-old"'})

    assert response.status_code == 200
    assert response.json()["version"] == "abc"


def test_nothing_published_is_unavailable(client: TestClient) -> None:
    response = client.get(URL)

    assert response.status_code == 503
    assert response.json() == {"detail": "No question bank has been published yet"}
