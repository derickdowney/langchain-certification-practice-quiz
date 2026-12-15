# 2D: Import questions into the database

**Needs:** 2B, 2C
**Implements:** plan/spec/question-bank.md, plan/spec/bank-loading.md (bank version)
**Who:** agent

## Goal
Make `import-questions` sync the validated content into the database:
- new questions are added
- changed questions get a new revision
- changed tags are updated in place, without a new revision
- removed questions are retired
- questions that come back are restored
- a new bank version is published whenever anything changed

Running the command twice changes nothing the second time. Content changes need only this command, never a code change (plan/spec/question-bank.md).

## Read first
- Completion notes of 2A, 2B and 2C
- `backend/features/import_questions/` (handler, cli), `backend/shared/models.py`
- `backend/features/get_health/` (`handler.py`, `db.py`, `web.py`): the pattern for a handler class whose dependencies are `db.py` functions, bound to a session by the adapter

## Steps
1. In `handler.py`, add a pure planning step: `plan_sync(bank: Bank, current: CurrentState) -> SyncPlan`.
   - `CurrentState` holds:
     - the topics, by path (id, position, retired or not)
     - the questions, by id (retired or not, their tags, and the latest revision's `number` and `content_hash`)
     - the latest publication's version
   - `SyncPlan` lists:
     - topics to add, re-order, retire and restore
     - questions to add, each with revision 1
     - new revisions, each with the question id and the next `number`
     - questions to retag: those already in the database whose tags differ from the files, including restored ones. Compare them as sorted lists (`Question.tags` is already sorted). A question to add gets its tags when it is inserted, so it isn't listed here.
     - questions to retire and questions to restore. A restored question also gets a new revision if its content changed.
     - the new bank version, or `None` if it is unchanged
   - The **bank version** is the first 16 hex characters of the SHA-256 of the canonical JSON of two lists: the topic paths in outline order, and the published questions' (`id`, `content_hash`, `tags`) triples sorted by id. `content_hash` doesn't cover tags, so they must be listed here: otherwise a change of tags would keep the old version, and browsers would never download it. The list of approved tags isn't part of the version, because the app uses only the tags that questions have. It depends only on the content, so the same content gives the same version in every environment.
2. Also in `handler.py`, add `class ImportQuestions`, following the `GetHealth` pattern:
   - `__init__` takes three functions: `lock: Callable[[], None]`, `load_current_state: Callable[[], CurrentState]` and `apply_plan: Callable[[SyncPlan, Bank], None]`.
   - `__call__(self, bank: Bank) -> SyncPlan` locks, loads the current state, plans with `plan_sync` and applies, in that order, then returns the plan.

   Keeping the order here, rather than in `cli.py`, keeps the adapter thin and lets a unit test check it.
3. Create `db.py`:
   - `lock_import(session) -> None`: runs `SELECT pg_advisory_xact_lock(<a fixed constant>)`, so two imports can never interleave. It must run before `load_current_state`, in the same transaction. Taking the lock only when applying would let two imports both plan from the same old state, and the second would then fail or add duplicate revisions.
   - `load_current_state(session) -> CurrentState`
   - `apply_plan(session, plan, bank) -> None`. It inserts or updates rows as the plan says, and inserts a `bank_publications` row when the version changed.
4. Update `cli.py`. Without `--check`, the command:
   - validates the content, and stops with exit code 1 on errors
   - opens one session and transaction, builds `ImportQuestions` with the `db.py` functions bound to that session (as `get_health/web.py` does with `ping`), and runs it
   - commits, then prints a summary of question and topic changes, e.g. `questions: added 3, revised 1, retagged 2, retired 0, restored 0, unchanged 12; topics: added 0, re-ordered 0, retired 0, restored 0; bank version a1b2c3d4e5f60718 (new)`
   - with a new `--dry-run` option, prints the plan and rolls back instead of committing
5. Add a Makefile target `import-questions`: `cd backend && uv run python -m bootstrap.cli import-questions`.
6. In `test_handler.py`, check that `ImportQuestions` calls `lock`, then `load_current_state`, then `apply_plan` (fakes that record the order). Then cover `plan_sync`:
   - empty database: everything is added and a version is set
   - nothing changed: an empty plan, with no new version
   - an edited prompt: revision 2
   - only the tags changed: the question is retagged, with no new revision but a new version
   - the prompt and the tags changed: both a new revision and new tags
   - a question removed from the files: it is retired
   - a question back in the files: it is restored, with a new revision only if it changed
   - a question moved to another topic: a new revision
   - the outline re-ordered: the positions update and there is a new version
   - the same content gives the same version
7. In `test_db.py`, using `db_session`:
   - importing twice: the second run changes nothing
   - editing, then importing: revision 2 exists and revision 1 is unchanged
   - changing only the tags, then importing: the tags are updated, and there is still one revision
   - retiring, then restoring, works

## Out of scope
- Serving the bank to the browser (3A)
- Importing into production (4E)
- The placeholder questions (2E)

## Done when
- `make check` passes.
- Do these on a development database that has never been imported into. If an import has already run, start fresh with `make db-reset && make migrate`: so far the development database holds nothing but imported content. At this point `content/` has the 12 placeholder topics from 2B and no questions.
  1. `(cd backend && uv run python -m bootstrap.cli import-questions --dry-run)` prints a plan that adds 12 topics, and `docker compose exec -T db psql -U quiz -c 'select count(*) from bank_publications'` still shows 0.
  2. `make import-questions` reports 12 topics added and a new bank version. The same `psql` count shows 1.
  3. `make import-questions` again reports no changes and the same version.

## Completion notes
- `plan_sync`, `bank_version`, `ImportQuestions` and the plan's types are in `features/import_questions/handler.py`. `bank_version(bank)` is public, and the CLI uses it to print the version.
- `CurrentTopic` has no `id`, unlike step 1: `apply_plan` reads the topic ids after it has added the new topics.
- Adding or moving a topic changes the position of every topic after it, so all of those count as re-ordered.
- Changing the format that `bank_version` hashes would give every environment a new version at its next import. That is harmless: browsers download the bank once more.
- `--check` and `--dry-run` can't be combined. `--dry-run` applies the plan and rolls back, so it also shows errors that the database would raise. It leaves gaps in the topic ids, which is harmless.
- To test a command that commits, `test_cli.py` builds a `sessionmaker` on `db_session.connection()` with `join_transaction_mode="create_savepoint"`. Its commits are then rolled back after the test.
- The development database now holds the 12 placeholder topics and one publication.
