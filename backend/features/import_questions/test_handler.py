import hashlib
import json
from dataclasses import replace
from typing import Any

import pytest

from features.import_questions.handler import (
    Bank,
    Choice,
    ContentError,
    CurrentQuestion,
    CurrentState,
    CurrentTopic,
    ImportQuestions,
    NewRevision,
    SyncPlan,
    Topic,
    bank_version,
    plan_sync,
    slugify,
    validate_content,
)
from shared.result import Err, Ok

OUTLINE = """
- name: Course
  children:
    - name: Basics
      children:
        - name: Sums
        - name: Colors & Shapes
    - name: Extras
"""

TAGS = "[arithmetic, colors, easy]"

SUMS = """
topic: [Course, Basics, Sums]
questions:
  - id: two-plus-two
    type: single_choice
    section: build
    prompt: |

      What is 2 + 2?
    choices:
      - text: "3"
      - text: " 4 "
        correct: true
      - text: "5"
      - text: "6"
    sources: [https://example.com/sums]
  - id: sums-are-fun
    type: true_false
    section: test
    prompt: 1 + 1 is 2.
    answer: true
    tags: [easy, arithmetic]
    sources: [a book]
"""

COLORS = """
topic: [Course, Basics, Colors & Shapes]
questions:
  - id: warm-colors
    type: multiple_select
    section: deploy
    prompt: Which are warm colors?
    choices:
      - {text: Red, correct: true}
      - {text: Orange, correct: true}
      - {text: Blue, correct: false}
      - {text: Green}
    sources: [a book, another book]
"""

SUMS_PATH = "course/basics/sums.yaml"
COLORS_PATH = "course/basics/colors-shapes.yaml"
SUMS_FILE = f"questions/{SUMS_PATH}"


def bank_of(outline: str, files: dict[str, str], tags: str = TAGS) -> Bank:
    match validate_content(outline, tags, files):
        case Ok(bank):
            return bank
        case Err(errors):
            pytest.fail(f"expected a valid bank, got {errors}")


def errors_of(outline: str, files: dict[str, str], tags: str = TAGS) -> list[ContentError]:
    match validate_content(outline, tags, files):
        case Ok():
            pytest.fail("expected errors, but the content is valid")
        case Err(errors):
            return errors


