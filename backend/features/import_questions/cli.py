"""The `import-questions` command: checks the content folder and syncs it into the database."""

import argparse
import os
import sys
from collections import Counter
from pathlib import Path
from typing import get_args

from features.import_questions.db import apply_plan, load_current_state, lock_import
from features.import_questions.handler import (
    QUESTIONS_FOLDER,
    TAGS_FILE,
    Bank,
    ContentProblem,
    DraftReport,
    ExamSection,
    ImportQuestions,
    QuestionType,
    SyncPlan,
    bank_version,
    review_drafts,
    validate_content,
)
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
    # The content folder as seen from the repository, so that messages name a path people can open.
    folder = os.path.relpath(args.content_dir, deps.content_dir.parent)
    errors: list[ContentProblem] = []
    tags = _read(args.content_dir, TAGS_FILE, errors)
    question_files = _read_question_files(args.content_dir, errors)

    # Without the tags, every question would seem to have a wrong one.
    if tags is None or question_files is None:
        return _report(errors, folder)

    match validate_content(tags, question_files):
        case Err(content_errors):
            return _report(errors + content_errors, folder)
        case Ok(bank):
            if errors:
                return _report(errors, folder)
            if args.check:
                print(_summary(bank))
                print(_drafts(review_drafts(question_files), folder))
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


def _read_question_files(content_dir: Path, errors: list[ContentProblem]) -> dict[str, str] | None:
    """The text of every question file, keyed by its path relative to the content folder."""
    folder = content_dir / QUESTIONS_FOLDER
    if not folder.is_dir():
        errors.append(ContentProblem(QUESTIONS_FOLDER, None, "this folder is missing"))
        return None
    files: dict[str, str] = {}
    for path in sorted(folder.rglob("*")):
        if path.is_dir() or path.name.startswith("."):
            continue
        file = path.relative_to(content_dir).as_posix()
        if path.suffix != ".md":
            message = "only .md files belong here. Rename or move this one"
            errors.append(ContentProblem(file, None, message))
            continue
        text = _read(content_dir, file, errors)
        if text is not None:
            files[file] = text
    return files


def _read(content_dir: Path, file: str, errors: list[ContentProblem]) -> str | None:
    try:
        return (content_dir / file).read_text(encoding="utf-8")
    except FileNotFoundError:
        errors.append(ContentProblem(file, None, "this file is missing"))
    except UnicodeDecodeError:
        errors.append(ContentProblem(file, None, "this file isn't UTF-8 text"))
    return None


def _report(errors: list[ContentProblem], folder: str) -> int:
    for error in errors:
        print(_show(error, folder), file=sys.stderr)
    print(f"{len(errors)} {'error' if len(errors) == 1 else 'errors'}", file=sys.stderr)
    return 1


def _show(problem: ContentProblem, folder: str) -> str:
    """Starts with the path and the line number, in the form that editors can open."""
    place = f"{folder}/{problem.file}"
    if problem.line:
        place += f":{problem.line}"
    return f"{place}: {problem.message}"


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


def _drafts(report: DraftReport, folder: str) -> str:
    lines = [f"Drafts (not in the app yet): {sum(report.counts.values())}"]
    lines += [f"  {count:>3}  {' → '.join(topic)}" for topic, count in report.counts.items()]
    if report.hints:
        lines.append("Possible slips in the drafts (they never stop an import):")
        lines += [f"  {_show(hint, folder)}" for hint in report.hints]
    return "\n".join(lines)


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
