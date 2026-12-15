"""The `import-questions` command: checks the content folder and syncs it into the database."""

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import get_args

from features.import_questions.db import apply_plan, load_current_state, lock_import
from features.import_questions.handler import (
    OUTLINE_FILE,
    TAGS_FILE,
    Bank,
    ContentError,
    ImportQuestions,
    SyncPlan,
    bank_version,
    validate_content,
)
from features.import_questions.schema import ExamSection, QuestionType
from shared.deps import AppDeps
from shared.result import Err, Ok


def register(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser], deps: AppDeps
) -> None:
    parser = subparsers.add_parser(
        "import-questions", help="load the question bank into the database"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="only check the files, without a database"
    )
    mode.add_argument(
        "--dry-run", action="store_true", help="show what would change, without saving it"
    )
    parser.add_argument(
        "--content-dir",
        type=Path,
        default=deps.content_dir,
        metavar="PATH",
        help="the folder to read (default: %(default)s)",
    )
    parser.set_defaults(run=lambda args: _run(args, deps))


def _run(args: argparse.Namespace, deps: AppDeps) -> int:
    errors: list[ContentError] = []
    outline = _read(args.content_dir, OUTLINE_FILE, errors)
    tags = _read(args.content_dir, TAGS_FILE, errors)
    question_files = _read_question_files(args.content_dir, errors)

    # Without the outline or the tags, every question would seem to have a wrong topic or tag.
    if outline is None or tags is None:
        return _report(errors)

    match validate_content(outline, tags, question_files):
        case Err(content_errors):
            return _report(errors + content_errors)
        case Ok(bank):
            if errors:
                return _report(errors)
            if args.check:
                print(_summary(bank))
                return 0
            plan = _sync(bank, deps, save=not args.dry_run)
            if args.dry_run:
                print("Dry run: nothing was saved.")
            print(_changes(plan, bank))
            return 0


def _sync(bank: Bank, deps: AppDeps, save: bool) -> SyncPlan:
    with deps.session_factory() as session:
        plan = ImportQuestions(
            lock=lambda: lock_import(session),
            load_current_state=lambda: load_current_state(session),
            apply_plan=lambda plan, bank: apply_plan(session, plan, bank),
        )(bank)
        if save:
            session.commit()
        else:
            session.rollback()
    return plan


def _read_question_files(content_dir: Path, errors: list[ContentError]) -> dict[str, str]:
    """The text of every question file, keyed by its path relative to `questions/`."""
    folder = content_dir / "questions"
    if not folder.is_dir():
        errors.append(ContentError("questions/", None, "this folder is missing"))
        return {}
    files: dict[str, str] = {}
    for path in sorted(folder.rglob("*")):
        if path.is_dir() or path.name.startswith("."):
            continue
        file = path.relative_to(content_dir).as_posix()
        if path.suffix != ".yaml":
            message = "only .yaml files belong here. Rename or move this one"
            errors.append(ContentError(file, None, message))
            continue
        text = _read(content_dir, file, errors)
        if text is not None:
            files[path.relative_to(folder).as_posix()] = text
    return files


def _read(content_dir: Path, file: str, errors: list[ContentError]) -> str | None:
    try:
        return (content_dir / file).read_text(encoding="utf-8")
    except FileNotFoundError:
        errors.append(ContentError(file, None, f"this file is missing from {content_dir}"))
    except UnicodeDecodeError:
        errors.append(ContentError(file, None, "this file isn't UTF-8 text"))
    return None


def _report(errors: list[ContentError]) -> int:
    for error in errors:
        place = f"{error.file}: {error.question_id}" if error.question_id else error.file
        print(f"{place}: {error.message}", file=sys.stderr)
    print(f"{len(errors)} {'error' if len(errors) == 1 else 'errors'}", file=sys.stderr)
    return 1


def _summary(bank: Bank) -> str:
    types = Counter(question.type for question in bank.questions)
    sections = Counter(question.section for question in bank.questions)
    return "\n".join(
        [
            f"Topics: {len(bank.topics)}",
            f"Approved tags: {len(bank.approved_tags)}",
            f"Questions: {len(bank.questions)}",
            "  By type: " + _counts(types, get_args(QuestionType)),
            "  By section: " + _counts(sections, get_args(ExamSection)),
        ]
    )


def _changes(plan: SyncPlan, bank: Bank) -> str:
    revised = {revision.question_id for revision in plan.add_revisions}
    changed = revised.union(plan.add_questions, plan.retag_questions, plan.restore_questions)
    return (
        f"questions: added {len(plan.add_questions)}, revised {len(revised)}, "
        f"retagged {len(plan.retag_questions)}, retired {len(plan.retire_questions)}, "
        f"restored {len(plan.restore_questions)}, "
        f"unchanged {len(bank.questions) - len(changed)}; "
        f"topics: added {len(plan.add_topics)}, re-ordered {len(plan.reorder_topics)}, "
        f"retired {len(plan.retire_topics)}, restored {len(plan.restore_topics)}; "
        f"bank version {bank_version(bank)} ({'new' if plan.new_version else 'unchanged'})"
    )


def _counts[T: str](counter: Counter[T], names: tuple[T, ...]) -> str:
    return ", ".join(f"{name} {counter[name]}" for name in names)
