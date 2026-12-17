"""Check the content files, and work out how to bring the database in line with them.

`validate_content` turns the finished questions into a question bank, or a list of errors.
`ImportQuestions` then syncs that bank into the database. Drafts are left out of both, and
`review_drafts` reports on them.

Everything here is pure: the adapter reads the files and passes in the database functions.
"""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass
from typing import Any, Literal, get_args

from features.import_questions.schema import (
    ChoiceEntry,
    Problem,
    QuestionEntry,
    TopicPath,
    read_questions,
)
from shared.result import Err, Ok, Result

QUESTIONS_FOLDER = "questions"
TAGS_FILE = "tags.txt"

KEBAB_CASE = r"[a-z0-9]+(-[a-z0-9]+)*"
QUESTION_ID_MAX_LENGTH = 80
TAG_MAX_LENGTH = 40
MAX_TOPIC_DEPTH = 4
# The fewest and most choices each type may have.
CHOICE_LIMITS = {"single_choice": (4, 4), "multiple_select": (4, 10)}
NO_QUESTION = "there is no question here. Is its `Q:` line missing or empty?"

QuestionType = Literal["single_choice", "multiple_select", "true_false"]
ExamSection = Literal["build", "test", "deploy", "monitor"]
TYPES: dict[str, QuestionType] = {name: name for name in get_args(QuestionType)}
SECTIONS: dict[str, ExamSection] = {name: name for name in get_args(ExamSection)}


@dataclass(frozen=True)
class ContentProblem:
    file: str  # relative to the content folder
    line: int | None  # None if it's about the whole file
    message: str


@dataclass(frozen=True)
class Topic:
    path: TopicPath
    position: int


@dataclass(frozen=True)
class Choice:
    id: int
    text: str
    correct: bool


@dataclass(frozen=True)
class Question:
    id: str
    type: QuestionType
    section: ExamSection
    topic: TopicPath
    prompt: str
    choices: tuple[Choice, ...]
    sources: tuple[str, ...]
    tags: tuple[str, ...]  # sorted, and not part of content_hash
    content_hash: str


@dataclass(frozen=True)
class Bank:
    topics: tuple[Topic, ...]  # those with questions, and the topics above them
    approved_tags: tuple[str, ...]  # every tag questions may use, whether or not one does
    questions: tuple[Question, ...]


def validate_content(
    tags_text: str, question_files: dict[str, str]
) -> Result[Bank, list[ContentProblem]]:
    """Check every finished question, and return the question bank or every error found.

    The keys of `question_files` are paths relative to the content folder.
    """
    approved_tags, errors = _read_tags(tags_text)
    headings: list[TopicPath] = []
    finished: list[tuple[str, QuestionEntry]] = []
    for file, text in sorted(question_files.items()):
        content = read_questions(text)
        headings += content.topics
        finished += [(file, entry) for entry in content.questions if not entry.is_draft]
        errors += _in_file(file, content.problems)

    parents = {entry.topic[:n] for _, entry in finished for n in range(1, len(entry.topic))}
    place_of: dict[str, str] = {}
    for file, entry in finished:
        errors += _in_file(file, entry.problems)
        messages = list(_question_errors(entry, approved_tags, parents))
        question_id = entry.details.get("id", "")
        if question_id in place_of:
            messages.append(f"`id` is already used in {place_of[question_id]}")
        elif question_id:
            place_of[question_id] = f"{file}:{entry.line}"
        errors += [ContentProblem(file, entry.line, message) for message in messages]

    if not finished:
        # Most likely a wrong folder. Importing it would retire every question.
        errors.append(ContentProblem(QUESTIONS_FOLDER, None, "there are no finished questions"))
    if errors:
        return Err(sorted(errors, key=lambda error: (error.file, error.line or 0)))

    published = parents | {entry.topic for _, entry in finished}
    # A topic can have headings in several places. The first one gives its position.
    paths = [path for path in dict.fromkeys(headings) if path in published]
    position_of = {path: position for position, path in enumerate(paths)}
    entries = sorted((entry for _, entry in finished), key=lambda e: position_of[e.topic])
    return Ok(
        Bank(
            topics=tuple(Topic(path, position) for path, position in position_of.items()),
            approved_tags=approved_tags,
            questions=tuple(_normalize(entry) for entry in entries),
        )
    )


