import hashlib
import json
from dataclasses import replace
from typing import Any

import pytest

from features.import_questions.handler import (
    NO_QUESTION,
    Bank,
    Choice,
    ContentProblem,
    CurrentQuestion,
    CurrentState,
    CurrentTopic,
    DraftReport,
    ImportQuestions,
    NewRevision,
    Question,
    SyncPlan,
    Topic,
    bank_version,
    plan_sync,
    review_drafts,
    validate_content,
)
from shared.result import Err, Ok

TAGS = "arithmetic\ncolors\neasy\n"

SUMS = """\
# Course

## Basics

### Sums

Q:   What is 2 + 2?
W: 3
A: 4
W: 5
W: 6
id: two-plus-two
section: build
source: https://example.com/sums

Q: 1 + 1 is 2.
A: True
id: sums-are-fun
section: test
tags: easy, arithmetic
source: a book
"""

COLORS = """\
# Course

## Basics

### Colors & Shapes

Q: Which are warm colors?
A: Red
A: Orange
W: Blue
W: Green
id: warm-colors
type: multiple_select
section: deploy
source: a book
source: another book
"""

# A question without its wrong answers, and a fact to write a question about.
DRAFTS = """\
# Course

## Extras

Q: What is the sky's color?
A: Blue

F: Grass is green.
"""

SUMS_FILE = "questions/1-sums.md"
COLORS_FILE = "questions/2-colors.md"
DRAFTS_FILE = "questions/3-drafts.md"
FILES = {SUMS_FILE: SUMS, COLORS_FILE: COLORS}


def bank_of(files: dict[str, str], tags: str = TAGS) -> Bank:
    match validate_content(tags, files):
        case Ok(bank):
            return bank
        case Err(errors):
            pytest.fail(f"expected a valid bank, got {errors}")


def errors_of(files: dict[str, str], tags: str = TAGS) -> list[ContentProblem]:
    match validate_content(tags, files):
        case Ok():
            pytest.fail("expected errors, but the content is valid")
        case Err(errors):
            return errors


