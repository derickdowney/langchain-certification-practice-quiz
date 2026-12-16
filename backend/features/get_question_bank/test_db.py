from datetime import UTC, datetime

from sqlalchemy.orm import Session

from features.get_question_bank.db import load_bank, load_version
from features.get_question_bank.handler import BankChoice, BankQuestion
from shared.models import BankPublication, Question, QuestionRevision, Topic

RETIRED = datetime(2026, 1, 1, tzinfo=UTC)


def add_topic(
    session: Session, *path: str, position: int, retired_at: datetime | None = None
) -> Topic:
    topic = Topic(path=list(path), position=position, retired_at=retired_at)
    session.add(topic)
    session.flush()
    return topic


def add_question(
    session: Session,
    id: str,
    topic: Topic,
    prompts: tuple[str, ...] = ("True?",),
    tags: tuple[str, ...] = (),
    retired_at: datetime | None = None,
) -> list[QuestionRevision]:
    """Add a question with one revision per prompt."""
    session.add(Question(id=id, tags=list(tags), retired_at=retired_at))
    session.flush()
    revisions = [
        QuestionRevision(
            question_id=id,
            number=number,
            content_hash=f"hash-{number}",
            topic_id=topic.id,
            type="true_false",
            section="test",
            prompt=prompt,
            choices=[
                {"id": 0, "text": "True", "correct": True},
                {"id": 1, "text": "False", "correct": False},
            ],
            sources=["a book"],
        )
        for number, prompt in enumerate(prompts, start=1)
    ]
    session.add_all(revisions)
    session.flush()
    return revisions


def publish(session: Session, version: str) -> None:
    session.add(BankPublication(version=version, question_count=0))
    session.flush()


def test_no_version_before_the_first_publication(db_session: Session) -> None:
    assert load_version(db_session) is None


def test_latest_publication_wins_even_when_a_version_comes_back(db_session: Session) -> None:
    for version in ("a", "b"):
        publish(db_session, version)
    assert load_version(db_session) == "b"
    publish(db_session, "a")
    assert load_version(db_session) == "a"


def test_question_has_its_latest_revision_and_its_tags(db_session: Session) -> None:
    topic = add_topic(db_session, "Course", "Sums", position=0)
    # More than nine revisions, so that sorting the numbers as text would fail.
    prompts = tuple(f"Prompt {number}" for number in range(1, 11))
    latest = add_question(db_session, "one", topic, prompts, tags=("easy", "sums"))[-1]

    bank = load_bank(db_session, "v1")

    assert bank.version == "v1"
    assert bank.questions == (
        BankQuestion(
            id="one",
            revision_id=latest.id,
            type="true_false",
            section="test",
            topic=("Course", "Sums"),
            prompt="Prompt 10",
            choices=(BankChoice(0, "True", True), BankChoice(1, "False", False)),
            tags=("easy", "sums"),
        ),
    )


def test_topics_and_questions_are_in_course_order(db_session: Session) -> None:
    last = add_topic(db_session, "Course", "A", position=2)
    first = add_topic(db_session, "Course", "Z", position=1)
    add_topic(db_session, "Course", position=0)
    add_question(db_session, "a", last)
    add_question(db_session, "c", first)
    add_question(db_session, "b", first)

    bank = load_bank(db_session, "v1")

    assert bank.topics == (("Course",), ("Course", "Z"), ("Course", "A"))
    assert [question.id for question in bank.questions] == ["b", "c", "a"]


def test_retired_topics_and_questions_are_left_out(db_session: Session) -> None:
    topic = add_topic(db_session, "Course", position=0)
    add_topic(db_session, "Old course", position=1, retired_at=RETIRED)
    add_question(db_session, "kept", topic)
    add_question(db_session, "dropped", topic, retired_at=RETIRED)

    bank = load_bank(db_session, "v1")

    assert bank.topics == (("Course",),)
    assert [question.id for question in bank.questions] == ["kept"]