def edit(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"{old!r} must appear exactly once"
    return text.replace(old, new)


def choices_yaml(*correct: bool) -> str:
    """A `choices` value with one choice per argument."""
    return (
        "["
        + ", ".join(
            f"{{text: Choice {i}, correct: {str(c).lower()}}}" for i, c in enumerate(correct)
        )
        + "]"
    )


def question(**fields: str) -> str:
    """A file with one question, `q`. Each value is raw YAML, and "" leaves the field out."""
    defaults = {
        "id": "q",
        "type": "single_choice",
        "section": "build",
        "prompt": "What?",
        "choices": choices_yaml(True, False, False, False),
        "sources": "[a book]",
    }
    lines = [f"{key}: {value}" for key, value in (defaults | fields).items() if value]
    return "topic: [Course, Basics, Sums]\nquestions:\n  - " + "\n    ".join(lines) + "\n"


# --- Valid content ---


def test_normalizes_valid_content() -> None:
    bank = bank_of(OUTLINE, {COLORS_PATH: COLORS, SUMS_PATH: SUMS})

    assert bank.topics == (
        Topic(("Course",), 0),
        Topic(("Course", "Basics"), 1),
        Topic(("Course", "Basics", "Sums"), 2),
        Topic(("Course", "Basics", "Colors & Shapes"), 3),
        Topic(("Course", "Extras"), 4),
    )
    assert bank.approved_tags == ("arithmetic", "colors", "easy")
    # In outline order, although the colors file sorts first by name.
    assert [q.id for q in bank.questions] == ["two-plus-two", "sums-are-fun", "warm-colors"]

    single, true_false, multiple = bank.questions
    assert (single.type, single.section) == ("single_choice", "build")
    assert single.topic == ("Course", "Basics", "Sums")
    assert single.prompt == "What is 2 + 2?"
    assert single.choices == (
        Choice(0, "3", False),
        Choice(1, "4", True),
        Choice(2, "5", False),
        Choice(3, "6", False),
    )
    assert single.sources == ("https://example.com/sums",)
    assert true_false.choices == (Choice(0, "True", True), Choice(1, "False", False))
    assert single.tags == ()
    assert true_false.tags == ("arithmetic", "easy")  # sorted
    assert [c.correct for c in multiple.choices] == [True, True, False, False]


@pytest.mark.parametrize("count", [4, 10])
def test_multiple_select_takes_4_to_10_choices(count: int) -> None:
    choices = choices_yaml(True, *[False] * (count - 1))
    [q] = bank_of(OUTLINE, {SUMS_PATH: question(type="multiple_select", choices=choices)}).questions
    assert len(q.choices) == count


def test_a_false_answer_marks_false_as_correct() -> None:
    [q] = bank_of(
        OUTLINE, {SUMS_PATH: question(type="true_false", choices="", answer="false")}
    ).questions
    assert q.choices == (Choice(0, "True", False), Choice(1, "False", True))


def test_content_hash_is_the_sha256_of_the_canonical_json() -> None:
    [q] = bank_of(
        OUTLINE, {SUMS_PATH: question(type="true_false", choices="", answer="true")}
    ).questions
    canonical = json.dumps(
        {
            "choices": [
                {"correct": True, "id": 0, "text": "True"},
                {"correct": False, "id": 1, "text": "False"},
            ],
            "prompt": "What?",
            "section": "build",
            "sources": ["a book"],
            "topic": ["Course", "Basics", "Sums"],
            "type": "true_false",
        },
        separators=(",", ":"),
    )
    assert q.content_hash == hashlib.sha256(canonical.encode()).hexdigest()


@pytest.mark.parametrize(
    "change",
    [
        {"type": "multiple_select", "choices": choices_yaml(True, False, False, False)},
        {"section": "test"},
        {"prompt": "Why?"},
        {"choices": choices_yaml(False, True, False, False)},
        {"sources": "[another book]"},
    ],
)
def test_any_change_gives_a_new_hash(change: dict[str, str]) -> None:
    [before] = bank_of(OUTLINE, {SUMS_PATH: question()}).questions
    [after] = bank_of(OUTLINE, {SUMS_PATH: question(**change)}).questions
    assert before.content_hash != after.content_hash


def test_whitespace_around_text_does_not_change_the_hash() -> None:
    [before] = bank_of(OUTLINE, {SUMS_PATH: question()}).questions
    [after] = bank_of(OUTLINE, {SUMS_PATH: question(prompt='"  What?\\n"')}).questions
    assert before.content_hash == after.content_hash


def test_tags_do_not_change_the_hash() -> None:
    [before] = bank_of(OUTLINE, {SUMS_PATH: question()}).questions
    [after] = bank_of(OUTLINE, {SUMS_PATH: question(tags="[easy]")}).questions
    assert after.tags == ("easy",)
    assert before.content_hash == after.content_hash


def test_an_outline_without_questions_is_valid() -> None:
    assert bank_of(OUTLINE, {}).questions == ()


def test_slugify() -> None:
    assert slugify("Human in the Loop") == "human-in-the-loop"
    assert slugify("  C++ & `instructions.md`! ") == "c-instructions-md"


# --- The outline's rules ---


@pytest.mark.parametrize(
    ("outline", "message"),
    [
        pytest.param(
            "- name: A\n  children:\n    - {}", "A → topic 1: `name` is missing", id="name"
        ),
        pytest.param('- name: " "', "`name` is empty", id="empty name"),
        pytest.param("- name: 42", "`name` must be text, but YAML reads it as", id="number"),
        pytest.param("- name: '!!'", "at least one letter", id="name without letters"),
        pytest.param("- name: A\n  children: []", "A: `children` must list", id="no children"),
        pytest.param("- name: A\n  children:", "A: `children` has no value", id="null children"),
        pytest.param("- name: A\n- name: A", "A: this topic is listed twice", id="same name"),
        pytest.param("- name: C\n- name: C++", "C++: the name is too similar to 'C'", id="slug"),
        pytest.param(
            "[{name: A, children: [{name: B, children: [{name: C, children: "
            "[{name: D, children: [{name: E}]}]}]}]}]",
            "A → B → C → D → E: the outline can be at most 4 levels deep",
            id="depth",
        ),
        pytest.param("- nmae: A", "`nmae` is not a known key", id="unknown key"),
        pytest.param("- Sums", "topic 1: this must be made of `key: value`", id="not a mapping"),
        pytest.param("", "has no value", id="empty file"),
        pytest.param("- name: [", "not valid YAML", id="broken YAML"),
    ],
)
def test_outline_rules(outline: str, message: str) -> None:
    errors = errors_of(outline, {})
    assert {(e.file, e.question_id) for e in errors} == {("topics.yaml", None)}
    assert any(message in e.message for e in errors), errors


def test_the_same_name_is_allowed_under_different_parents() -> None:
    outline = "[{name: A, children: [{name: Module 1}]}, {name: B, children: [{name: Module 1}]}]"
    assert len(bank_of(outline, {}).topics) == 4


def test_four_levels_are_allowed() -> None:
    outline = "[{name: A, children: [{name: B, children: [{name: C, children: [{name: D}]}]}]}]"
    assert len(bank_of(outline, {}).topics) == 4


# --- The tag list's rules ---


@pytest.mark.parametrize(
    ("tags", "message"),
    [
        pytest.param("[easy, MCP]", "tag 2: this can only have lowercase letters", id="capitals"),
        pytest.param(f"[{'a' * 41}]", "tag 1: this is longer than 40 characters", id="too long"),
        pytest.param("[easy, 42]", "tag 2: this must be text", id="number"),
        pytest.param("[easy, colors, easy]", "the tag 'easy' is listed twice", id="twice"),
        pytest.param("easy", "this must be a list", id="not a list"),
        pytest.param("", "this has no value", id="empty file"),
        pytest.param("[", "not valid YAML", id="broken YAML"),
    ],
)
def test_tag_list_rules(tags: str, message: str) -> None:
    # The question's own tag isn't reported when the list can't be read.
    [error] = errors_of(OUTLINE, {SUMS_PATH: question(tags="[easy]")}, tags)
    assert (error.file, error.question_id) == ("tags.yaml", None)
    assert message in error.message


def test_the_tag_list_can_be_empty() -> None:
    assert bank_of(OUTLINE, {SUMS_PATH: question()}, tags="[]").questions[0].tags == ()


# --- The question files' rules ---


@pytest.mark.parametrize(
    ("path", "text", "message"),
    [
        pytest.param(
            SUMS_PATH, edit(SUMS, "Sums]", "Sumz]"), "not in topics.yaml: Course", id="topic"
        ),
        pytest.param(
            "course/basics.yaml",
            edit(SUMS, ", Sums]", "]"),
            "`topic` has subtopics",
            id="topic with subtopics",
        ),
        pytest.param(
            "course/sums.yaml", SUMS, f"the file must be questions/{SUMS_PATH}", id="file path"
        ),
        pytest.param(
            SUMS_PATH, question() + "author: me\n", "`author` is not a known key", id="key"
        ),
        pytest.param(SUMS_PATH, "questions: []", "`topic` is missing", id="no topic"),
        pytest.param(
            SUMS_PATH, "topic: [Course, Basics, Sums]", "`questions` is missing", id="none"
        ),
        pytest.param(
            SUMS_PATH,
            "{topic: [Course, Basics, Sums], questions: []}",
            "`questions` must list at least one item",
            id="empty questions",
        ),
        pytest.param(SUMS_PATH, "topic: [", "not valid YAML", id="broken YAML"),
        pytest.param(SUMS_PATH, "topic: 2026-99-99", "not valid YAML", id="impossible date"),
    ],
)
def test_question_file_rules(path: str, text: str, message: str) -> None:
    errors = errors_of(OUTLINE, {path: text})
    assert {(e.file, e.question_id) for e in errors} == {(f"questions/{path}", None)}
    assert any(message in e.message for e in errors), errors


# --- Each question's rules ---


TRUE_FALSE = {"type": "true_false", "choices": ""}


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        pytest.param({"type": "essay"}, "`type` must be 'single_choice'", id="type"),
        pytest.param({"section": "ship"}, "`section` must be 'build'", id="section"),
        pytest.param({"prompt": ""}, "`prompt` is missing", id="no prompt"),
        pytest.param({"prompt": '" "'}, "`prompt` is empty", id="empty prompt"),
        pytest.param({"prompt": "42"}, "`prompt` must be text, but YAML reads it", id="number"),
        pytest.param(
            {"choices": choices_yaml(True, False, False)},
            "exactly 4 choices, but has 3",
            id="single: 3",
        ),
        pytest.param(
            {"choices": choices_yaml(True, *[False] * 4)},
            "exactly 4 choices, but has 5",
            id="single: 5",
        ),
        pytest.param({"choices": ""}, "exactly 4 choices, but has 0", id="single: none"),
        pytest.param({"choices": choices_yaml(*[False] * 4)}, "but has 0", id="single: 0 correct"),
        pytest.param(
            {"choices": choices_yaml(True, True, False, False)}, "but has 2", id="single: 2 correct"
        ),
        pytest.param(
            {"type": "multiple_select", "choices": choices_yaml(True, False, False)},
            "4 to 10 choices, but has 3",
            id="multiple: 3",
        ),
        pytest.param(
            {"type": "multiple_select", "choices": choices_yaml(True, *[False] * 10)},
            "4 to 10 choices, but has 11",
            id="multiple: 11",
        ),
        pytest.param(
            {"type": "multiple_select", "choices": choices_yaml(*[False] * 4)},
            "at least one choice with `correct: true`",
            id="multiple: none correct",
        ),
        pytest.param(
            {"type": "multiple_select", "choices": choices_yaml(*[True] * 4)},
            "at least one choice that isn't correct",
            id="multiple: all correct",
        ),
        pytest.param(TRUE_FALSE, "needs `answer: true` or `answer: false`", id="no answer"),
        pytest.param(
            TRUE_FALSE | {"answer": '"yes"'}, "`answer` must be true or false", id="text answer"
        ),
        pytest.param(
            {"type": "true_false", "answer": "true"},
            "a true_false question can't have `choices`",
            id="true_false with choices",
        ),
        pytest.param({"answer": "true"}, "can't have `answer`", id="single with answer"),
        pytest.param(
            {"type": "multiple_select", "answer": "false"}, "can't have `answer`", id="multi answer"
        ),
        pytest.param(
            {"choices": "[{text: A, correct: true}, {text: ''}, {text: C}, {text: D}]"},
            "`choices[1].text` is empty",
            id="empty choice",
        ),
        pytest.param(
            {"choices": "[{text: A, correct: true}, {text: No}, {text: C}, {text: D}]"},
            "must be text, but YAML reads it as the value false. Put it in quotes",
            id="unquoted No",
        ),
        pytest.param(
            {"choices": "[{text: A, correct: true}, {text: 42}, {text: C}, {text: D}]"},
            "YAML reads it as the number 42. Put it in quotes",
            id="unquoted number",
        ),
        pytest.param(
            {"choices": "[{text: A, correct: true}, {text: B}, {text: ' B '}, {text: D}]"},
            "two choices have the same text: 'B'",
            id="same text",
        ),
        pytest.param(
            {"choices": "[{text: A, corect: true}, {text: B}, {text: C}, {text: D}]"},
            "`choices[0].corect` is not a known key",
            id="typo in a choice",
        ),
        pytest.param({"promt": "What?"}, "`promt` is not a known key", id="typo in a question"),
        pytest.param({"sources": ""}, "`sources` is missing", id="no sources"),
        pytest.param({"sources": "[]"}, "`sources` must list at least one", id="empty sources"),
        pytest.param({"sources": "['']"}, "`sources[0]` is empty", id="empty source"),
        pytest.param({"tags": "[esay]"}, "the tag 'esay' is not in tags.yaml", id="unlisted tag"),
        pytest.param({"tags": "[Easy]"}, "`tags[0]` can only have lowercase", id="tag capitals"),
        pytest.param({"tags": "[easy, easy]"}, "'easy' is listed twice", id="tag twice"),
        pytest.param({"tags": "easy"}, "`tags` must be a list", id="tags not a list"),
    ],
)
def test_question_rules(fields: dict[str, str], message: str) -> None:
    errors = errors_of(OUTLINE, {SUMS_PATH: question(**fields)})
    assert {(e.file, e.question_id) for e in errors} == {(SUMS_FILE, "q")}
    assert any(message in e.message for e in errors), errors


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "`id` is missing"),
        ("Two-Plus-Two", "`id` can only have lowercase letters"),
        ("two--plus", "`id` can only have lowercase letters"),
        ("a" * 81, "`id` is longer than 80 characters"),
        ("42", "`id` must be text"),
    ],
)
def test_a_question_without_a_valid_id_is_named_by_its_position(value: str, message: str) -> None:
    [error] = errors_of(OUTLINE, {SUMS_PATH: question(id=value)})
    assert (error.file, error.question_id) == (SUMS_FILE, "questions[0]")
    assert message in error.message