def edit(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"{old!r} must appear exactly once"
    return text.replace(old, new)


def answers(right: int, wrong: int) -> str:
    lines = [f"A: Right {i}" for i in range(right)] + [f"W: Wrong {i}" for i in range(wrong)]
    return "\n".join(lines)


def question(
    prompt: str = "Q: What?", answers: str = answers(1, 3), heading: str = "# Topic", **details: str
) -> str:
    """A file with one finished question, on line 3. A detail that is "" is left out."""
    details = {"id": "q", "section": "build", "source": "a book"} | details
    lines = [f"{name}: {value}" for name, value in details.items() if value]
    return "\n".join([heading, "", prompt, answers, *lines, ""])


def one(text: str) -> Question:
    [only] = bank_of({"questions/one.md": text}).questions
    return only


# --- Finished questions ---


def test_normalizes_finished_questions() -> None:
    bank = bank_of(FILES)

    assert bank.topics == (
        Topic(("Course",), 0),
        Topic(("Course", "Basics"), 1),
        Topic(("Course", "Basics", "Sums"), 2),
        Topic(("Course", "Basics", "Colors & Shapes"), 3),
    )
    assert bank.approved_tags == ("arithmetic", "colors", "easy")
    single, true_false, multiple = bank.questions
    assert (single.id, single.type, single.section) == ("two-plus-two", "single_choice", "build")
    assert single.topic == ("Course", "Basics", "Sums")
    assert single.prompt == "What is 2 + 2?"
    assert single.choices == (
        Choice(0, "3", False),
        Choice(1, "4", True),
        Choice(2, "5", False),
        Choice(3, "6", False),
    )
    assert (single.sources, single.tags) == (("https://example.com/sums",), ())
    assert (true_false.id, true_false.type) == ("sums-are-fun", "true_false")
    assert true_false.choices == (Choice(0, "True", True), Choice(1, "False", False))
    assert true_false.tags == ("arithmetic", "easy")  # sorted
    assert (multiple.id, multiple.type) == ("warm-colors", "multiple_select")
    assert [choice.correct for choice in multiple.choices] == [True, True, False, False]
    assert multiple.sources == ("a book", "another book")


@pytest.mark.parametrize(("right", "wrong"), [(1, 3), (9, 1)])
def test_multiple_select_takes_4_to_10_answers(right: int, wrong: int) -> None:
    q = one(question(answers=answers(right, wrong), type="multiple_select"))
    assert len(q.choices) == right + wrong


@pytest.mark.parametrize(
    "text", ["A: False", "A: false.", "A: False\nW: True", "W: True\nA: False"]
)
def test_true_false_always_lists_true_first(text: str) -> None:
    q = one(question(answers=text))
    assert q.type == "true_false"
    assert q.choices == (Choice(0, "True", False), Choice(1, "False", True))


def test_names_can_be_in_any_case_or_written_out() -> None:
    written_out = edit(edit(question(), "Q:", "question:"), "A:", "Answer :")
    assert one(written_out.replace("W:", "Wrong:").replace("id:", "ID:")) == one(question())


def test_text_can_have_several_lines() -> None:
    prompt = "Q: What does this print?\n\n```python\n# Q: not a question\nid: not an id\n```\n"
    right = 'A: ```python\n# A heading?\nprint("W: no")\n```\n'
    q = one(question(prompt=prompt, answers=right + answers(0, 3)))
    assert q.prompt == prompt.removeprefix("Q: ").strip()
    assert q.choices[0].text == right.removeprefix("A: ").strip()
    assert len(q.choices) == 4


def test_a_longer_fence_can_hold_a_code_block() -> None:
    prompt = "Q: What is this?\n````markdown\n```python\n1 + 1\n```\n# Not a heading\n````"
    assert one(question(prompt=prompt)).prompt == prompt.removeprefix("Q: ")


def test_a_note_between_questions_is_left_out() -> None:
    text = SUMS.replace("\nQ: 1 + 1", "\nRemember to add:\n- harder sums\n\nQ: 1 + 1")
    assert bank_of({SUMS_FILE: text}) == bank_of({SUMS_FILE: SUMS})


def test_a_topic_can_be_in_several_places() -> None:
    more = edit(edit(COLORS, "Colors & Shapes", "Sums"), "Which are", "Name the")
    bank = bank_of(
        {SUMS_FILE: SUMS, COLORS_FILE: COLORS.replace("warm", "hot"), "questions/3.md": more}
    )
    assert [topic.path[-1] for topic in bank.topics] == [
        "Course",
        "Basics",
        "Sums",
        "Colors & Shapes",
    ]
    assert [q.id for q in bank.questions] == [
        "two-plus-two",
        "sums-are-fun",
        "warm-colors",
        "hot-colors",
    ]


# --- A question's content hash decides if the import saves a new revision of it ---


def test_content_hash_is_the_sha256_of_the_canonical_json() -> None:
    canonical = json.dumps(
        {
            "choices": [
                {"correct": True, "id": 0, "text": "True"},
                {"correct": False, "id": 1, "text": "False"},
            ],
            "prompt": "What?",
            "section": "build",
            "sources": ["a book"],
            "topic": ["Topic"],
            "type": "true_false",
        },
        separators=(",", ":"),
    )
    q = one(question(answers="A: True"))
    assert q.content_hash == hashlib.sha256(canonical.encode()).hexdigest()


@pytest.mark.parametrize(
    "change",
    [
        {"prompt": "Q: Why?"},
        {"answers": answers(0, 3) + "\nA: Right 0"},
        {"type": "multiple_select"},
        {"section": "test"},
        {"source": "another book"},
        {"heading": "# Another topic"},
    ],
)
def test_any_change_gives_a_new_hash(change: dict[str, str]) -> None:
    assert one(question(**change)).content_hash != one(question()).content_hash


@pytest.mark.parametrize("change", [{"tags": "easy"}, {"prompt": "\nQ:  What? \n"}])
def test_tags_and_empty_space_do_not_change_the_hash(change: dict[str, str]) -> None:
    assert one(question(**change)).content_hash == one(question()).content_hash


# --- Every question's rules ---


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"prompt": ""}, "there is no question here", id="no question"),
        pytest.param({"prompt": "Q: "}, "there is no question here", id="empty question"),
        pytest.param({"prompt": "F: A fact."}, "`F:` is for a draft", id="fact"),
        pytest.param({"heading": ""}, "needs a heading above it", id="no heading"),
        pytest.param(
            {"type": "essay"}, "`type` must be single_choice, multiple_select or", id="type"
        ),
        pytest.param({"id": "Two-Plus"}, "`id` can only have lowercase letters", id="id capitals"),
        pytest.param({"id": "two--plus"}, "`id` can only have lowercase letters", id="id hyphens"),
        pytest.param({"id": "a" * 81}, "`id` is longer than 80 characters", id="long id"),
        pytest.param({"section": "ship"}, "`section` must be build, test, deploy or", id="section"),
        pytest.param({"source": ""}, "at least one `source`", id="no source"),
        pytest.param({"source": " "}, "at least one `source`", id="empty source"),
        pytest.param({"tags": "easy, esay"}, "the tag 'esay' is not in tags.txt", id="tag"),
        pytest.param({"answers": answers(1, 2)}, "exactly 4 answers in all, but has 3", id="3"),
        pytest.param({"answers": answers(1, 4)}, "exactly 4 answers in all, but has 5", id="5"),
        pytest.param({"answers": answers(0, 4)}, "exactly one `A:`, but has 0", id="none right"),
        pytest.param(
            {"answers": answers(2, 2)},
            "exactly one `A:`, but has 2. If that's right, add `type: multiple_select`",
            id="two right",
        ),
        pytest.param(
            {"answers": answers(1, 10), "type": "multiple_select"},
            "4 to 10 answers in all, but has 11",
            id="multiple: 11",
        ),
        pytest.param(
            {"answers": answers(0, 4), "type": "multiple_select"},
            "at least one `A:`",
            id="multiple: none right",
        ),
        pytest.param(
            {"answers": answers(4, 0), "type": "multiple_select"},
            "at least one `W:`",
            id="multiple: all right",
        ),
        pytest.param({"type": "true_false"}, "`A: True` or `A: False`", id="true_false: 4 answers"),
        pytest.param(
            {"answers": "W: True"}, "`A: True` or `A: False`", id="true_false: wrong only"
        ),
        pytest.param(
            {"answers": "A: True\nA: False"}, "`A: True` or `A: False`", id="true_false: both right"
        ),
        pytest.param(
            {"answers": answers(1, 2) + "\nW:"}, "one of its answers is empty", id="empty"
        ),
        pytest.param(
            {"answers": answers(1, 2) + "\nW:  Wrong 1 "},
            "the same text: 'Wrong 1'",
            id="same text",
        ),
    ],
)
def test_question_rules(change: dict[str, str], message: str) -> None:
    errors = errors_of({"questions/one.md": question(**change)})
    assert any(message in error.message for error in errors), errors
    assert {error.line for error in errors} <= {3, 4}  # the question, or its first answer


