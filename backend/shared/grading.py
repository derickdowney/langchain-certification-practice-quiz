"""The grading rule. `frontend/src/shared/grading.ts` repeats it for instant feedback.

Both are tested against `frontend/src/shared/grading-cases.json`: start any change there.
"""

from collections.abc import Collection, Iterable, Mapping
from typing import Any


def is_correct(choices: Iterable[Mapping[str, Any]], selected: Collection[int]) -> bool:
    """Whether `selected` holds exactly the ids of the correct choices.

    There is no partial credit. Order and repeated ids don't matter. Selecting nothing is wrong,
    and so is any id the question doesn't have. `choices` are as stored in
    `QuestionRevision.choices`.
    """
    correct = {choice["id"] for choice in choices if choice["correct"]}
    return set(selected) == correct
