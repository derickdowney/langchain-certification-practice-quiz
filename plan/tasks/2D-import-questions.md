# 2D: Import questions into the database

**Needs:** 2B, 2C
**Implements:** plan/spec/question-bank.md, plan/spec/bank-loading.md (bank version)
**Who:** agent

## Goal
Make `import-questions` sync the validated content into the database:
- new questions are added
- changed questions get a new revision
- removed questions are retired
- questions that come back are restored
- a new bank version is published whenever anything changed

Running the command twice changes nothing the second time. Content changes need only this command, never a code change (plan/spec/question-bank.md).

## Read first
- Completion notes of 2A, 2B and 2C
- `backend/features/import_questions/` (handler, cli), `backend/shared/models.py`
- `backend/features/get_health/db.py`, for the `db.py` pattern

## Steps
1. In `handler.py`, add a pure planning step: `plan_sync(bank: Bank, current: CurrentState) -> SyncPlan`.
   - `CurrentState` holds:
     - the topics, by path (id, position, retired or not)
     - the questions, by id (retired or not, and the latest revision's `number` and `content_hash`)
     - the latest publication's version
   - `SyncPlan` lists:
     - topics to add, re-order, retire and restore
     - questions to add, each with revision 1
     - new revisions, each with the question id and the next `number`
     - questions to retire and questions to restore. A restored question also gets a new revision if its content changed.
     - the new bank version, or `None` if it is unchanged
   - The **bank version** is the first 16 hex characters of the SHA-256 of the canonical JSON of two lists: the topic paths in outline order, and the published questions' (`id`, `content_hash`) pairs sorted by id. It depends only on the content, so the same content gives the same version in every environment.
2. Create `db.py`:
   - `lock_import(session) -> None`: runs `SELECT pg_advisory_xact_lock(<a fixed constant>)`, so two imports can never interleave. It must run before `load_current_state`, in the same transaction. Taking the lock only when applying would let two imports both plan from the same old state, and the second would then fail or add duplicate revisions.
   - `load_current_state(session) -> CurrentState`
   - `apply_plan(session, plan, bank) -> None`. It inserts or updates rows as the plan says, and inserts a `bank_publications` row when the version changed.
3. Update `cli.py`. Without `--check`, the command:
   - validates the content, and stops with exit code 1 on errors
   - opens one session and transaction, then takes the lock, loads the current state, plans and applies, in that order
   - prints a summary, e.g. `added 3, revised 1, retired 0, restored 0, unchanged 12; bank version a1b2c3d4e5f60718 (new)`
   - with `--dry-run`, prints the plan and rolls back instead of committing
4. Add a Makefile target `import-questions`: `cd backend && uv run python -m bootstrap.cli import-questions`.
5. In `test_handler.py`, cover `plan_sync`:
   - empty database: everything is added and a version is set
   - nothing changed: an empty plan, with no new version
   - an edited prompt: revision 2
   - a question removed from the files: it is retired
   - a question back in the files: it is restored, with a new revision only if it changed
   - a question moved to another topic: a new revision
   - the outline re-ordered: the positions update and there is a new version
   - the same content gives the same version
6. In `test_db.py`, using `db_session`:
   - importing twice: the second run changes nothing
   - editing, then importing: revision 2 exists and revision 1 is unchanged
   - retiring, then restoring, works

## Out of scope
- Serving the bank to the browser (3A)
- Importing into production (4E)
- The placeholder questions (2E)

## Done when
- `make check` passes.
- On the development database, `make import-questions` succeeds with the current content. Running it again reports no changes and the same version.
- `--dry-run` prints the plan and leaves the database unchanged, which you can confirm with `docker compose exec db psql -U quiz -c 'select count(*) from bank_publications'` before and after.

## Completion notes
_Not started._
