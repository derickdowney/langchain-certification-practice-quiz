from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from features.import_questions.handler import (
    Bank,
    CurrentQuestion,
    CurrentState,
    CurrentTopic,
    NewRevision,
    SyncPlan,
)
from features.import_questions.handler import Question as BankQuestion
from shared.models import BankPublication, Question, QuestionRevision, Topic

# Any fixed number works, as long as nothing else in this database locks the same one.
IMPORT_LOCK = 20_261_215


def lock_import(session: Session) -> None:
    """Wait for any other import to finish. The lock ends with this transaction."""
    session.execute(select(func.pg_advisory_xact_lock(IMPORT_LOCK)))


def load_current_state(session: Session) -> CurrentState:
    topics = session.execute(select(Topic.path, Topic.position, Topic.retired_at))
    questions = session.execute(
        select(
            Question.id,
            Question.tags,
            Question.retired_at,
            QuestionRevision.number,
            QuestionRevision.content_hash,
        )
        .join(QuestionRevision, QuestionRevision.question_id == Question.id)
        .ext(distinct_on(Question.id))
        .order_by(Question.id, QuestionRevision.number.desc())
    )
    return CurrentState(
        topics={
            tuple(path): CurrentTopic(position, retired=retired_at is not None)
            for path, position, retired_at in topics
        },
        questions={
            id: CurrentQuestion(tuple(sorted(tags)), retired_at is not None, number, content_hash)
            for id, tags, retired_at, number, content_hash in questions
        },
        version=session.scalar(
            select(BankPublication.version).order_by(BankPublication.id.desc()).limit(1)
        ),
    )


def apply_plan(session: Session, plan: SyncPlan, bank: Bank) -> None:
    """Make the changes in the plan. The caller commits."""
    _apply_to_topics(session, plan)
    _apply_to_questions(session, plan, bank)
    if plan.new_version:
        session.add(BankPublication(version=plan.new_version, question_count=len(bank.questions)))
    session.flush()


def _apply_to_topics(session: Session, plan: SyncPlan) -> None:
    session.add_all(Topic(path=list(t.path), position=t.position) for t in plan.add_topics)
    for topic in plan.reorder_topics:
        session.execute(
            update(Topic).where(Topic.path == list(topic.path)).values(position=topic.position)
        )
    for path in plan.retire_topics:
        session.execute(update(Topic).where(Topic.path == list(path)).values(retired_at=func.now()))
    for path in plan.restore_topics:
        session.execute(update(Topic).where(Topic.path == list(path)).values(retired_at=None))
    session.flush()


def _apply_to_questions(session: Session, plan: SyncPlan, bank: Bank) -> None:
    by_id = {question.id: question for question in bank.questions}
    session.add_all(Question(id=id, tags=list(by_id[id].tags)) for id in plan.add_questions)
    for id in plan.retag_questions:
        session.execute(update(Question).where(Question.id == id).values(tags=list(by_id[id].tags)))
    session.execute(
        update(Question).where(Question.id.in_(plan.retire_questions)).values(retired_at=func.now())
    )
    session.execute(
        update(Question).where(Question.id.in_(plan.restore_questions)).values(retired_at=None)
    )
    # The revisions point at the questions and topics, so those must be saved first.
    session.flush()

    topic_ids = {tuple(path): id for path, id in session.execute(select(Topic.path, Topic.id))}
    first = [NewRevision(id, number=1) for id in plan.add_questions]
    for new in (*first, *plan.add_revisions):
        question = by_id[new.question_id]
        session.add(_revision(question, new.number, topic_ids[question.topic]))


def _revision(question: BankQuestion, number: int, topic_id: int) -> QuestionRevision:
    return QuestionRevision(
        question_id=question.id,
        number=number,
        content_hash=question.content_hash,
        topic_id=topic_id,
        type=question.type,
        section=question.section,
        prompt=question.prompt,
        choices=[{"id": c.id, "text": c.text, "correct": c.correct} for c in question.choices],
        sources=list(question.sources),
    )