def test_an_id_of_80_characters_is_allowed() -> None:
    bank_of(OUTLINE, {SUMS_PATH: question(id="a" * 80)})


def test_ids_are_unique_across_files() -> None:
    files = {COLORS_PATH: edit(COLORS, "warm-colors", "two-plus-two"), SUMS_PATH: SUMS}
    assert errors_of(OUTLINE, files) == [
        ContentError(SUMS_FILE, "two-plus-two", f"`id` is already used in questions/{COLORS_PATH}")
    ]


# --- Collecting every error ---


def test_every_error_is_reported_at_once() -> None:
    broken = question(
        section="ship", prompt="", choices=choices_yaml(True, True), answer="true", tags="[hard]"
    )
    files = {
        "wrong/place.yaml": edit(broken, "id: q", "id: two-plus-two"),
        SUMS_PATH: SUMS,
    }
    errors = errors_of(OUTLINE + "- name: Course\n", files)
    messages = [e.message for e in errors]
    for expected in [
        "listed twice",
        "`section` must be",
        "`prompt` is missing",
        "exactly 4 choices, but has 2",
        "exactly one choice",
        "can't have `answer`",
        "the file must be",
        "`id` is already used",
        "the tag 'hard' is not in",
    ]:
        assert sum(expected in message for message in messages) == 1, (expected, messages)
    assert len(errors) == 9


