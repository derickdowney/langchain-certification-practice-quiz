import json
from pathlib import Path
from typing import Any

import pytest

from shared.grading import is_correct

# The frontend's copy of the rule is tested against the same file.
CASES_FILE = Path(__file__).resolve().parents[2] / "frontend/src/shared/grading-cases.json"
CASES = json.loads(CASES_FILE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_grading_case(case: dict[str, Any]) -> None:
    assert is_correct(case["choices"], case["selected"]) is case["right"]
