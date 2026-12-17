# 2B: `import-questions --check`, the placeholder outline and a CI check

**Needs:** 2A, 1I
**Implements:** plan/spec/question-bank.md
**Who:** agent

## Goal
Give authors, and CI, one command that reads every content file and reports any problems, with no database needed. This task also creates the CLI host that 2D extends, and the placeholder course outline that the app is built against until the owner finishes the course (see "Placeholder questions" in plan/spec/question-bank.md).

## Read first
- Completion notes of 2A and 1I
- `backend/features/import_questions/handler.py`, `content/README.md`
- `backend/hosts/web.py` and `backend/bootstrap/web.py`: copy their wiring pattern for the CLI

## Steps
1. Add `content_dir: Path` to `Settings`. Its default is the repo's `content/` folder, found relative to `settings.py`. Add `content_dir` to `AppDeps` too, and update every place that builds an `AppDeps` (`bootstrap/web.py` and the tests that build one).
2. Create `features/import_questions/cli.py` with `register(subparsers, deps)`. It adds the `import-questions` subcommand, which has these options:
   - `--check`: validate only
   - `--content-dir PATH`: overrides the default folder
   The command:
   - Reads `topics.yaml`, `tags.yaml` and every `.yaml` file under `questions/`, keyed by path relative to `questions/` with `/` separators. Hidden files (names starting with `.`, such as the `.gitkeep` from step 5) are skipped. Any other file is reported as an error, including one ending in `.yml`, so a misnamed file can't be skipped without anyone noticing. A missing `topics.yaml` or `tags.yaml` is also an error.
   - On errors, prints each one to stderr as `<file>: <question id>: <message>` (or `<file>: <message>` when it isn't about one question), then the number of errors, and exits with code 1.
   - With `--check` and no errors, prints a summary (the number of topics and of approved tags, plus questions by type and by section) and exits with 0.
   - Without `--check`, exits with code 2 and the message "Database sync is not implemented yet (task 2D)". Task 2D replaces this.
3. Create `hosts/cli.py`:
   - `build_parser(deps) -> argparse.ArgumentParser`, with one `register(...)` line per slice
   - `main(argv, deps) -> int`
4. Create `bootstrap/cli.py`. It reads `Settings()`, builds `AppDeps` (creating the engine doesn't connect to the database, so `--check` works without one) and runs `sys.exit(main(sys.argv[1:], deps))` under `if __name__ == "__main__":`.
5. Write the placeholder outline in `content/topics.yaml`, exactly as below. It isn't about LangChain. Its shape is what matters, because it exercises the topic filter: two courses, a module name that appears in both, leaf topics at depths 3 and 4, and one topic with no questions.
   ```yaml
   # Placeholder outline. Real topics are added next to it in task 8B,
   # and it is removed in task 8L.
   - name: Placeholder Course A
     children:
       - name: Module 1
         children:
           - name: Topic One
           - name: Topic Two
             children:
               - name: Subtopic Alpha
               - name: Subtopic Beta
       - name: Module 2
         children:
           - name: Topic Three
   - name: Placeholder Course B
     children:
       - name: Module 1
         children:
           - name: Topic Four
           - name: Topic Five   # no questions, on purpose
   ```
   Write the placeholder tags in `content/tags.yaml`, exactly as below. Their names start with `placeholder-`, like the question IDs, so that 8L can tell them from real ones.
   ```yaml
   # Placeholder tags. Task 8N adds the real ones, and task 8L removes these.
   - placeholder-code
   - placeholder-numbers
   - placeholder-unused   # no question has it, on purpose
   ```
   Create an empty `content/questions/` folder with a `.gitkeep` file. No questions yet: 2E writes them.
6. Add `make check-content` to `content/README.md`, as the command that checks the files. Add a Makefile target `check-content`: `cd backend && uv run python -m bootstrap.cli import-questions --check`. Add it to `make check`.
7. In `.github/workflows/ci.yml`, add a `make check-content` step to the backend job.
8. Write `features/import_questions/test_cli.py`. Use `tmp_path` content folders to cover five cases:
   - valid content gives exit code 0 and a summary
   - a broken file gives exit code 1 and readable errors
   - a missing `tags.yaml` gives exit code 1
   - a `.yml` file gives exit code 1
   - a `.gitkeep` file is skipped, and the exit code is 0

## Out of scope
- Syncing to the database (2D)
- The placeholder questions (2E)
- The real course outline (8B)

## Done when
- `make check-content` prints the summary for the real `content/` folder (0 questions, 12 topics, counting every node in the outline, and 3 tags) and exits with 0.
- `make check` passes. The new CI step can't be checked before the commit, because CI runs only on a push. Say in your report that it first runs on the owner's next push.

## Completion notes
- `features/import_questions/cli.py` reads the files in `_run`. 2D replaces the "not implemented yet" branch there, which returns 2. `register` doesn't give `_run` the `deps` yet, so 2D must pass them in.
- `hosts/cli.py`: each command sets `run` with `parser.set_defaults(run=...)`, a function that takes the parsed arguments and returns the exit code. `main` calls it.
- `AppDeps` and `Settings` have `content_dir`. Tests that don't use it pass `Path("unused")`.
- Two errors added to the ones above: a missing `questions/` folder, and a file that isn't UTF-8. Without the first, 2D's import could take a misnamed folder for an empty bank and retire every question.
- If `topics.yaml` or `tags.yaml` is missing, only problems with reading files are reported. The contents are checked once both exist.
- The command reads `Settings`, so `DATABASE_URL` must be set, but nothing connects to it. Checked with an address that has no database.
- It sends no telemetry.
- Changed in 2F: the command reads `tags.txt` and `questions/*.md`, and each message starts with the file and the line number.
