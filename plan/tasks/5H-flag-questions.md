# 5H: Flag questions

**Needs:** 5G
**Implements:** plan/spec/quiz-modes.md ("Both modes": flag questions), plan/spec/history.md (flags are stored like history), plan/spec/observability.md
**Who:** agent; the owner looks at the result

## Goal
Visitors can flag a question to come back to later: during a quiz in either mode, in the list after an exam, and in the history. Flags stay in the browser until they're taken off. 5I makes a quiz from them.

## Read first
- Completion notes of 3G, 3J, 5A, 5E and 5G. This file was written before the phase 5 tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/features/take_quiz/`, `frontend/src/features/review_results/QuestionList.tsx`, `frontend/src/app/`, `frontend/src/shared/database.ts`

## Decisions
- **Flags are their own slice,** `flag_question`, like the backend slice planned for phase 6. The host passes its button to the quiz and to the list of questions as a prop, as it does with the results.
- **One button whose text says what a click does:** "⚐ Flag question", and on a yellow background "⚑ Remove flag". The choices of a multiple select question are checkboxes, so a checkbox for the flag would look like one more answer.
- **On the question card, the button is at the right end of the last row,** after "Next question". Tab still goes from the heading to the first choice. On a narrow phone it wraps below.
- **One entry per flag in IndexedDB,** not one list, so that two open tabs don't undo each other's flags.
- **A flag belongs to the question, not to a revision or an attempt.** It stays when the question is edited.

## Steps
1. In `src/shared/database.ts`, raise `VERSION` and add the store `flags`. The key is the question's ID.
2. Create `src/features/flag_question/`:
   - `store.ts`: `readFlags(): Promise<string[]>` gives the IDs (`getAllKeys`). `writeFlag(questionId, flagged)` puts `{ question_id, flagged_at }`, with the time in UTC, or deletes it. Both allow for a blocked IndexedDB.
   - `useFlags.ts`: `{ flagged, setFlag }`, built like `useSavedQuiz` (5A): the copy in memory counts and is written in the background. `flagged` is `undefined` while it's being read.
   - `FlagButton.tsx`, with the prop `questionId`. It is disabled until the flags are read: an earlier click would be undone when they arrive. A click records the span `question.flag` with `question.id` and `question.flagged`.
3. Give `TakeQuizPage` and `QuestionList` the prop `renderFlag: (questionId: string) => ReactNode`. `QuestionCard` gets the button as `flagButton`, and puts it in one row with its main button. It is a `type="button"`, so it never submits an answer.
4. In `src/app/`, pass `renderFlag` to the quiz of both modes, to the list after an exam, and to the list in `AttemptRoute.tsx`.
5. Style it in `global.css`.
6. Tests: flagging and taking the flag off, a refresh keeps the flag, the same question shows its flag in the quiz and in the list, the recorded span, and flagging a question doesn't answer it.
7. In plan/spec/observability.md, add `question.flag` to the table of spans, with `app.question.id` and `app.question.flagged`. It has no quiz attributes, because the history has no running quiz. The row "all three" then says which three.

## Out of scope
- A quiz of only flagged questions (5I)
- A list of all flags, and notes on a flag
- Flags on the server (6H), and moving them into an account (6I)

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank: flag a question in a practice quiz, then take an exam. The same question shows "Remove flag" there, in "Every Question", and in the history. After a reload it still does.
- Flagging doesn't move anything else on the page. Nothing scrolls sideways at 320 px wide.
- The owner has looked at it, and sees `question.flag` in Honeycomb, in the dataset `langchain-quiz-web`. Stop the servers you started.

## Completion notes
_Not started._
