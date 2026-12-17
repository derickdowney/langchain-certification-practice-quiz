"""The text format that questions are written in, and how to read it.

`content/README.md` describes the format. Reading never fails: whatever a file holds, it becomes
questions, some of them unfinished. `handler.py` then checks them.
"""

import re
from dataclasses import dataclass, field

type TopicPath = tuple[str, ...]

# What can start a line: a question, a fact to turn into one, a right answer or a wrong answer.
FIELDS = {"q": "Q", "question": "Q", "f": "F", "fact": "F"}
FIELDS |= {"a": "A", "answer": "A", "w": "W", "wrong": "W"}
# The lines below a question's answers. Only `source` can be there more than once.
DETAILS = ("id", "type", "section", "tags", "source")

_NAMED = re.compile(r" {0,3}([a-z]+)\s*:\s*(.*?)\s*", re.IGNORECASE)
_HEADING = re.compile(r" {0,3}(#{1,6})\s+(.*\S)\s*")
# The start or end of a code block. It can start on the same line as a question or an answer.
_FENCE = re.compile(rf"\s*((?:{'|'.join(FIELDS)})\s*:\s*)?(`{{3,}}|~{{3,}})([^`]*)", re.IGNORECASE)
# Probably a question or an answer without its colon, such as "Q What is" or "A; It".
_ALMOST_FIELD = re.compile(r"\s*([QFW]\s+\S|[QFAW]\s*[;.]\s*\S).*")


@dataclass(frozen=True)
class Problem:
    line: int
    message: str


@dataclass
class ChoiceEntry:
    text: str
    correct: bool


@dataclass
class QuestionEntry:
    line: int
    topic: TopicPath
    text: str = ""
    is_fact: bool = False
    choices: list[ChoiceEntry] = field(default_factory=list)
    details: dict[str, str] = field(default_factory=dict)  # all but the sources
    sources: list[str] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    hints: list[Problem] = field(default_factory=list)  # guesses, which only matter in a draft

    @property
    def is_draft(self) -> bool:
        """Finishing a question gives it an id and a section. One without the other is a mistake."""
        return "id" not in self.details and "section" not in self.details


@dataclass
class QuestionFile:
    topics: list[TopicPath] = field(default_factory=list)  # one per heading
    questions: list[QuestionEntry] = field(default_factory=list)
    # Problems with headings and code blocks, which can change how everything below them reads.
    problems: list[Problem] = field(default_factory=list)


def read_questions(text: str) -> QuestionFile:
    reader = _Reader()
    for number, line in enumerate(text.split("\n"), start=1):
        reader.read(number, line)
    return reader.finish()


class _Reader:
    def __init__(self) -> None:
        self.file = QuestionFile()
        self.topic: TopicPath = ()
        self.question: QuestionEntry | None = None
        # What a line of plain text adds to: None after a heading and after a question's details.
        self.target: QuestionEntry | ChoiceEntry | None = None
        self.fence = ""  # the mark that started the current code block
        self.fence_line = 0
        self.after_text = False  # whether the line above is part of a text
        self.after_gap = False  # whether the current text has an empty line in it

    def read(self, number: int, line: str) -> None:
        heading = None
        if self.fence:
            self._read_code(number, line)
        elif heading := _HEADING.fullmatch(line):
            self._start_topic(number, level=len(heading[1]), name=heading[2])
        else:
            if fence := _FENCE.fullmatch(line):
                self.fence, self.fence_line = fence[2], number
            named = _NAMED.fullmatch(line)
            if not (named and self._read_named(number, named[1].lower(), named[2])):
                self._read_text(number, line)
        self.after_text = bool(line.strip()) and not heading

    def finish(self) -> QuestionFile:
        if self.fence:
            self._report_open_fence()
        for question in self.file.questions:
            question.text = question.text.strip()
            for choice in question.choices:
                choice.text = choice.text.strip()
        return self.file

    def _read_code(self, number: int, line: str) -> None:
        fence = _FENCE.fullmatch(line)
        if fence and fence[2].startswith(self.fence):
            if fence[1] or fence[3].strip():  # the start of another block, not the end of this one
                self._report_open_fence()
                self.fence, self.fence_line = fence[2], number
            else:
                self.fence = ""
        self._read_text(number, line)

    def _report_open_fence(self) -> None:
        message = "the code block that starts here never ends, or one above it doesn't"
        self.file.problems.append(Problem(self.fence_line, message))

    def _start_topic(self, number: int, level: int, name: str) -> None:
        if self.after_text:
            message = "a heading needs an empty line above it. If it's part of a sample, "
            message += "put the sample in a code block"
            self.file.problems.append(Problem(number, message))
        if level > len(self.topic) + 1:
            message = f"a heading with {level} `#` needs one with {level - 1} above it. "
            message += "Or is a sample above it missing its code block?"
            self.file.problems.append(Problem(number, message))
        self.topic = (*self.topic[: level - 1], name)
        self.file.topics.append(self.topic)
        self.question = self.target = None

    def _read_named(self, number: int, name: str, value: str) -> bool:
        """Read a line such as `Q: …` or `section: …`. False if it's only text."""
        question = self.question
        if name in FIELDS:
            kind = FIELDS[name]
            # After a question's details, an answer can only belong to a new question.
            if kind in "QF" or question is None or self.target is None:
                question = self._start_question(number)
            if kind in "QF":
                question.text, question.is_fact = value, kind == "F"
            else:
                if question.choices and self.after_gap:
                    message = "is a `Q:` line missing above this answer?"
                    question.hints.append(Problem(number, message))
                self.target = ChoiceEntry(value, correct=kind == "A")
                question.choices.append(self.target)
            self.after_gap = False
            return True
        # An id or a section always belongs to a question, even if the rest of it is gone.
        if name in DETAILS and (question or name in ("id", "section")):
            self._add_detail(question or self._start_question(number), number, name, value)
            return True
        return False

    def _start_question(self, number: int) -> QuestionEntry:
        self.question = self.target = question = QuestionEntry(number, self.topic)
        self.file.questions.append(question)
        return question

    def _add_detail(self, question: QuestionEntry, number: int, name: str, value: str) -> None:
        if name == "source":
            question.sources.append(value)
        elif name in question.details:
            question.problems.append(Problem(number, f"this question already has `{name}`"))
        else:
            question.details[name] = value
        self.target = None

    def _read_text(self, number: int, line: str) -> None:
        if self.target:
            self.target.text += f"\n{line}"
            if self.fence:
                return
            if not line.strip():
                self.after_gap = True
            elif self.question and _ALMOST_FIELD.fullmatch(line):
                message = f"is a colon missing here? {line.strip()}"
                self.question.hints.append(Problem(number, message))
        elif line.strip() and self.question:
            if self.after_text:
                message = f"this line is not one of {', '.join(DETAILS)}: {line.strip()}"
                self.question.problems.append(Problem(number, message))
            else:
                self.question = None  # only a note, between two questions
