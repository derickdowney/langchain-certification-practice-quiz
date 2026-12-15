import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from shared.models import Question, QuestionRevision, Topic

CHOICES = [{"id": 0, "text": "True", "correct": True}, {"id": 1, "text": "False", "correct": False}]


@pytest.fixture
def topic(db_session: Session) -> Topic:
    topic = Topic(path=["Course", "Sums"], position=0)
    db_session.add_all([topic, Question(id="one-plus-one")])
    db_session.flush()
    return topic


def revision(
    topic: Topic, number: int = 1, type: str = "true_false", section: str = "test"
) -> QuestionRevision:
    return QuestionRevision(
        question_id="one-plus-one",
        number=number,
        content_hash="abc",
        topic_id=topic.id,
        type=type,
        section=section,
        prompt="1 + 1 is 2.",
        choices=CHOICES,
        sources=["a book"],
    )


def test_saves_a_question_with_its_topic_and_revision(db_session: Session, topic: Topic) -> None:
    saved = revision(topic)
    db_session.add(saved)
    db_session.flush()
    db_session.expire_all()

    assert topic.path == ["Course", "Sums"]
    assert topic.retired_at is None
    assert saved.choices == CHOICES
    assert saved.sources == ["a book"]
    assert saved.created_at.tzinfo is not None


def test_tags_default_to_an_empty_list(db_session: Session) -> None:
    untagged, tagged = Question(id="untagged"), Question(id="tagged", tags=["easy", "sums"])
    db_session.add_all([untagged, tagged])
    db_session.flush()
    db_session.expire_all()

    assert untagged.tags == []
    assert tagged.tags == ["easy", "sums"]


@pytest.mark.parametrize(
    ("type", "section", "constraint"),
    [
        ("essay", "test", "ck_question_revisions_type"),
        ("true_false", "design", "ck_question_revisions_section"),
    ],
)
def test_rejects_an_unknown_type_or_section(
    db_session: Session, topic: Topic, type: str, section: str, constraint: str
) -> None:
    db_session.add(revision(topic, type=type, section=section))
    with pytest.raises(IntegrityError, match=constraint):
        db_session.flush()


def test_rejects_a_repeated_revision_number(db_session: Session, topic: Topic) -> None:
    db_session.add_all([revision(topic, number=1), revision(topic, number=2)])
    db_session.flush()
    db_session.add(revision(topic, number=2))
    with pytest.raises(IntegrityError, match="uq_question_revisions_question_id"):
        db_session.flush()