@dataclass(frozen=True)
class DraftReport:
    counts: dict[TopicPath, int]
    hints: list[ContentProblem]


def review_drafts(question_files: dict[str, str]) -> DraftReport:
    """Count the questions that have yet to be finished, and find likely slips in them.

    These are only hints. A draft never stops an import.
    """
    counts: Counter[TopicPath] = Counter()
    hints: list[ContentProblem] = []
    for file, text in sorted(question_files.items()):
        for entry in read_questions(text).questions:
            if entry.is_draft:
                counts[entry.topic] += 1
                hints += _in_file(file, _draft_hints(entry))
    return DraftReport(dict(counts), hints)


@dataclass(frozen=True)
class CurrentTopic:
    position: int
    retired: bool


@dataclass(frozen=True)
class CurrentQuestion:
    tags: tuple[str, ...]  # sorted
    retired: bool
    revision: int  # the latest revision's number
    content_hash: str  # the latest revision's


@dataclass(frozen=True)
class CurrentState:
    """What the database holds before an import, including everything retired."""

    topics: dict[TopicPath, CurrentTopic]
    questions: dict[str, CurrentQuestion]
    version: str | None  # None if no bank was ever published


@dataclass(frozen=True)
class NewRevision:
    question_id: str
    number: int


@dataclass(frozen=True)
class SyncPlan:
    """The changes that bring the database in line with the files.

    A question can be in several lists. A restored one may also have new tags or a new revision.
    """

    add_topics: tuple[Topic, ...]
    reorder_topics: tuple[Topic, ...]  # with their new positions
    retire_topics: tuple[TopicPath, ...]
    restore_topics: tuple[TopicPath, ...]
    add_questions: tuple[str, ...]  # each also needs its first revision
    add_revisions: tuple[NewRevision, ...]  # for questions the database already has
    retag_questions: tuple[str, ...]
    retire_questions: tuple[str, ...]
    restore_questions: tuple[str, ...]
    new_version: str | None  # None if the bank is the same as the published one


class ImportQuestions:
    def __init__(
        self,
        lock: Callable[[], None],
        load_current_state: Callable[[], CurrentState],
        apply_plan: Callable[[SyncPlan, Bank], None],
    ) -> None:
        self._lock = lock
        self._load_current_state = load_current_state
        self._apply_plan = apply_plan

    def __call__(self, bank: Bank) -> SyncPlan:
        # Lock before loading. Otherwise two imports could both plan from the same old state.
        self._lock()
        plan = plan_sync(bank, self._load_current_state())
        self._apply_plan(plan, bank)
        return plan


def plan_sync(bank: Bank, current: CurrentState) -> SyncPlan:
    topic_paths = {topic.path for topic in bank.topics}
    old_topics = [(topic, current.topics.get(topic.path)) for topic in bank.topics]
    question_ids = {question.id for question in bank.questions}
    old_questions = [(question, current.questions.get(question.id)) for question in bank.questions]
    version = bank_version(bank)
    return SyncPlan(
        add_topics=tuple(topic for topic, old in old_topics if old is None),
        reorder_topics=tuple(
            topic for topic, old in old_topics if old and old.position != topic.position
        ),
        retire_topics=tuple(
            path
            for path, old in current.topics.items()
            if path not in topic_paths and not old.retired
        ),
        restore_topics=tuple(topic.path for topic, old in old_topics if old and old.retired),
        add_questions=tuple(question.id for question, old in old_questions if old is None),
        add_revisions=tuple(
            NewRevision(question.id, old.revision + 1)
            for question, old in old_questions
            if old and old.content_hash != question.content_hash
        ),
        retag_questions=tuple(
            question.id for question, old in old_questions if old and old.tags != question.tags
        ),
        retire_questions=tuple(
            question_id
            for question_id, old in current.questions.items()
            if question_id not in question_ids and not old.retired
        ),
        restore_questions=tuple(
            question.id for question, old in old_questions if old and old.retired
        ),
        new_version=None if version == current.version else version,
    )


