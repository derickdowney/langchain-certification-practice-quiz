"""The YAML file formats that authors write. `content/README.md` documents them.

The rules for each question type are checked on the `choices` and `answer` fields, not on
the whole question, so a mistake in one field doesn't hide the mistakes in another.
"""

from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    RootModel,
    StrictBool,
    StringConstraints,
    ValidationInfo,
    field_validator,
)
from pydantic_core import PydanticCustomError

KEBAB_CASE = r"^[a-z0-9]+(-[a-z0-9]+)*$"
QUESTION_ID_MAX_LENGTH = 80
TAG_MAX_LENGTH = 40

# The fewest and most choices each type may have.
CHOICE_LIMITS = {"single_choice": (4, 4), "multiple_select": (4, 10)}

# The error type of BrokenRules, whose `problems` the handler reports one by one.
BROKEN_RULES = "broken_rules"

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Tag = Annotated[str, StringConstraints(pattern=KEBAB_CASE, max_length=TAG_MAX_LENGTH)]
QuestionType = Literal["single_choice", "multiple_select", "true_false"]
ExamSection = Literal["build", "test", "deploy", "monitor"]


def _raise_if_any(problems: list[str]) -> None:
    if problems:
        raise PydanticCustomError(BROKEN_RULES, "broken rules", {"problems": problems})


def _check_no_repeats(tags: list[Tag]) -> list[Tag]:
    repeated = dict.fromkeys(tag for tag in tags if tags.count(tag) > 1)
    _raise_if_any([f"the tag {tag!r} is listed twice" for tag in repeated])
    return tags


class _Strict(BaseModel):
    # Unknown keys are errors, which catches typos such as `corect:`.
    model_config = ConfigDict(extra="forbid")


class TopicNode(_Strict):
    name: Text
    children: Annotated[list[TopicNode], Field(min_length=1)] = []


class Outline(RootModel[Annotated[list[TopicNode], Field(min_length=1)]]):
    """`content/topics.yaml`."""


class TagList(RootModel[Annotated[list[Tag], AfterValidator(_check_no_repeats)]]):
    """`content/tags.yaml`: every tag that questions may use."""


class ChoiceEntry(_Strict):
    text: Text
    correct: StrictBool = False


class QuestionEntry(_Strict):
    id: Annotated[str, StringConstraints(pattern=KEBAB_CASE, max_length=QUESTION_ID_MAX_LENGTH)]
    # `type` comes before `choices` and `answer`, because their validators read it.
    type: QuestionType
    section: ExamSection
    prompt: Text
    choices: list[ChoiceEntry] | None = Field(default=None, validate_default=True)
    answer: StrictBool | None = Field(default=None, validate_default=True)
    sources: Annotated[list[Text], Field(min_length=1)]
    tags: Annotated[list[Tag], AfterValidator(_check_no_repeats)] = []

    @field_validator("choices")
    @classmethod
    def _check_choices(
        cls, choices: list[ChoiceEntry] | None, info: ValidationInfo
    ) -> list[ChoiceEntry] | None:
        question_type = info.data.get("type")  # None if `type` itself is invalid
        problems: list[str] = []

        if question_type == "true_false" and choices is not None:
            problems.append("a true_false question can't have `choices`: use `answer`")
        elif question_type in CHOICE_LIMITS:
            fewest, most = CHOICE_LIMITS[question_type]
            count = len(choices or [])
            if not fewest <= count <= most:
                needed = f"exactly {most}" if fewest == most else f"{fewest} to {most}"
                problems.append(
                    f"a {question_type} question needs {needed} choices, but has {count}"
                )
            correct = sum(choice.correct for choice in choices or [])
            if question_type == "single_choice" and count and correct != 1:
                problems.append(
                    "a single_choice question needs exactly one choice with `correct: true`, "
                    f"but has {correct}"
                )
            if question_type == "multiple_select" and count and correct == 0:
                problems.append(
                    "a multiple_select question needs at least one choice with `correct: true`"
                )
            if question_type == "multiple_select" and count and correct == count:
                problems.append(
                    "a multiple_select question needs at least one choice that isn't correct"
                )

        texts = [choice.text for choice in choices or []]
        for text in dict.fromkeys(text for text in texts if texts.count(text) > 1):
            problems.append(f"two choices have the same text: {text!r}")

        _raise_if_any(problems)
        return choices

    @field_validator("answer")
    @classmethod
    def _check_answer(cls, answer: bool | None, info: ValidationInfo) -> bool | None:
        question_type = info.data.get("type")
        if question_type == "true_false" and answer is None:
            _raise_if_any(["a true_false question needs `answer: true` or `answer: false`"])
        if question_type in CHOICE_LIMITS and answer is not None:
            _raise_if_any(
                [
                    f"a {question_type} question can't have `answer`: "
                    "mark its correct choices with `correct: true`"
                ]
            )
        return answer


class QuestionFile(_Strict):
    """One file under `content/questions/`."""

    topic: Annotated[list[Text], Field(min_length=1)]
    questions: Annotated[list[QuestionEntry], Field(min_length=1)]
