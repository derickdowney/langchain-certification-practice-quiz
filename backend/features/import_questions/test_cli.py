from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from hosts.cli import main
from shared.deps import AppDeps
from shared.models import BankPublication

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
    # The session factory has no database: checking the files must not need one.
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


@pytest.fixture
def deps_with_database(content: Path, db_session: Session) -> AppDeps:
    """The command's own session joins the test's transaction, so its commit is rolled back too."""
    factory = sessionmaker(bind=db_session.connection(), join_transaction_mode="create_savepoint")
    return AppDeps(session_factory=factory, app_env="test", app_version="test", content_dir=content)


def publications(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(BankPublication)) or 0


def test_import_saves_the_bank_once(
    deps_with_database: AppDeps, db_session: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["import-questions"], deps_with_database) == 0
    assert capsys.readouterr().out.startswith(
        "questions: added 1, revised 0, retagged 0, retired 0, restored 0, unchanged 0; "
        "topics: added 2, re-ordered 0, retired 0, restored 0; bank version "
    )
    assert publications(db_session) == 1

    assert main(["import-questions"], deps_with_database) == 0
    output = capsys.readouterr().out
    assert output.startswith("questions: added 0, revised 0, retagged 0, retired 0, restored 0, ")
    assert "unchanged 1; topics: added 0," in output
    assert output.endswith("(unchanged)\n")
    assert publications(db_session) == 1


def test_dry_run_saves_nothing(
    deps_with_database: AppDeps, db_session: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["import-questions", "--dry-run"], deps_with_database) == 0
    assert "questions: added 1," in capsys.readouterr().out
    assert publications(db_session) == 0


def test_import_with_errors_never_reaches_the_database(content: Path) -> None:
    (content / "tags.yaml").write_text("[]")
    assert run(content) == 1  # run's session factory has no database
