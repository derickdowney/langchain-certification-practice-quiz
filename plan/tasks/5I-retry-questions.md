# 5I: Practice flagged or missed questions

**Needs:** 5H
**Implements:** plan/spec/quiz-modes.md (Practice Mode: retry), plan/spec/observability.md (quiz settings)
**Who:** agent; the owner tries it

## Goal
Practice Mode can ask only the questions the visitor flagged, or only the ones they got wrong last time. After an exam, the misses can then be practiced on their own until none are left.

## Read first
- Completion notes of 5B, 5C, 5F, 5G, 5H and 5K (if it's done). This file was written before those tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/features/configure_quiz/`, `frontend/src/features/flag_question/`, `frontend/src/shared/attempts/`

## Decisions
- **Missed means that the newest answer was wrong,** in any finished attempt of either mode. A right answer takes the question off the list. The list isn't stored: it is worked out from the attempts each time.
- **It is one more filter.** With topics or tags chosen as well, a question must match all of them.
- **Only questions that are still in the bank count.** A flag or a miss can belong to a retired question.
- **The choice only shows once there is something to retry,** so a first visit isn't cluttered. An option with nothing in it is disabled and shows "(0)".

## Steps
1. In `src/shared/quiz_settings.ts`, add `only: "flagged" | "missed" | null` to `PracticeSettings`, and `only: null` to `DEFAULT_SETTINGS`.
2. In `configure_quiz/logic.ts`:
   - `missedQuestions(attempts): Set<string>` gives the IDs. `useAttempts()` gives the newest attempt first, so go through them from the last to the first: a wrong answer adds the question, and a right one removes it.
   - `matchingQuestions` and `practiceQuestions` get a parameter `ids: ReadonlySet<string> | null`, the only questions to choose from, or `null` for all.
3. In `ConfigureQuizPage.tsx`, add the fieldset "Questions" as the first of the Practice options, with three radio buttons: "Any question", "Only the ones I flagged (3)" and "Only the ones I got wrong last time (5)".
   - The flagged IDs come in through a new prop, `flagged`. `SetupRoute.tsx` gets them from `useFlags()`, because flags are another slice.
   - The missed ones come from `useAttempts()` in `shared/attempts/`.
4. In `take_quiz`: raise `QUIZ_FORMAT`, and add `quiz.only` to `quizAttributes` ("flagged", "missed" or "all"). Add `app.quiz.only` to the table in plan/spec/observability.md.
5. In the history (5G), show the choice with the topics and tags: "flagged questions" or "questions to retry". Attempts saved before this task have no `only`, and must still open.
6. Tests: a question missed and then answered right, missed again later, two attempts in both orders, a retired question, the filter together with a topic, and the disabled option at 0.

## Out of scope
- A button on the results page that starts the retry directly
- Missed questions from the server's history (6G), and flags from the server (6H)

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank: a first visit shows no "Questions" part. After an exam with 3 wrong answers it offers 3. A retry with 2 of them right leaves 1.
- The history shows that retry as a Practice Mode quiz of "questions to retry".
- The owner has tried it. Stop the servers you started.

## Completion notes
_Not started._