def test_an_unreadable_outline_does_not_hide_the_files_errors() -> None:
    errors = errors_of("- nmae: A", {SUMS_PATH: question(section="ship")})
    assert [(e.file, e.question_id) for e in errors] == [
        ("topics.yaml", None),
        ("topics.yaml", None),
        (SUMS_FILE, "q"),
    ]


# --- Syncing into the database ---

EMPTY = CurrentState(topics={}, questions={}, version=None)
NO_CHANGES = SyncPlan((), (), (), (), (), (), (), (), (), None)
FILES = {SUMS_PATH: SUMS, COLORS_PATH: COLORS}


def state_of(bank: Bank, retired: tuple[str, ...] = ()) -> CurrentState:
    """The database after a first import of `bank`, with some questions since retired."""
    return CurrentState(
        topics={topic.path: CurrentTopic(topic.position, retired=False) for topic in bank.topics},
        questions={
            q.id: CurrentQuestion(q.tags, q.id in retired, revision=1, content_hash=q.content_hash)
            for q in bank.questions
        },
        version=bank_version(bank),
    )


def test_plan_for_an_empty_database_adds_everything() -> None:
    bank = bank_of(OUTLINE, FILES)
    assert plan_sync(bank, EMPTY) == replace(
        NO_CHANGES,
        add_topics=bank.topics,
        add_questions=("two-plus-two", "sums-are-fun", "warm-colors"),
        new_version=bank_version(bank),
    )


