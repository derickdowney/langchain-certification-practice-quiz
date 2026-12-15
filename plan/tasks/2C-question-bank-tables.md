# 2C: Database tables for the question bank

**Needs:** 1C
**Implements:** plan/spec/history.md (history linked to revisions), plan/spec/question-bank.md, plan/spec/architecture.md (database)
**Who:** agent

## Goal
Store topics, questions, question revisions and bank publications. With these tables, the import (2D) can sync content, and attempts (phase 6) can point at the exact revision a user saw. Revisions are never changed or deleted, which keeps old history accurate when questions change.

## Read first
- Completion notes of 1C
- `backend/shared/models.py`, `backend/conftest.py`

## Steps
1. In `shared/models.py`, add these tables as typed SQLAlchemy 2.x models (`Mapped[...]`, `mapped_column`):
   - **`topics`**
     - `id`: integer identity, primary key
     - `path`: `ARRAY(Text)`, not null, unique
     - `position`: int, not null. This is the course order.
     - `retired_at`: timestamptz, nullable
   - **`questions`**
     - `id`: text primary key. This is the permanent ID from the YAML.
     - `tags`: `ARRAY(Text)`, not null, with the server default `'{}'`. These are the question's current tags. They are here and not on the revision, because changing them doesn't create a revision.
     - `created_at`: timestamptz, not null, defaults to `now()`
     - `retired_at`: timestamptz, nullable
   - **`question_revisions`**
     - `id`: integer identity, primary key
     - `question_id`: foreign key to `questions.id`, not null, indexed
     - `number`: int, not null, counting 1, 2, … within each question
     - `content_hash`: text, not null
     - `topic_id`: foreign key to `topics.id`, not null
     - `type`: text, not null, with a check constraint allowing only `single_choice`, `multiple_select` and `true_false`
     - `section`: text, not null, with a check constraint allowing only `build`, `test`, `deploy` and `monitor`
     - `prompt`: text, not null
     - `choices`: JSONB, not null: a list of `{id, text, correct}`
     - `sources`: JSONB, not null: a list of strings
     - `created_at`: timestamptz, not null, defaults to `now()`
     - unique on (`question_id`, `number`)
   - **`bank_publications`**
     - `id`: integer identity, primary key
     - `version`: text, not null. It is not unique, because content can change back to an earlier state.
     - `question_count`: int, not null
     - `published_at`: timestamptz, not null, defaults to `now()`

   Use check constraints on text columns, not Postgres enum types, because enums are awkward to change in later migrations. Give each `CheckConstraint` a short `name=`, such as `"type"` or `"section"`. The naming convention from 1C (`ck_%(table_name)s_%(constraint_name)s`) needs one, and SQLAlchemy raises an error without it.
2. Add docstrings that state these rules:
   - A question's current revision is the one with the highest `number`.
   - A question is published while `retired_at` is null.
   - The live bank version is the `bank_publications` row with the highest `id`.
   - Revisions are append-only.
   - A question's tags belong to the question, not to a revision, and can change at any time.
3. Run `make migration name="question bank tables"`. Read the generated file and fix it if needed, checking the `ARRAY`/JSONB types, the check constraints and the identity columns. Then run `make migrate` on the development database.
4. Write `shared/test_models.py`, using `db_session`:
   - inserting a topic, a question and a revision works
   - a question inserted without tags has an empty list, and one inserted with tags keeps them
   - a revision with `type="essay"` is rejected
   - a duplicate (`question_id`, `number`) is rejected
   - the drift test from 1C still passes

## Out of scope
- Syncing content into these tables (2D)
- Users, attempts and flags (phase 6)

## Done when
- `make migrate` creates the tables in the development database.
- `(cd backend && uv run alembic downgrade -1 && uv run alembic upgrade head)` works on the development database.
- `make check` passes.

## Completion notes
- The models are `Topic`, `Question`, `QuestionRevision` and `BankPublication` in `shared/models.py`. They have no `relationship()`s: queries join on the ids.
- `Base.type_annotation_map` makes `Mapped[str]` a `text`, `Mapped[list[str]]` a `text[]` and `Mapped[datetime]` a `timestamptz`. JSONB columns name their type themselves.
- `question_id` has no index of its own. The unique constraint on (`question_id`, `number`) already has one that starts with `question_id`.
- The database doesn't enforce "append-only". That is a rule for the code that writes revisions (2D).
- The first migration is `20261215_3defdfd4767b_question_bank_tables.py`. It needed no edits.
- `make migration` can print "Line too long" errors. They come from its lint step, which runs before its formatting step fixes them, and they are harmless.
