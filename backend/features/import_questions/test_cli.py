from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from hosts.cli import main
from shared.deps import AppDeps
from shared.models import BankPublication

QUESTIONS = """\
# Course

## Sums

Q: 1 + 1 is 2.
A: True
id: one-plus-one
section: test
tags: easy
source: a book
"""


@pytest.fixture
def content(tmp_path: Path) -> Path:
    folder = tmp_path / "content"
    (folder / "questions").mkdir(parents=True)
    (folder / "tags.txt").write_text("easy\nhard\n")
    (folder / "questions/sums.md").write_text(QUESTIONS)
    return folder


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
        "Drafts (not in the app yet): 0",
    ]
    assert output.err == ""


def test_drafts_are_listed_by_topic(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    drafts = "# Course\n\n## Extras\n\nQ: What is the sky's color?\nA: Blue\n\nQ: What is grass?\n"
    (content / "questions/extras.md").write_text(drafts)

    assert run(content, "--check") == 0
    output = capsys.readouterr()
    assert output.out.splitlines()[-4:] == [
        "Drafts (not in the app yet): 2",
        "    2  Course → Extras",
        "Possible slips in the drafts (they never stop an import):",
        "  content/questions/extras.md:8: this question has no answer yet",
    ]
    assert output.err == ""


def test_content_dir_option_overrides_the_default(content: Path, tmp_path: Path) -> None:
    assert run(tmp_path / "nowhere", "--check", "--content-dir", str(content)) == 0


def test_messages_name_the_folder_that_was_read(
    content: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The end-to-end tests have questions of their own, in files with the same names."""
    copy = content.parent / "frontend/e2e/content"
    copy.parent.mkdir(parents=True)
    content.rename(copy)
    (copy / "questions/sums.md").write_text(QUESTIONS.replace("section: test\n", ""))

    assert run(content, "--check", "--content-dir", str(copy)) == 1
    assert capsys.readouterr().err.startswith(
        "frontend/e2e/content/questions/sums.md:5: `section` is missing."
    )


def test_every_error_is_listed(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    broken = QUESTIONS.replace("section: test", "section: tests").replace("## Sums", "### Sums")
    (content / "questions/sums.md").write_text(broken)

    assert run(content, "--check") == 1
    output = capsys.readouterr()
    assert output.out == ""
    lines = output.err.splitlines()
    assert lines[0].startswith("content/questions/sums.md:3: a heading with 3 `#` needs one with 2")
    assert lines[1].startswith("content/questions/sums.md:5: `section` must be")
    assert lines[2:] == ["2 errors"]


def test_missing_tag_list_is_an_error(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (content / "tags.txt").unlink()
    assert run(content, "--check") == 1
    assert capsys.readouterr().err.splitlines() == [
        "content/tags.txt: this file is missing",
        "1 error",
    ]


def test_missing_questions_folder_is_an_error(
    content: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (content / "questions").rename(content / "question")
    assert run(content, "--check") == 1
    assert "content/questions: this folder is missing" in capsys.readouterr().err


def test_misnamed_file_is_an_error(content: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (content / "questions/more.txt").write_text(QUESTIONS)
    assert run(content, "--check") == 1
    assert "content/questions/more.txt: only .md files belong here" in capsys.readouterr().err


def test_errors_with_files_and_with_questions_are_listed_together(
    content: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (content / "questions/more.txt").write_text(QUESTIONS)
    (content / "tags.txt").write_text("hard\n")
    assert run(content, "--check") == 1
    errors = capsys.readouterr().err.splitlines()
    assert [error.split(": ")[0] for error in errors] == [
        "content/questions/more.txt",
        "content/questions/sums.md:5",
        "2 errors",
    ]


def test_file_that_is_not_text_is_an_error(
    content: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (content / "questions/sums.md").write_bytes(b"\xff\xfe")
    assert run(content, "--check") == 1
    assert "content/questions/sums.md: this file isn't UTF-8 text" in capsys.readouterr().err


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
    (content / "tags.txt").write_text("")
    assert run(content) == 1  # run's session factory has no database
