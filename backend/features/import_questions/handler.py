"""Check the content files, and work out how to bring the database in line with them.

`validate_content` turns the files into a normalized question bank, or a list of errors.
`ImportQuestions` then syncs that bank into the database.

Everything here is pure: the adapter reads the files and passes in the database functions.
"""

import hashlib
import json
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import yaml
from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from features.import_questions.schema import (
    BROKEN_RULES,
    KEBAB_CASE,
    QUESTION_ID_MAX_LENGTH,
    ExamSection,
    Outline,
    QuestionEntry,
    QuestionFile,
    QuestionType,
    TagList,
    TopicNode,
)
from shared.result import Err, Ok, Result

OUTLINE_FILE = "topics.yaml"
TAGS_FILE = "tags.yaml"
MAX_OUTLINE_DEPTH = 4

type TopicPath = tuple[str, ...]


@dataclass(frozen=True)
class ContentError:
    file: str  # relative to the content folder
    question_id: str | None  # or its position, e.g. `questions[3]`, if it has no valid id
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
    topics: tuple[Topic, ...]
    approved_tags: tuple[str, ...]  # every tag questions may use, whether or not one does
    questions: tuple[Question, ...]


def validate_content(
    outline_yaml: str, tags_yaml: str, question_files: dict[str, str]
) -> Result[Bank, list[ContentError]]:
    """Check every file, and return the question bank or every error found.

    The keys of `question_files` are paths relative to `content/questions/`.
    """
    errors: list[ContentError] = []

    outline = _parse(Outline, OUTLINE_FILE, outline_yaml, errors).model
    nodes = list(_walk(outline.root)) if outline else []
    errors += _outline_errors(outline.root if outline else [], ())
    # None when the outline can't be read. Topics can't be checked against it then.
    is_leaf = {path: not node.children for path, node in nodes} if outline else None

    tag_list = _parse(TagList, TAGS_FILE, tags_yaml, errors).model
    # None when the list can't be read. Tags can't be checked against it then.
    allowed_tags = set(tag_list.root) if tag_list else None

    files: list[QuestionFile] = []
    first_use: dict[str, str] = {}
    for path, text in sorted(question_files.items()):
        file = f"questions/{path}"
        parsed = _parse(QuestionFile, file, text, errors)
        if parsed.model:
            files.append(parsed.model)
        # These checks use the raw data, so they run even if the file has other errors.
        errors += _topic_errors(file, path, _raw_topic(parsed.raw), is_leaf)
        errors += _duplicate_id_errors(file, _raw_questions(parsed.raw), first_use)
        errors += _unlisted_tag_errors(file, _raw_questions(parsed.raw), allowed_tags)

    if errors:
        return Err(errors)

    topics = tuple(Topic(path, position) for position, (path, _) in enumerate(nodes))
    position_of = {topic.path: topic.position for topic in topics}
    files.sort(key=lambda file: position_of[tuple(file.topic)])
    questions = tuple(
        _normalize(entry, tuple(file.topic)) for file in files for entry in file.questions
    )
    approved_tags = tuple(tag_list.root) if tag_list else ()
    return Ok(Bank(topics, approved_tags, questions))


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


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


# --- Outline and topics ---


def _walk(nodes: list[TopicNode], parent: TopicPath = ()) -> Iterator[tuple[TopicPath, TopicNode]]:
    """Every topic in the order it appears, so a parent comes before its children."""
    for node in nodes:
        path = (*parent, node.name)
        yield path, node
        yield from _walk(node.children, path)


def _outline_errors(siblings: list[TopicNode], parent: TopicPath) -> list[ContentError]:
    messages: list[str] = []
    name_of_slug: dict[str, str] = {}
    for node in siblings:
        topic = _show(parent + (node.name,))
        slug = slugify(node.name)
        if not slug:
            messages.append(f"{topic}: the name needs at least one letter a-z or number")
        elif name_of_slug.get(slug) == node.name:
            messages.append(f"{topic}: this topic is listed twice")
        elif slug in name_of_slug:
            messages.append(
                f"{topic}: the name is too similar to {name_of_slug[slug]!r}, "
                f"because both would use the file name {slug!r}"
            )
        name_of_slug.setdefault(slug, node.name)
        if len(parent) == MAX_OUTLINE_DEPTH:
            messages.append(f"{topic}: the outline can be at most {MAX_OUTLINE_DEPTH} levels deep")

    errors = [ContentError(OUTLINE_FILE, None, message) for message in messages]
    for node in siblings:
        errors += _outline_errors(node.children, (*parent, node.name))
    return errors