def bank_version(bank: Bank) -> str:
    """Depends only on the content, so it is the same in every environment."""
    content = {
        "topics": [topic.path for topic in bank.topics],
        # content_hash leaves tags out, and browsers must download the bank again when they change.
        "questions": sorted((q.id, q.content_hash, q.tags) for q in bank.questions),
    }
    return _sha256(content)[:16]


def _sha256(content: Any) -> str:
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _in_file(file: str, problems: list[Problem]) -> list[ContentProblem]:
    return [ContentProblem(file, problem.line, problem.message) for problem in problems]


# --- Tags ---


def _read_tags(text: str) -> tuple[tuple[str, ...], list[ContentProblem]]:
    """One tag per line. Whatever follows a `#` is a comment."""
    tags: list[str] = []
    errors: list[ContentProblem] = []
    for number, line in enumerate(text.split("\n"), start=1):
        tag = line.partition("#")[0].strip()
        if not tag:
            continue
        if tag in tags:
            errors.append(ContentProblem(TAGS_FILE, number, f"{tag!r} is listed twice"))
        elif problem := _name_problem(tag, TAG_MAX_LENGTH):
            errors.append(ContentProblem(TAGS_FILE, number, f"{tag!r} {problem}"))
        tags.append(tag)
    return tuple(tags), errors


def _name_problem(name: str, max_length: int) -> str | None:
    if len(name) > max_length:
        return f"is longer than {max_length} characters"
    if not re.fullmatch(KEBAB_CASE, name):
        return "can only have lowercase letters, numbers and single hyphens between them"
    return None


# --- Questions ---


def _question_errors(
    entry: QuestionEntry, approved_tags: Collection[str], parents: Collection[TopicPath]
) -> Iterator[str]:
    if not entry.text:
        yield NO_QUESTION
    elif entry.is_fact:
        yield "`F:` is for a draft. A finished question starts with `Q:`"

    if not entry.topic:
        yield "it needs a heading above it, which names its topic"
    elif len(entry.topic) > MAX_TOPIC_DEPTH:
        yield f"its heading can have at most {MAX_TOPIC_DEPTH} `#`"
    elif entry.topic in parents:
        yield f"{entry.topic[-1]!r} has subtopics with questions, so it can't have its own"

    question_type = _type_of(entry)
    if question_type not in TYPES:
        yield f"`type` must be {_one_of(TYPES)}"
    yield from _choice_errors(question_type, entry.choices)

    question_id, section = entry.details.get("id"), entry.details.get("section")
    if question_id is None or section is None:
        missing = "id" if question_id is None else "section"
        both = "A finished question has an `id` and a `section`, and a draft has neither"
        yield f"`{missing}` is missing. {both}"
    if question_id is not None and (problem := _name_problem(question_id, QUESTION_ID_MAX_LENGTH)):
        yield f"`id` {problem}"
    if section is not None and section not in SECTIONS:
        yield f"`section` must be {_one_of(SECTIONS)}"
    if not any(entry.sources):
        yield "it needs at least one `source`"
    for tag in _tags_of(entry):
        if tag not in approved_tags:
            yield f"the tag {tag!r} is not in {TAGS_FILE}"


