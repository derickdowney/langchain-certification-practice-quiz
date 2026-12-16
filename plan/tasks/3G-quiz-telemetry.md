# 3G: Trace starting, answering and finishing a quiz

**Needs:** 1H, 3F, 3J
**Implements:** plan/spec/observability.md
**Who:** agent; the owner checks the traces, unless the Honeycomb tools are connected

## Goal
Honeycomb shows how people use the quiz: how many start one, how many finish it, how they score, and which questions are answered wrong most often. The quiz runs in the browser without calling the API, so no existing trace shows any of this.

## Read first
- Completion notes of 1F, 1H, 3E, 3F and 3J. This file was written before 3E and 3F were done. Where a name here differs from their notes, use theirs.
- `frontend/src/shared/telemetry.ts` and its test
- `backend/shared/telemetry.py`: `set_attributes`, whose `app.` prefix the new helper copies
- `frontend/src/features/take_quiz/`

## The spans
Every span carries the first group of attributes. Names are shown as Honeycomb sees them.

| Span | When | Attributes |
|---|---|---|
| all three | | `app.quiz.id`, `app.quiz.mode`, `app.quiz.order`, `app.quiz.question_count`, `app.bank.version` |
| `quiz.start` | the first question appears | |
| `quiz.answer` | an answer is submitted | `app.question.id`, `app.question.revision_id`, `app.question.type`, `app.question.section`, `app.answer.correct` |
| `quiz.finish` | "See results" | `app.quiz.correct_count`, `app.quiz.score_percent` |

- `app.quiz.id` is a random ID made for each quiz. **Only this ID ties a quiz's spans together,** so never rely on a span's parent. An answer given in one click is in the trace of the browser's `click` span, because it's recorded while that click is handled. A multiple select answer and `quiz.finish` come from the form's `submit` event, after the `click` span has ended, so each is a trace of its own. This was checked in a real browser, so don't try to fix it.
- `app.quiz.mode` is `practice` and `app.quiz.order` is `shuffled` for now. 5C, 5D and 5K add the real settings.
- `app.quiz.score_percent` is rounded down, as in 3F.
- The app version is already on every span, as `service.version` (1H). "Signed in or not" comes with 6D.
- None of this is personal data. Never add the text of a question or an answer: the question's ID is enough.

## Steps
1. In `src/shared/telemetry.ts`, add `recordAction(name: string, attributes: Record<string, string | number | boolean>): void`. It starts a span with `trace.getTracer("langchain-quiz-web")` (`trace` comes from `@opentelemetry/api`), adds `app.` to each attribute's name, and ends the span at once. Without a Honeycomb key, OpenTelemetry's own stand-in tracer does nothing, so the helper needs no check for that. Its docstring says never to pass personal data.
2. In `src/features/take_quiz/logic.ts`, add `id: string` to `Quiz`, and pass the ID into `startQuiz`, which keeps `logic.ts` free of browser APIs. `TakeQuizPage` creates it with `crypto.randomUUID()`, inside the same `useState(() => ...)` that starts the quiz. The ID is part of the quiz so that 5A saves it along with the rest.
3. In `TakeQuizPage.tsx`, call `recordAction`:
   - `quiz.answer` and `quiz.finish` in the functions that handle those events. Don't call it while rendering or inside a `setState` updater function: React's `StrictMode` runs both twice in development.
   - `quiz.start` in an effect, with a `useRef` that remembers it was sent, because `StrictMode` also runs effects twice. Refs keep their value between the two runs.

   No other file in the slice imports telemetry.
4. Write the tests:
   - `telemetry.test.ts`: `recordAction` starts and ends one span with prefixed attributes (`vi.spyOn(trace, "getTracer")`), and does nothing harmful when tracing never started.
   - `TakeQuizPage.test.tsx`, with `recordAction` mocked and inside `<StrictMode>`: a whole quiz records one `quiz.start`, one `quiz.answer` per question and one `quiz.finish`, all with the same `quiz.id`. Check the attributes of one right answer, one wrong answer and the finish.
5. Add the table of spans above to plan/spec/observability.md, under "Telemetry setup", so that later alerts and boards (phase 7) use the right names. In plan/CONVENTIONS.md, under "Telemetry", name `recordAction` as the frontend's helper for user actions.

## Out of scope
- Loading the bank: the request is already traced, and the backend adds `app.bank.version` (3A)
- Exam Mode and the Practice Mode settings (5C, 5D, 5K)
- Attributes about the user (6D)
- Boards, SLOs and alerts (phases 4 and 7)

## Done when
- `make check` passes.
- `(cd frontend && npm ls @opentelemetry/api)` still shows a single version.
- With both dev servers running in the background, and `VITE_HONEYCOMB_API_KEY` set in `frontend/.env.local` (from 1H), someone takes a whole quiz of 10 questions. In Honeycomb's `development` environment, dataset `langchain-quiz-web`, a query for spans whose `name` starts with `quiz.`, grouped by `name` and `app.quiz.id`, shows 1 `quiz.start`, 10 `quiz.answer` and 1 `quiz.finish` with the same ID. The score on `quiz.finish` matches the one on the page. Spans are sent in batches, so allow them a few seconds. The owner checks this, unless the Honeycomb tools are connected.
- The servers you started are stopped.

## Completion notes
- `recordAction` is in `frontend/src/shared/telemetry.ts`. Only `TakeQuizPage.tsx` calls it. Its `quizAttributes` function builds the attributes that every span carries: 5C, 5D and 5K put the real mode and settings there.
- `startQuiz` takes the quiz's ID as its first argument.
- The rounded-down percentage is worked out in `TakeQuizPage.tsx` as well as in `review_results/logic.ts`, because slices don't import each other and only two use it. If one changes, change both.
- The new page test fails without the `useRef` guard, so it does catch a start that is recorded twice.
- Checked in headless Chrome on the running site: Honeycomb accepted 1 `quiz.start`, 10 `quiz.answer` and 1 `quiz.finish` with the same ID. The owner then saw them in Honeycomb.
- When looking for these spans, choose the dataset `langchain-quiz-web`. `langchain-quiz-api` has only the backend's spans, so `app.quiz.` fields don't appear there.