@pytest.mark.parametrize(
    ("old", "new", "line", "message"),
    [
        ("section: build", "sction: build", 9, "this line is not one of id, type, section, tags"),
        ("section: build", "id: r", 9, "this question already has `id`"),
        ("source: a book", "source: a book\nMore", 11, "this line is not one of id, type, section"),
    ],
)
def test_mistakes_in_the_details_are_found_on_their_own_line(
    old: str, new: str, line: int, message: str
) -> None:
    errors = errors_of({"questions/one.md": edit(question(), old, new)})
    assert [e.message for e in errors if e.line == line and message in e.message], errors


@pytest.mark.parametrize("name", ["id", "section"])
def test_an_id_and_a_section_need_each_other(name: str) -> None:
    [error] = errors_of({"questions/one.md": question(**{name: ""})})
    assert error.line == 3
    assert error.message.startswith(f"`{name}` is missing. A finished question has an `id` and")


def test_an_id_of_80_characters_is_allowed() -> None:
    assert one(question(id="a" * 80))


def test_ids_are_unique_across_files() -> None:
    files = {SUMS_FILE: SUMS, COLORS_FILE: edit(COLORS, "warm-colors", "two-plus-two")}
    assert errors_of(files) == [
        ContentProblem(COLORS_FILE, 7, f"`id` is already used in {SUMS_FILE}:7")
    ]