def _choice_errors(question_type: str, choices: list[ChoiceEntry]) -> Iterator[str]:
    count, right = len(choices), sum(choice.correct for choice in choices)
    if question_type == "true_false":
        if right != 1 or not _is_true_false(choices):
            yield "a true_false question needs one right answer, `A: True` or `A: False`"
        return
    if question_type in CHOICE_LIMITS:
        fewest, most = CHOICE_LIMITS[question_type]
        if not fewest <= count <= most:
            needed = f"exactly {most}" if fewest == most else f"{fewest} to {most}"
            yield f"a {question_type} question needs {needed} answers in all, but has {count}"
        if question_type == "single_choice" and count and right != 1:
            hint = ". If that's right, add `type: multiple_select`" if right > 1 else ""
            yield f"a single_choice question needs exactly one `A:`, but has {right}{hint}"
        if question_type == "multiple_select" and count and right == 0:
            yield "a multiple_select question needs at least one `A:`"
        if question_type == "multiple_select" and count and right == count:
            yield "a multiple_select question needs at least one `W:`"
    texts = [choice.text for choice in choices]
    if "" in texts:
        yield "one of its answers is empty"
    for text in dict.fromkeys(text for text in texts if text and texts.count(text) > 1):
        yield f"two answers have the same text: {text!r}"


def _draft_hints(entry: QuestionEntry) -> list[Problem]:
    messages: list[str] = []
    if not entry.text:
        messages.append(NO_QUESTION)
    elif not entry.is_fact and not any(choice.correct for choice in entry.choices):
        messages.append("this question has no answer yet")
    if any(not choice.text for choice in entry.choices):
        messages.append("one of its answers is empty")
    hints = [Problem(entry.line, message) for message in messages]
    return sorted([*hints, *entry.problems, *entry.hints], key=lambda hint: hint.line)


def _type_of(entry: QuestionEntry) -> str:
    """Only a multiple_select question has to name its type.

    Going by its number of right answers instead would hide a missing `Q:` line. The answers below
    it then belong to the question above, which could pass for a multiple_select question.
    """
    usual = "true_false" if _is_true_false(entry.choices) else "single_choice"
    return entry.details.get("type", usual)


def _is_true_false(choices: list[ChoiceEntry]) -> bool:
    texts = [_bare(choice) for choice in choices]
    return texts in (["true"], ["false"], ["true", "false"], ["false", "true"])


def _bare(choice: ChoiceEntry) -> str:
    return choice.text.removesuffix(".").lower()


def _tags_of(entry: QuestionEntry) -> list[str]:
    tags = (tag.strip() for tag in entry.details.get("tags", "").split(","))
    return sorted({tag for tag in tags if tag})


def _one_of(names: Collection[str]) -> str:
    *others, last = names
    return f"{', '.join(others)} or {last}"


def _normalize(entry: QuestionEntry) -> Question:
    question_type, section = TYPES[_type_of(entry)], SECTIONS[entry.details["section"]]
    if question_type == "true_false":
        is_true = any(choice.correct and _bare(choice) == "true" for choice in entry.choices)
        choices = (Choice(0, "True", is_true), Choice(1, "False", not is_true))
    else:
        choices = tuple(
            Choice(position, choice.text, choice.correct)
            for position, choice in enumerate(entry.choices)
        )
    sources = [source for source in entry.sources if source]
    # Any change to these fields gives a new hash, which the import saves as a new revision.
    # Changing this format would give every question a new revision. Tags are left out on
    # purpose: they help people find a question, but don't change what it asks.
    hashed = {
        "type": question_type,
        "section": section,
        "topic": entry.topic,
        "prompt": entry.text,
        "choices": [{"id": c.id, "text": c.text, "correct": c.correct} for c in choices],
        "sources": sources,
    }
    return Question(
        id=entry.details["id"],
        type=question_type,
        section=section,
        topic=entry.topic,
        prompt=entry.text,
        choices=choices,
        sources=tuple(sources),
        tags=tuple(_tags_of(entry)),
        content_hash=_sha256(hashed),
    )
