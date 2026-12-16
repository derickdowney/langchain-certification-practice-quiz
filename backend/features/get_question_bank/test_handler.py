import pytest

from features.get_question_bank.handler import (
    GetQuestionBank,
    NotModified,
    NotPublished,
    QuestionBank,
    bank_tag,
)
from shared.result import Err, Ok


class FakeDatabase:
    def __init__(self, version: str | None) -> None:
        self.version = version
        self.calls: list[str] = []

    def load_version(self) -> str | None:
        self.calls.append("load_version")
        return self.version

    def load_bank(self, version: str) -> QuestionBank:
        self.calls.append("load_bank")
        return bank(version)


def bank(version: str) -> QuestionBank:
    return QuestionBank(version=version, topics=(("Course",),), questions=())


def handler(database: FakeDatabase) -> GetQuestionBank:
    return GetQuestionBank(database.load_version, database.load_bank)


def test_bank_tag_has_the_format_and_the_version() -> None:
    assert bank_tag("fc7313207e5e7c39") == "1-fc7313207e5e7c39"


def test_sends_the_bank_after_loading_the_version() -> None:
    database = FakeDatabase("new")
    assert handler(database)(set()) == Ok(bank("new"))
    assert database.calls == ["load_version", "load_bank"]


def test_current_tag_is_not_modified_and_the_bank_is_not_loaded() -> None:
    database = FakeDatabase("new")
    assert handler(database)({"1-old", "1-new"}) == Ok(NotModified("new"))
    assert database.calls == ["load_version"]


@pytest.mark.parametrize("known_tag", ["1-old", "0-new", "new"])
def test_old_version_or_other_format_gets_the_bank(known_tag: str) -> None:
    assert handler(FakeDatabase("new"))({known_tag}) == Ok(bank("new"))


def test_nothing_published_is_an_error() -> None:
    database = FakeDatabase(None)
    assert handler(database)(set()) == Err(NotPublished())
    assert database.calls == ["load_version"]
