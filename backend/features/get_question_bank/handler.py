"""Serve the published question bank, or say that the caller's copy is still current."""

from collections.abc import Callable, Collection
from dataclasses import dataclass

from shared.result import Err, Ok, Result

# Raise this whenever a code change alters the JSON's shape. It is part of the tag, so browsers
# then download the bank again instead of keeping a shape they can't read.
BANK_FORMAT = 1


@dataclass(frozen=True)
class BankChoice:
    id: int
    text: str
    correct: bool


@dataclass(frozen=True)
class BankQuestion:
    id: str
    revision_id: int
    type: str
    section: str
    topic: tuple[str, ...]
    prompt: str
    choices: tuple[BankChoice, ...]
    tags: tuple[str, ...]


@dataclass(frozen=True)
class QuestionBank:
    version: str
    topics: tuple[tuple[str, ...], ...]  # every path in use, in course order
    questions: tuple[BankQuestion, ...]


@dataclass(frozen=True)
class NotModified:
    version: str


@dataclass(frozen=True)
class NotPublished:
    """No question bank has been published yet."""


def bank_tag(version: str) -> str:
    return f"{BANK_FORMAT}-{version}"


class GetQuestionBank:
    def __init__(
        self,
        load_version: Callable[[], str | None],
        load_bank: Callable[[str], QuestionBank],
    ) -> None:
        self._load_version = load_version
        self._load_bank = load_bank

    def __call__(
        self, known_tags: Collection[str]
    ) -> Result[QuestionBank | NotModified, NotPublished]:
        # The version comes first. If an import commits between the two loads, the browser gets new
        # questions under the old version, and its next check fixes that. The other way round, it
        # would keep old questions under the new version until the bank changed again.
        version = self._load_version()
        if version is None:
            return Err(NotPublished())
        if bank_tag(version) in known_tags:
            return Ok(NotModified(version))
        return Ok(self._load_bank(version))