def test_plan_is_empty_when_nothing_changed() -> None:
    bank = bank_of(OUTLINE, FILES)
    assert plan_sync(bank, state_of(bank)) == NO_CHANGES


@pytest.mark.parametrize(
    ("edits", "expected"),
    [
        ({"1 + 1 is 2.": "2 is 1 + 1."}, {"add_revisions": (NewRevision("sums-are-fun", 2),)}),
        ({"[easy, arithmetic]": "[easy]"}, {"retag_questions": ("sums-are-fun",)}),
        (
            {"1 + 1 is 2.": "2 is 1 + 1.", "[easy, arithmetic]": "[easy]"},
            {
                "add_revisions": (NewRevision("sums-are-fun", 2),),
                "retag_questions": ("sums-are-fun",),
            },
        ),
    ],
    ids=["prompt", "tags", "both"],
)
def test_plan_for_an_edited_question(edits: dict[str, str], expected: dict[str, Any]) -> None:
    sums = SUMS
    for old, new in edits.items():
        sums = edit(sums, old, new)
    before, after = bank_of(OUTLINE, FILES), bank_of(OUTLINE, FILES | {SUMS_PATH: sums})

    assert bank_version(after) != bank_version(before)
    assert plan_sync(after, state_of(before)) == replace(
        NO_CHANGES, **expected, new_version=bank_version(after)
    )


