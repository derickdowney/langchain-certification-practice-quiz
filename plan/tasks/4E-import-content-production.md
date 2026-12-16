# 4E: Import the questions into production

**Needs:** 4D, 2D
**Implements:** plan/spec/question-bank.md ("Questions are content, not code"), plan/spec/architecture.md ("Migrations and imports")
**Who:** agent; the owner pushes and looks at the result

## Goal
The live site gets its questions, and from then on a change in `content/` goes live by being pushed to `main`, without releasing a new version of the app. GitHub Actions runs the same import command that developers use, straight against Neon.

## Read first
- Completion notes of 2D, 2E, 4A and 4D
- The `deploy` job in `.github/workflows/ci.yml`
- `backend/features/import_questions/cli.py`

## Decisions
- **The import runs on every deploy,** not only when `content/` changed. It compares the files with the database, so when nothing changed it does nothing and takes about a second. There is then no rule about changed files that could skip an import by mistake. The job wakes the database anyway, for the migrations.
- **It runs last,** after the new version is live. Content that needs new code then never arrives before that code.
- **Rolling back the app doesn't roll back the questions.** To undo a change in content, revert its commit.

## Steps
1. Add a last step to the `deploy` job, "Import questions", which runs whether or not the app changed:
   - Read `/langchain-quiz/deploy/DATABASE_URL` and mask it, in the same way as the migration step. Use the direct address, not the pooled one.
   - Run `uv run python -m bootstrap.cli import-questions` in `backend/`. Its one-line summary in the log says what changed.
2. After the import, check that the site serves what was imported. The command prints the bank version, and `curl -s https://langchain-quiz.com/api/question-bank | jq -r .version` must give the same one. Make the step fail if it doesn't.
3. In `content/README.md`, say how a change goes live: push it to `main`, and once CI passes it is on the site. Say that removing a question from the files retires it on the live site too.
4. In plan/CONVENTIONS.md, under "Deploys", add that each push also imports `content/`.
5. Commit, then ask the owner whether to push, as in 4D.

## Out of scope
- Real questions (phase 8)
- Checking the files, which CI already does before the deploy (2B)

## Done when
- `make check` passes, and actionlint reports nothing (the command is in 4D).
- The first run's log says `questions: added 10`, and 12 topics. Started again by hand, it reports no changes and the same bank version.
- https://langchain-quiz.com shows "10 questions ready", and the owner has taken a whole quiz there.
- A commit that only changes the wording of one placeholder question reports `revised 1`, and the new wording is on the site after a reload. The Lambda version that is live stays the same.
- The log doesn't show the database address.

## Completion notes
_Not started._