def test_only_topics_without_subtopics_have_questions() -> None:
    text = question(heading="# A") + "\n## B\n\n" + question(heading="", id="r").lstrip()
    [error] = errors_of({"questions/one.md": text})
    assert (error.line, error.message) == (
        3,
        "'A' has subtopics with questions, so it can't have its own",
    )


def test_a_topic_is_at_most_four_levels_deep() -> None:
    headings = ["# A", "## B", "### C", "#### D"]
    assert one(question(heading="\n".join(headings))).topic == ("A", "B", "C", "D")
    [error] = errors_of({"questions/one.md": question(heading="\n".join([*headings, "##### E"]))})
    assert "at most 4 `#`" in error.message


# --- Mistakes that could change how the rest of a file reads ---


@pytest.mark.parametrize(
    ("text", "line", "message"),
    [
        pytest.param(
            question() + "\nQ: And this?\nA: ```python\n1 + 1\n", 13, "never ends", id="at the end"
        ),
        pytest.param(
            question(prompt="Q: What?\n```python\n1 + 1\n")
            + question(prompt="Q: And this?\n```python\n2 + 2\n```", heading="", id="r"),
            4,
            "never ends",
            id="before another code block",
        ),
        pytest.param(
            question(answers="A: ```\n1 + 1\nW: ```\n2 + 2\n```\n" + answers(0, 2)),
            4,
            "never ends",
            id="before an answer's code block",
        ),
        pytest.param(
            question(answers="A: This file:\n# Rules\n" + answers(0, 3)),
            5,
            "a heading needs an empty line above it",
            id="a pasted file",
        ),
        pytest.param(
            question() + "\n### Sums\n", 12, "a heading with 3 `#` needs one with 2", id="level"
        ),
    ],
)
def test_mistakes_with_code_blocks_and_headings(text: str, line: int, message: str) -> None:
    errors = errors_of({"questions/one.md": text})
    assert any(e.line == line and message in e.message for e in errors), errors


def test_a_heading_inside_a_question_is_an_error() -> None:
    errors = errors_of({SUMS_FILE: edit(SUMS, "id: two-plus-two", "\n### New\n\nid: two-plus-two")})
    assert any("there is no question here" in error.message for error in errors), errors


def test_content_without_finished_questions_is_an_error() -> None:
    """Importing it would retire every question."""
    expected = [ContentProblem("questions", None, "there are no finished questions")]
    assert errors_of({}) == expected
    assert errors_of({DRAFTS_FILE: DRAFTS}) == expected


def test_every_error_is_reported_at_once_in_line_order() -> None:
    broken = question(prompt="Q:", answers=answers(1, 1), id="", section="ship", tags="x")
    broken += "\n" + question(heading="", id="", source="").lstrip() + "# No empty line above\n"
    errors = errors_of({SUMS_FILE: SUMS, COLORS_FILE: broken}, TAGS + "Bad tag\n")
    assert [(error.file, error.line) for error in errors] == [
        *[(COLORS_FILE, 3)] * 5,
        *[(COLORS_FILE, 10)] * 2,
        (COLORS_FILE, 16),
        ("tags.txt", 4),
    ]


# --- The list of tags ---


def test_the_tag_list_can_have_comments_and_empty_lines() -> None:
    tags = "# Tags\n\nmcp  # the Model Context Protocol\n  human-in-the-loop\n"
    assert bank_of(FILES, tags + TAGS).approved_tags[:2] == ("mcp", "human-in-the-loop")