def _topic_errors(
    file: str, path: str, topic: TopicPath | None, is_leaf: dict[TopicPath, bool] | None
) -> list[ContentError]:
    if topic is None:
        return []
    if is_leaf is not None and topic not in is_leaf:
        return [ContentError(file, None, f"`topic` is not in {OUTLINE_FILE}: {_show(topic)}")]
    if is_leaf is not None and not is_leaf[topic]:
        message = f"`topic` has subtopics, so it can't have questions of its own: {_show(topic)}"
        return [ContentError(file, None, message)]
    expected = "/".join(slugify(name) for name in topic) + ".yaml"
    if path != expected:
        return [ContentError(file, None, f"for its `topic`, the file must be questions/{expected}")]
    return []


def _show(topic: TopicPath) -> str:
    return " → ".join(topic)


# --- Questions ---


def _duplicate_id_errors(
    file: str, raw_questions: list[Any], first_use: dict[str, str]
) -> list[ContentError]:
    """Also records each id in `first_use`, so later files are checked against it."""
    errors: list[ContentError] = []
    for question in raw_questions:
        question_id = _valid_id(question)
        if question_id is None:
            continue
        if question_id in first_use:
            message = f"`id` is already used in {first_use[question_id]}"
            errors.append(ContentError(file, question_id, message))
        first_use.setdefault(question_id, file)
    return errors


def _unlisted_tag_errors(
    file: str, raw_questions: list[Any], allowed: set[str] | None
) -> list[ContentError]:
    if allowed is None:
        return []
    errors: list[ContentError] = []
    for index, question in enumerate(raw_questions):
        tags = question.get("tags") if isinstance(question, dict) else None
        if not isinstance(tags, list):
            continue
        # A badly written tag already has an error of its own.
        written_well = (t for t in tags if isinstance(t, str) and re.fullmatch(KEBAB_CASE, t))
        for tag in dict.fromkeys(written_well):
            if tag not in allowed:
                message = f"the tag {tag!r} is not in {TAGS_FILE}"
                errors.append(ContentError(file, _name_question(question, index), message))
    return errors


def _normalize(entry: QuestionEntry, topic: TopicPath) -> Question:
    if entry.type == "true_false":
        choices = (Choice(0, "True", entry.answer is True), Choice(1, "False", not entry.answer))
    else:
        choices = tuple(
            Choice(position, choice.text, choice.correct)
            for position, choice in enumerate(entry.choices or [])
        )
    # Any change to these fields gives a new hash, which the import saves as a new revision.
    # Changing this format would give every question a new revision. Tags are left out on
    # purpose: they help people find a question, but don't change what it asks.
    hashed = {
        "type": entry.type,
        "section": entry.section,
        "topic": topic,
        "prompt": entry.prompt,
        "choices": [{"id": c.id, "text": c.text, "correct": c.correct} for c in choices],
        "sources": entry.sources,
    }
    return Question(
        id=entry.id,
        type=entry.type,
        section=entry.section,
        topic=topic,
        prompt=entry.prompt,
        choices=choices,
        sources=tuple(entry.sources),
        tags=tuple(sorted(entry.tags)),
        content_hash=_sha256(hashed),
    )


# --- Reading YAML and explaining what's wrong with it ---


@dataclass(frozen=True)
class _Parsed[M]:
    raw: Any
    model: M | None


def _parse[M: BaseModel](
    model: type[M], file: str, text: str, errors: list[ContentError]
) -> _Parsed[M]:
    """Read one file. Any problems are added to `errors`."""
    try:
        raw = yaml.safe_load(text)
    # ValueError: a value that looks like a date but isn't one, such as 2026-99-99.
    except (yaml.YAMLError, ValueError) as error:
        errors.append(ContentError(file, None, f"not valid YAML: {error}"))
        return _Parsed(None, None)
    try:
        return _Parsed(raw, model.model_validate(raw))
    except ValidationError as error:
        for details in error.errors():
            errors += _explain(file, raw, details)
        return _Parsed(raw, None)


