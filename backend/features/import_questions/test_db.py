from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from features.import_questions.db import (
    IMPORT_LOCK,
    apply_plan,
    load_current_state,
    lock_import,
)
from features.import_questions.handler import Bank, ImportQuestions, SyncPlan, validate_content
from shared.models import BankPublication, Question, QuestionRevision, Topic
from shared.result import Ok


def bank(
    prompt: str = "1 + 1 is 2.", tags: str = "[easy]", outline: str = "[{name: Sums}]"
) -> Bank:
    file = f"""
topic: [Sums]
questions:
  - id: one-plus-one
    type: true_false
    section: test
    prompt: {prompt}
    answer: true
    sources: [a book]
    tags: {tags}
"""
    result = validate_content(outline, "[easy, hard]", {"sums.yaml": file})
    assert isinstance(result, Ok)
    return result.value


def bank_without_questions(outline: str = "[{name: Sums}]") -> Bank:
    result = validate_content(outline, "[]", {})
    assert isinstance(result, Ok)
    return result.value


def run_import(session: Session, bank: Bank) -> SyncPlan:
    plan = ImportQuestions(
        lock=lambda: lock_import(session),
        load_current_state=lambda: load_current_state(session),
        apply_plan=lambda plan, bank: apply_plan(session, plan, bank),
    )(bank)
    session.expire_all()
    return plan


def revisions(session: Session) -> list[QuestionRevision]:
    return list(session.scalars(select(QuestionRevision).order_by(QuestionRevision.number)))


def question(session: Session) -> Question:
    return session.get_one(Question, "one-plus-one")


def test_first_import_saves_everything(db_session: Session) -> None:
    plan = run_import(db_session, bank())

    topic = db_session.scalars(select(Topic)).one()
    assert (topic.path, topic.position, topic.retired_at) == (["Sums"], 0, None)
    assert question(db_session).tags == ["easy"]
    [revision] = revisions(db_session)
    assert (revision.number, revision.topic_id) == (1, topic.id)
    assert (revision.type, revision.section) == ("true_false", "test")
    assert (revision.prompt, revision.sources) == ("1 + 1 is 2.", ["a book"])
    assert revision.choices == [
        {"id": 0, "text": "True", "correct": True},
        {"id": 1, "text": "False", "correct": False},
    ]
    publication = db_session.scalars(select(BankPublication)).one()
    assert (publication.version, publication.question_count) == (plan.new_version, 1)


def test_second_import_changes_nothing(db_session: Session) -> None:
    run_import(db_session, bank())
    assert run_import(db_session, bank()) == SyncPlan((), (), (), (), (), (), (), (), (), None)
    assert len(revisions(db_session)) == 1
    assert db_session.scalar(select(func.count()).select_from(BankPublication)) == 1


def test_an_edit_adds_a_revision_and_keeps_the_old_one(db_session: Session) -> None:
    run_import(db_session, bank())
    run_import(db_session, bank(prompt="2 is 1 + 1."))
    assert [(r.number, r.prompt) for r in revisions(db_session)] == [
        (1, "1 + 1 is 2."),
        (2, "2 is 1 + 1."),
    ]

    # The next edit builds on the latest revision, even when it goes back to the first wording.
    run_import(db_session, bank())
    assert [r.number for r in revisions(db_session)] == [1, 2, 3]


def test_new_tags_need_no_revision(db_session: Session) -> None:
    run_import(db_session, bank())
    run_import(db_session, bank(tags="[hard, easy]"))
    assert question(db_session).tags == ["easy", "hard"]
    assert len(revisions(db_session)) == 1


def test_retires_and_restores_a_question(db_session: Session) -> None:
    first = run_import(db_session, bank())

    run_import(db_session, bank_without_questions())
    assert question(db_session).retired_at is not None

    restored = run_import(db_session, bank())
    assert question(db_session).retired_at is None
    assert len(revisions(db_session)) == 1
    # Publishing the same content again gives the same version.
    assert restored.new_version == first.new_version


def test_reorders_retires_and_restores_topics(db_session: Session) -> None:
    def topics() -> dict[str, tuple[int, bool]]:
        rows = db_session.scalars(select(Topic))
        return {row.path[0]: (row.position, row.retired_at is not None) for row in rows}

    run_import(db_session, bank_without_questions("[{name: A}, {name: B}]"))
    run_import(db_session, bank_without_questions("[{name: B}]"))
    assert topics() == {"A": (0, True), "B": (0, False)}

    run_import(db_session, bank_without_questions("[{name: B}, {name: A}]"))
    assert topics() == {"B": (0, False), "A": (1, False)}


def test_a_second_import_must_wait_for_the_lock(db_session: Session, db_engine: Engine) -> None:
    try_lock = select(func.pg_try_advisory_xact_lock(IMPORT_LOCK))
    lock_import(db_session)
    with db_engine.connect() as other:
        assert other.scalar(try_lock) is False