def test_plan_retires_a_removed_question_only_once() -> None:
    before, after = bank_of(OUTLINE, FILES), bank_of(OUTLINE, {SUMS_PATH: SUMS})
    plan = plan_sync(after, state_of(before))
    assert plan == replace(
        NO_CHANGES, retire_questions=("warm-colors",), new_version=bank_version(after)
    )

    already_retired = replace(
        state_of(before, retired=("warm-colors",)), version=bank_version(after)
    )
    assert plan_sync(after, already_retired) == NO_CHANGES


def test_plan_restores_a_question_that_came_back() -> None:
    bank = bank_of(OUTLINE, FILES)
    current = state_of(bank, retired=("warm-colors",))
    assert plan_sync(bank, current) == replace(NO_CHANGES, restore_questions=("warm-colors",))

    changed = bank_of(OUTLINE, FILES | {COLORS_PATH: edit(COLORS, "Which are", "Name the")})
    assert plan_sync(changed, current) == replace(
        NO_CHANGES,
        restore_questions=("warm-colors",),
        add_revisions=(NewRevision("warm-colors", 2),),
        new_version=bank_version(changed),
    )


def test_plan_for_a_question_moved_to_another_topic() -> None:
    moved = edit(COLORS, "[Course, Basics, Colors & Shapes]", "[Course, Extras]")
    before = bank_of(OUTLINE, FILES)
    after = bank_of(OUTLINE, {SUMS_PATH: SUMS, "course/extras.yaml": moved})
    assert plan_sync(after, state_of(before)) == replace(
        NO_CHANGES,
        add_revisions=(NewRevision("warm-colors", 2),),
        new_version=bank_version(after),
    )


def test_plan_for_a_changed_outline() -> None:
    before = bank_of("[{name: A}, {name: B}, {name: C}]", {})
    after = bank_of("[{name: B}, {name: A}, {name: D}]", {})
    assert plan_sync(after, state_of(before)) == replace(
        NO_CHANGES,
        add_topics=(Topic(("D",), 2),),
        reorder_topics=(Topic(("B",), 0), Topic(("A",), 1)),
        retire_topics=(("C",),),
        new_version=bank_version(after),
    )


def test_plan_restores_a_topic_that_came_back() -> None:
    bank = bank_of("[{name: A}]", {})
    current = replace(state_of(bank), topics={("A",): CurrentTopic(position=3, retired=True)})
    assert plan_sync(bank, current) == replace(
        NO_CHANGES, restore_topics=(("A",),), reorder_topics=(Topic(("A",), 0),)
    )


def test_bank_version_depends_only_on_the_content() -> None:
    version = bank_version(bank_of(OUTLINE, FILES))
    assert len(version) == 16
    assert version == bank_version(bank_of(OUTLINE, dict(reversed(FILES.items()))))
    # An approved tag that no question has changes nothing for browsers.
    assert version == bank_version(bank_of(OUTLINE, FILES, "[arithmetic, colors, easy, new]"))


def test_import_locks_before_it_loads_and_applies() -> None:
    bank = bank_of(OUTLINE, FILES)
    calls: list[object] = []

    def load() -> CurrentState:
        calls.append("load")
        return EMPTY

    plan = ImportQuestions(
        lock=lambda: calls.append("lock"),
        load_current_state=load,
        apply_plan=lambda plan, bank: calls.append((plan, bank)),
    )(bank)

    assert plan == plan_sync(bank, EMPTY)
    assert calls == ["lock", "load", (plan, bank)]
