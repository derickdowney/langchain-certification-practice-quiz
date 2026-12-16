# 3A: Serve the question bank at `GET /api/question-bank`

**Needs:** 1F, 2D, 2E
**Implements:** plan/spec/bank-loading.md, plan/spec/observability.md (question bank version)
**Who:** agent

## Goal
The browser downloads the whole published question bank as one JSON file, then runs quizzes without the server. On later visits it asks whether its copy is still current, and the server answers `304 Not Modified` without sending the bank again, after a single small query.

## Read first
- Completion notes of 1F, 2A, 2C and 2D
- `backend/features/get_health/`: the pattern for a slice
- `backend/shared/models.py`, `backend/hosts/web.py`, `backend/shared/test_telemetry.py`
- `backend/features/import_questions/test_cli.py`: the `deps_with_database` fixture, for `test_web.py`

## The response
`200`, with the headers `ETag: "1-fc7313207e5e7c39"` and `Cache-Control: no-cache` (keep a copy, but check it each time):
```json
{
  "format": 1,
  "version": "fc7313207e5e7c39",
  "topics": [["Placeholder Course A"], ["Placeholder Course A", "Module 1"]],
  "questions": [
    {
      "id": "placeholder-sky-color",
      "revision_id": 1,
      "type": "single_choice",
      "section": "build",
      "topic": ["Placeholder Course A", "Module 1", "Topic One"],
      "prompt": "What color is a clear daytime sky?",
      "choices": [{"id": 0, "text": "Green", "correct": false}],
      "tags": []
    }
  ]
}
```
- **`format`** is a constant in the code. It goes up whenever a code change alters the JSON's shape. The ETag is `"<format>-<version>"`, so a browser never keeps a shape that it can't read.
- **`topics`** has the path of every topic that isn't retired, in course order, including parents and topics with no questions.
- **`questions`** has every question that isn't retired, at its latest revision (the highest `number`), sorted by topic position and then `id`. `revision_id` is `question_revisions.id`: saved attempts will point at it (phase 6).
- The correct answers are included. That is an accepted trade-off (plan/spec/bank-loading.md).
- `sources` is left out, because no screen shows it.

Other answers:
- **`304`**, with the same two headers and no body, when `If-None-Match` has the current ETag.
- **`503`** with `{"detail": "No question bank has been published yet"}` when `bank_publications` is empty.

## Steps
1. Create `features/get_question_bank/` with an `__init__.py` and `handler.py`:
   - `BANK_FORMAT = 1`
   - frozen dataclasses `BankChoice`, `BankQuestion` and `QuestionBank(version, topics, questions)`; `NotModified(version)`; and the error `NotPublished`
   - `bank_tag(version: str) -> str`, which gives `1-fc7313207e5e7c39`
   - `class GetQuestionBank`, whose `__init__` takes `load_version: Callable[[], str | None]` and `load_bank: Callable[[str], QuestionBank]`. `__call__(self, known_tags: Collection[str]) -> Result[QuestionBank | NotModified, NotPublished]` loads the version first, and loads the bank only if `bank_tag(version)` isn't in `known_tags`.

   **Load the version before the questions.** If an import commits between the two, the browser gets new questions under the old version, and its next check fixes that. The other way round, it would keep old questions under the new version until the bank changed again.
2. Create `db.py`:
   - `load_version(session) -> str | None`: the version of the publication with the highest `id`
   - `load_bank(session, version) -> QuestionBank`: one query for the topics and one for the questions. Get each question's latest revision with `distinct_on`, as `load_current_state` in `features/import_questions/db.py` does. Don't import from that slice.
3. Create `web.py` with `make_router(deps)` and `GET /question-bank`:
   - Pydantic models for the response: `QuestionBankResponse` and the models inside it.
   - Declare `response_model=QuestionBankResponse`, and list `304` and `503` under `responses`. The function can then return either the model or a plain `Response`, which the `304` needs because it has no body.
   - Read `If-None-Match` with `Annotated[str | None, Header()]`. It can list several ETags, separated by commas, and each can start with `W/`, which some proxies add. Remove the `W/` and the quotes before comparing.
   - Call `set_attributes` with `bank.version` and `bank.not_modified`, plus `bank.question_count` when the bank is sent. When nothing is published, set none of them.
4. Register the slice in `hosts/web.py`.
5. Write the tests:
   - `test_handler.py`, with fakes: sends the bank; answers not modified without calling `load_bank`; sends the bank when the known tag has an old version or another format; reports `NotPublished`; loads the version before the bank.
   - `test_db.py`, with rows added through `db_session`: the latest publication wins, even when an earlier version comes back; only the latest revision is returned; retired questions and topics are left out; topics are in course order; tags are included.
   - `test_web.py`: the whole body of a `200`, with its two headers; a `304` with no body for the exact ETag, for `W/"..."` and for a list; a `200` for an old ETag; a `503` when nothing is published.

## Out of scope
- Storing the bank in the browser, and any frontend code (3C)
- Grading (3B)
- Compressing the response: the bank is well under 1 MB. Decide in 4B, together with how Lambda sends it.

## Done when
- `make check` passes.
- With Postgres running, the placeholder bank imported (`make import-questions`) and `make dev-backend` running in the background:
  - `curl -si localhost:8000/api/question-bank` shows `200`, the `ETag` and 10 questions
  - the same command with `-H 'If-None-Match: <that ETag>'` shows `304` and no body
- Both requests show up as traces in Honeycomb's `development` environment, with `app.bank.version` and `app.bank.not_modified`. The `304` trace has one `SELECT`. The owner checks this, unless the Honeycomb tools are connected.
- The dev server is stopped, and port 8000 is free.

## Completion notes
- The slice is `features/get_question_bank/`, with the names from the steps. `parse_tags` and `cache_headers` are in `web.py`.
- Questions are sorted by topic position and `id` in Python, because `DISTINCT ON` needs the query itself to sort by question first.
- `If-None-Match: *` isn't treated specially: it gets the whole bank. Browsers don't send it.
- The `200` for the 10 placeholder questions is 4,901 bytes, uncompressed. It runs three `SELECT`s (version, topics, questions); the `304` runs one.
- The owner saw the `304` trace in Honeycomb with one `SELECT` and `app.bank.not_modified = true`. To make a trace easy to find, send a `traceparent` header with a trace ID you choose, then filter on `trace.trace_id`. Honeycomb may then report a missing root span, which is harmless.
- For 3C: the `ETag` is `"1-<version>"`, quotes included, and the body has `format` and `version` separately.