@pytest.mark.parametrize(
    ("tags", "message"),
    [
        ("easy\nMCP", "'MCP' can only have lowercase letters"),
        ("easy\nhuman in the loop", "'human in the loop' can only have lowercase letters"),
        ("easy\n" + "a" * 41, "is longer than 40 characters"),
        ("easy\neasy", "'easy' is listed twice"),
    ],
)
def test_tag_list_rules(tags: str, message: str) -> None:
    [error] = errors_of({"questions/one.md": question()}, tags)
    assert (error.file, error.line) == ("tags.txt", 2)
    assert message in error.message


# --- Drafts ---


def test_drafts_are_counted_but_never_change_the_bank() -> None:
    assert bank_of(FILES | {DRAFTS_FILE: DRAFTS}) == bank_of(FILES)
    # Drafts in the middle of finished questions change nothing either.
    mixed = edit(SUMS, "\nQ: 1 + 1", "\nQ: What is 3 + 3?\nA: 6\ntags: new\nsource: me\n\nQ: 1 + 1")
    assert bank_of(FILES | {SUMS_FILE: mixed}) == bank_of(FILES)

    assert review_drafts(FILES | {SUMS_FILE: mixed, DRAFTS_FILE: DRAFTS}) == DraftReport(
        counts={("Course", "Basics", "Sums"): 1, ("Course", "Extras"): 2}, hints=[]
    )


@pytest.mark.parametrize(
    ("old", "new", "line", "message"),
    [
        ("A: Blue", "", 5, "this question has no answer yet"),
        ("A: Blue", "A Blue", 5, "this question has no answer yet"),
        ("A: Blue", "A:", 5, "one of its answers is empty"),
        ("A: Blue", "A: Blue\nW Red", 7, "is a colon missing here? W Red"),
        ("A: Blue", "A: Blue\n\nQ What is red?", 8, "is a colon missing here? Q What is red?"),
        ("A: Blue", "A: Blue\n\nWhat is red?\nA: Roses", 9, "is a `Q:` line missing above this"),
        ("Q: What is the sky's color?", "", 6, "there is no question here"),
        ("A: Blue", "A: Blue\nsource: me\ntgs: easy", 8, "this line is not one of id, type"),
    ],
)
def test_likely_slips_in_drafts_are_hints(old: str, new: str, line: int, message: str) -> None:
    drafts = edit(DRAFTS, old, new)
    assert bank_of(FILES | {DRAFTS_FILE: drafts}) == bank_of(FILES)  # hints don't stop an import
    [hint] = review_drafts({DRAFTS_FILE: drafts}).hints
    assert (hint.file, hint.line) == (DRAFTS_FILE, line)
    assert message in hint.message


def test_an_answer_below_a_finished_question_is_not_part_of_it() -> None:
    text = question() + "W: One more\n"
    assert one(text) == one(question())
    [hint] = review_drafts({DRAFTS_FILE: text}).hints
    assert (hint.line, hint.message) == (11, NO_QUESTION)


@pytest.mark.parametrize(
    "answer",
    [
        "\nA: Blue",  # an empty line above the first answer
        "A: Blue\nA: Grey\nW: Green",
        "A: ```python\nsky = 1\n\nQ = 2\n```\nA: Grey",
    ],
)
def test_ordinary_drafts_have_no_hints(answer: str) -> None:
    assert review_drafts({DRAFTS_FILE: edit(DRAFTS, "A: Blue", answer)}).hints == []


def test_hints_are_in_line_order() -> None:
    draft = "# Topic\n\nQ: What?\nW The\nW: One\nsource: me\nsauce: me\n"
    hints = review_drafts({DRAFTS_FILE: draft + "\nQ:\nA:\n"}).hints
    assert [hint.line for hint in hints] == [3, 4, 7, 9, 9]


# --- Syncing into the database ---

EMPTY = CurrentState(topics={}, questions={}, version=None)
NO_CHANGES = SyncPlan((), (), (), (), (), (), (), (), (), None)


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


def outline(*names: str) -> Bank:
    topics = tuple(Topic((name,), position) for position, name in enumerate(names))
    return Bank(topics, approved_tags=(), questions=())


