from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from features.get_question_bank.handler import BankChoice, BankQuestion, QuestionBank
from shared.models import BankPublication, Question, QuestionRevision, Topic


def load_version(session: Session) -> str | None:
    return session.scalar(
        select(BankPublication.version).order_by(BankPublication.id.desc()).limit(1)
    )


def load_bank(session: Session, version: str) -> QuestionBank:
    topics = session.scalars(
        select(Topic.path).where(Topic.retired_at.is_(None)).order_by(Topic.position)
    )
    # One row per question: its latest revision.
    rows = session.execute(
        select(Question.tags, QuestionRevision, Topic.path, Topic.position)
        .join(QuestionRevision, QuestionRevision.question_id == Question.id)
        .join(Topic, Topic.id == QuestionRevision.topic_id)
        .where(Question.retired_at.is_(None))
        .ext(distinct_on(Question.id))
        .order_by(Question.id, QuestionRevision.number.desc())
    ).all()
    # Sorted here, because DISTINCT ON needs the query itself to sort by question first.
    rows = sorted(rows, key=lambda row: (row.position, row.QuestionRevision.question_id))
    return QuestionBank(
        version=version,
        topics=tuple(tuple(path) for path in topics),
        questions=tuple(
            _question(revision, path, tags) for tags, revision, path, _position in rows
        ),
    )


def _question(revision: QuestionRevision, topic: list[str], tags: list[str]) -> BankQuestion:
    return BankQuestion(
        id=revision.question_id,
        revision_id=revision.id,
        type=revision.type,
        section=revision.section,
        topic=tuple(topic),
        prompt=revision.prompt,
        choices=tuple(BankChoice(c["id"], c["text"], c["correct"]) for c in revision.choices),
        tags=tuple(tags),
    )
