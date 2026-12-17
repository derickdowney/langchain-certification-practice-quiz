# 5F: Save finished attempts in the browser

**Needs:** 5A, 5D
**Implements:** plan/spec/history.md (what an attempt records, and history without signing in), plan/spec/bank-loading.md (revision IDs)
**Who:** agent

## Goal
Every finished quiz is kept in the browser as an attempt: its mode, settings, questions, answers and times. The history (5G) and the retry of missed questions (5I) read them. Phase 6 sends the same JSON to the server, so this task fixes the format. Nothing new shows on the screen yet.

## Read first
- Completion notes of 5A, 5C, 5D and 5K. This file was written before those tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/shared/database.ts`, `frontend/src/shared/quiz_settings.ts`, `frontend/src/features/take_quiz/`

## The format
In `src/shared/attempts/attempt.ts`. The names are in snake_case because this is the JSON that 6E's API receives.
```ts
export interface Attempt {
  /** The quiz's random ID. Saving the same attempt twice changes nothing. */
  id: string;
  mode: QuizMode;
  /** `null` in Exam Mode, which has no options. */
  settings: PracticeSettings | null;
  bank_version: string;
  /** Both in UTC, e.g. `2026-12-16T21:43:42.000Z`. */
  started_at: string;
  finished_at: string;
  /** One for each question, in the order they were asked. */
  answers: AttemptAnswer[];
}

export interface AttemptAnswer {
  question_id: string;
  /** The exact version of the question that the visitor saw. */
  revision_id: number;
  /** The ids of the chosen choices. */
  selected: number[];
  /** The browser's own grading. The server grades again and ignores this. */
  correct: boolean;
}
```
- **The score isn't in it.** It follows from the answers. An exam of 300 questions is about 22 KB.
- **Attempts are never thrown away,** unlike a quiz in progress. Later fields are optional, and the code that reads them allows for attempts without them. If an old field must change, convert the stored attempts in `upgrade` in `database.ts`.

## Decisions
- **The questions are saved too,** in a store of their own, once for each revision. The bank only has the newest version of each question, and the history must show what the visitor saw, even after an edit or when the question is retired. Many attempts share the same questions, so they aren't part of the attempt.
- **`shared/attempts/`,** because the quiz writes attempts, the history reads them (5G), the setup screen looks for missed questions (5I), and phase 6 sends them.
- **Saved in the click handler of "See results",** next to `quiz.finish`. An effect would run again after a refresh of the results.
- **If saving fails,** for example because IndexedDB is blocked, the results still show. The attempt is then missing from the history.

## Steps
1. In `src/shared/database.ts`, raise `VERSION` and add two stores: `attempts` (the key is the attempt's `id`) and `revisions` (the key is `revision_id`, the value is the question as it is in the bank).
2. Create `src/shared/attempts/attempt.ts` with the types above, and `store.ts` with `saveAttempt(attempt, questions)`. It writes the attempt and its questions with `put`, in one transaction, and ignores errors.
3. In `take_quiz/logic.ts`:
   - Add `startedAt` to `Quiz`, and pass it into `startQuiz`, like the ID. Raise `QUIZ_FORMAT`.
   - Add `toAttempt(quiz, finishedAt): Attempt`. `correct` comes from `isCorrect` in `shared/grading.ts`.
4. `useStartQuiz.ts` passes `new Date().toISOString()`. `TakeQuizPage.tsx` saves the attempt when the last question is done.
5. Tests:
   - `toAttempt`: both modes, the order of the answers, and a right and a wrong answer
   - `saveAttempt`: saving the same attempt twice leaves one, two attempts with the same questions store each question once, and a blocked IndexedDB throws nothing
   - the page: finishing saves one attempt, and a refresh of the results doesn't add another
6. Write the format into plan/spec/history.md, with a short example, because 6E and 6I build on it. Add the tags to the settings listed there. In plan/CONVENTIONS.md, add `attempts/` to the frontend's `shared/`.

On a developer's machine, `make db-reset` gives out the same revision IDs again, so old attempts can then show the wrong questions. Clear the site's data in that case. In production, a revision ID is never used twice.

## Out of scope
- Showing the attempts (5G), and reading them for the retry (5I)
- The server's tables and API (6E), and moving attempts into an account (6I)
- Quizzes that were never finished. They aren't attempts.

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank: after an exam and a practice quiz on "Topic One", the database `langchain-quiz` has 2 entries in `attempts` and 10 in `revisions`. After reloading the results, it still has 2.
- plan/spec/history.md shows the format. Stop the servers you started.

## Completion notes
_Not started._