def test_plan_for_an_empty_database_adds_everything() -> None:
    bank = bank_of(FILES)
    assert plan_sync(bank, EMPTY) == replace(
        NO_CHANGES,
        add_topics=bank.topics,
        add_questions=("two-plus-two", "sums-are-fun", "warm-colors"),
        new_version=bank_version(bank),
    )


def test_plan_is_empty_when_nothing_changed() -> None:
    bank = bank_of(FILES)
    assert plan_sync(bank, state_of(bank)) == NO_CHANGES


@pytest.mark.parametrize(
    ("edits", "expected"),
    [
        ({"1 + 1 is 2.": "2 is 1 + 1."}, {"add_revisions": (NewRevision("sums-are-fun", 2),)}),
        ({"easy, arithmetic": "easy"}, {"retag_questions": ("sums-are-fun",)}),
        (
            {"1 + 1 is 2.": "2 is 1 + 1.", "easy, arithmetic": "easy"},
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
    before, after = bank_of(FILES), bank_of(FILES | {SUMS_FILE: sums})

    assert bank_version(after) != bank_version(before)
    assert plan_sync(after, state_of(before)) == replace(
        NO_CHANGES, **expected, new_version=bank_version(after)
    )


def test_plan_retires_a_removed_question_only_once() -> None:
    before = bank_of(FILES)
    after = bank_of(FILES | {SUMS_FILE: SUMS[: SUMS.index("Q: 1 + 1")]})
    plan = plan_sync(after, state_of(before))
    assert plan == replace(
        NO_CHANGES, retire_questions=("sums-are-fun",), new_version=bank_version(after)
    )

    already_retired = replace(
        state_of(before, retired=("sums-are-fun",)), version=bank_version(after)
    )
    assert plan_sync(after, already_retired) == NO_CHANGES


def test_plan_restores_a_question_that_came_back() -> None:
    bank = bank_of(FILES)
    current = state_of(bank, retired=("warm-colors",))
    assert plan_sync(bank, current) == replace(NO_CHANGES, restore_questions=("warm-colors",))

    changed = bank_of(FILES | {COLORS_FILE: edit(COLORS, "Which are", "Name the")})
    assert plan_sync(changed, current) == replace(
        NO_CHANGES,
        restore_questions=("warm-colors",),
        add_revisions=(NewRevision("warm-colors", 2),),
        new_version=bank_version(changed),
    )


def test_plan_for_a_question_moved_to_another_topic() -> None:
    before = bank_of(FILES)
    after = bank_of(FILES | {COLORS_FILE: edit(COLORS, "### Colors & Shapes", "### Colors")})
    assert plan_sync(after, state_of(before)) == replace(
        NO_CHANGES,
        add_topics=(Topic(("Course", "Basics", "Colors"), 3),),
        retire_topics=(("Course", "Basics", "Colors & Shapes"),),
        add_revisions=(NewRevision("warm-colors", 2),),
        new_version=bank_version(after),
    )


def test_plan_for_a_changed_outline() -> None:
    before, after = outline("A", "B", "C"), outline("B", "A", "D")
    assert plan_sync(after, state_of(before)) == replace(
        NO_CHANGES,
        add_topics=(Topic(("D",), 2),),
        reorder_topics=(Topic(("B",), 0), Topic(("A",), 1)),
        retire_topics=(("C",),),
        new_version=bank_version(after),
    )


def test_plan_restores_a_topic_that_came_back() -> None:
    bank = outline("A")
    current = replace(state_of(bank), topics={("A",): CurrentTopic(position=3, retired=True)})
    assert plan_sync(bank, current) == replace(
        NO_CHANGES, restore_topics=(("A",),), reorder_topics=(Topic(("A",), 0),)
    )


def test_bank_version_depends_only_on_the_content() -> None:
    version = bank_version(bank_of(FILES))
    assert len(version) == 16
    assert version == bank_version(bank_of(dict(reversed(FILES.items()))))
    # An approved tag that no question has changes nothing for browsers.
    assert version == bank_version(bank_of(FILES, TAGS + "new\n"))


def test_import_locks_before_it_loads_and_applies() -> None:
    bank = bank_of(FILES)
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
