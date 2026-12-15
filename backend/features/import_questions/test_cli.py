from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from hosts.cli import main
from shared.deps import AppDeps

QUESTIONS = """
topic: [Course, Sums]
questions:
  - id: one-plus-one
    type: true_false
    section: test
    prompt: 1 + 1 is 2.
    answer: true
    sources: [a book]
    tags: [easy]
"""


@pytest.fixture
def content(tmp_path: Path) -> Path:
    (tmp_path / "topics.yaml").write_text("- name: Course\n  children:\n    - name: Sums\n")
    (tmp_path / "tags.yaml").write_text("- easy\n- hard\n")
    folder = tmp_path / "questions" / "course"
    folder.mkdir(parents=True)
    (folder / "sums.yaml").write_text(QUESTIONS)
    return tmp_path


def run(content: Path, *options: str) -> int:
    # The session factory has no database: these commands must not need one.
    deps = AppDeps(
        session_factory=sessionmaker(), app_env="test", app_version="test", content_dir=content
    )
    return main(["import-questions", *options], deps)


def test_valid_content_prints_a_summary(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(content, "--check") == 0
    output = capsys.readouterr()
    assert output.out.splitlines() == [
        "Topics: 2",
        "Approved tags: 2",
        "Questions: 1",
        "  By type: single_choice 0, multiple_select 0, true_false 1",
        "  By section: build 0, test 1, deploy 0, monitor 0",
    ]
    assert output.err == ""


def test_content_dir_option_overrides_the_default(content: Path, tmp_path: Path) -> None:
    assert run(tmp_path / "nowhere", "--check", "--content-dir", str(content)) == 0


def test_every_error_is_listed(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    broken = QUESTIONS.replace("section: test", "section: tests").replace("Sums]", "Sum]")
    (content / "questions/course/sums.yaml").write_text(broken)

    assert run(content, "--check") == 1
    output = capsys.readouterr()
    assert output.out == ""
    lines = output.err.splitlines()
    assert lines[0].startswith("questions/course/sums.yaml: one-plus-one: `section` must be")
    assert lines[1].startswith("questions/course/sums.yaml: `topic` is not in topics.yaml")
    assert lines[2:] == ["2 errors"]


@pytest.mark.parametrize("file", ["topics.yaml", "tags.yaml"])
def test_missing_file_is_an_error(
    content: Path, capsys: pytest.CaptureFixture[str], file: str
) -> None:
    (content / file).unlink()
    assert run(content, "--check") == 1
    assert capsys.readouterr().err.splitlines() == [
        f"{file}: this file is missing from {content}",
        "1 error",
    ]


def test_missing_questions_folder_is_an_error(
    content: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (content / "questions").rename(content / "question")
    assert run(content, "--check") == 1
    assert "questions/: this folder is missing" in capsys.readouterr().err


def test_misnamed_file_is_an_error(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (content / "questions/course/more.yml").write_text(QUESTIONS)
    assert run(content, "--check") == 1
    assert "questions/course/more.yml: only .yaml files belong here" in capsys.readouterr().err


def test_file_that_is_not_text_is_an_error(
    content: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (content / "questions/course/sums.yaml").write_bytes(b"\xff\xfe")
    assert run(content, "--check") == 1
    assert "questions/course/sums.yaml: this file isn't UTF-8 text" in capsys.readouterr().err


def test_hidden_files_are_skipped(content: Path) -> None:
    (content / "questions/.gitkeep").touch()
    assert run(content, "--check") == 0


def test_sync_is_not_available_yet(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(content) == 2
    assert "Database sync is not implemented yet (task 2D)" in capsys.readouterr().err
