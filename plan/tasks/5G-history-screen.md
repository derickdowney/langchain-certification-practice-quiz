# 5G: History screen

**Needs:** 5E, 5F
**Implements:** plan/spec/history.md
**Who:** agent; the owner looks at the result

## Goal
Visitors can look back at every quiz they finished in this browser: a list of attempts, and for each one the results and every question with its answer, as it was when they took it. Phase 6 shows the same screens for signed-in users, with attempts from the server (6G).

## Read first
- Completion notes of 3F, 5C, 5E and 5F. This file was written before the phase 5 tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/shared/attempts/`, `frontend/src/features/review_results/`, `frontend/src/app/`

## The screens

| Address | What it shows |
|---|---|
| `/history` | "Your history", where it's kept, and one row per attempt, newest first: the date and time as a link, the mode, the chosen topics and tags, and the score, e.g. "80% (8 of 10)". Without attempts: "You haven't finished a quiz yet." |
| `/history/<id>` | The mode and the date, then the same results as right after the quiz, and "Every Question" for both modes. An unknown ID: "This quiz isn't in your history", with a link to the list |

The setup screen gets a link, "Your history", below its form.

## Decisions
- **Say where the history is kept:** "Your finished quizzes are kept in this browser only. Clearing its data deletes them, and Safari also deletes them after about a week without a visit." Safari does that to every site's data.
- **The dates are in the visitor's own language and time zone,** through `toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })`, inside `<time dateTime={attempt.finished_at}>`.
- **Nothing here needs the API.** The bank is only used for the order of the topics.
- **Topics that aren't in the course outline any more come last.** `scoreByTopic` leaves them out today, which would hide questions from the scores.

Tried in headless Chrome: after the bank had changed, old attempts still showed the old wording, a deleted question and a renamed topic. With 200 exams of 300 questions each, the list was on screen after 0.05 s, or 0.15 s on a CPU six times slower. It needs no pages.

## Steps
1. In `src/shared/attempts/`:
   - `store.ts`: add `readAttempts()`, newest first, and `readAttempt(id)`, which returns `{ attempt, questions }` or `null`. `questions[i]` belongs to `attempt.answers[i]`. Errors give an empty list and `null`.
   - `useAttempts.ts`: the hooks `useAttempts()` and `useAttempt(id)`, through TanStack Query with `networkMode: "always"`. Keep the default `staleTime`, so each visit to a screen reads again. Both give `undefined` while reading. 6G changes only these two hooks.
2. Create the slice `src/features/view_history/`:
   - `logic.ts`: `describeAttempt(attempt)`, with the texts of a row. The percentage is rounded down, as on the results page.
   - `HistoryPage.tsx` and `AttemptPage.tsx`. `AttemptPage` gets `renderResults` as a prop, because the results are another slice.
3. In `src/app/`, add `AttemptRoute.tsx`, which gives `AttemptPage` a `<ResultsSummary>` and a `<QuestionList>`, and the two routes. While the bank is loading, or if it can't be loaded, pass no topics.
4. In `review_results/logic.ts`, let `scoreByTopic` add topics that aren't in `topics` at the end. Update its test, which expects them to be left out.
5. Add the link to `ConfigureQuizPage.tsx`, and the styles to `global.css`. On a phone, a row may wrap, but the date, mode and score all stay visible.
6. Tests: the order of the list, no attempts, both modes, an attempt without settings that were added later (such as `tags`), an unknown ID, and an attempt whose question isn't in the bank any more. Check the `dateTime` attribute and not the visible date, which depends on the machine's language and time zone.

## Out of scope
- Deleting attempts, and charts of progress over time
- Attempts from the server (6G), and moving them into an account (6I)
- Flags in the details (5H), and practicing missed questions (5I)

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank: after an exam and a practice quiz on "Topic One", the list has both, newest first. Their details show the same scores as right after each quiz.
- With the API stopped, both screens still open.
- At 320 px wide nothing scrolls sideways, and the owner has looked at both screens. Stop the servers you started.

## Completion notes
_Not started._