def _raw_topic(raw: Any) -> TopicPath | None:
    topic = raw.get("topic") if isinstance(raw, dict) else None
    if not isinstance(topic, list) or not topic:
        return None
    if not all(isinstance(name, str) and name.strip() for name in topic):
        return None
    return tuple(name.strip() for name in topic)


def _raw_questions(raw: Any) -> list[Any]:
    questions = raw.get("questions") if isinstance(raw, dict) else None
    return questions if isinstance(questions, list) else []


def _valid_id(raw_question: Any) -> str | None:
    question_id = raw_question.get("id") if isinstance(raw_question, dict) else None
    if (
        isinstance(question_id, str)
        and len(question_id) <= QUESTION_ID_MAX_LENGTH
        and re.fullmatch(KEBAB_CASE, question_id)
    ):
        return question_id
    return None


def _name_question(raw_question: Any, index: int) -> str:
    return _valid_id(raw_question) or f"questions[{index}]"


def _explain(file: str, raw: Any, details: ErrorDetails) -> list[ContentError]:
    location = details["loc"]
    question_id = None
    prefix = ""
    match location:
        case ("questions", int(index), *rest):
            question_id = _name_question(_raw_questions(raw)[index], index)
            location = tuple(rest)
        case (int(index), *rest) if file == TAGS_FILE:
            prefix = f"tag {index + 1}: "
            location = tuple(rest)
        case (int(), *_):
            topic, location = _locate_topic(raw, location)
            prefix = f"{_show(topic)}: "

    if details["type"] == BROKEN_RULES:
        messages = details["ctx"]["problems"]
    else:
        where = _show_location(location)
        problem = _describe(details)
        messages = [f"{prefix}`{where}` {problem}" if where else f"{prefix}this {problem}"]
    return [ContentError(file, question_id, message) for message in messages]


def _locate_topic(
    raw: Any, location: tuple[int | str, ...]
) -> tuple[TopicPath, tuple[int | str, ...]]:
    """Split an outline location into the topic's path and the location within that topic."""
    path: list[str] = []
    while location and isinstance(location[0], int):
        node = raw[location[0]]
        name = node.get("name") if isinstance(node, dict) else None
        path.append(name if isinstance(name, str) and name else f"topic {location[0] + 1}")
        location = location[1:]
        if len(location) > 1 and location[0] == "children":
            raw, location = node["children"], location[1:]
    return tuple(path), location


def _show_location(location: tuple[int | str, ...]) -> str:
    shown = ""
    for part in location:
        shown += f"[{part}]" if isinstance(part, int) else f".{part}"
    return shown.removeprefix(".")


def _describe(details: ErrorDetails) -> str:
    value = details["input"]
    match details["type"]:
        case "missing":
            return "is missing"
        case "extra_forbidden":
            return "is not a known key. Check its spelling"
        case _ if value is None:
            return "has no value"
        case "string_type":
            return f"must be text, but YAML reads it as {_show_value(value)}. Put it in quotes"
        case "string_too_short":
            return "is empty"
        case "string_too_long":
            return f"is longer than {details['ctx']['max_length']} characters"
        case "string_pattern_mismatch":
            return "can only have lowercase letters, numbers and single hyphens between them"
        case "bool_type":
            return "must be true or false, without quotes"
        case "literal_error":
            return f"must be {details['ctx']['expected']}"
        case "list_type":
            return "must be a list"
        case "too_short":
            return "must list at least one item"
        case "model_type":
            return "must be made of `key: value` lines"
        case _:
            return f"is not valid: {details['msg']}"


def _show_value(value: Any) -> str:
    match value:
        case bool():
            return f"the value {str(value).lower()}"
        case int() | float():
            return f"the number {value}"
        case dict():
            return "`key: value` pairs"
        case list():
            return "a list"
        case _:
            return f"a {type(value).__name__}"
