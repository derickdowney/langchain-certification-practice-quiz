# 5J: End-to-end tests for both modes

**Needs:** 3H, 5I, 5K
**Implements:** plan/spec/quiz-modes.md, plan/spec/history.md, plan/spec/architecture.md (Playwright)
**Who:** agent

## Goal
Real-browser tests cover what phase 5 added: an exam from start to history, the topic and tag filters, and practicing flagged and missed questions. From 4D on, every push to `main` deploys, so these tests are what keeps a broken quiz off the live site.

## Read first
- Completion notes of 3H and of all the other phase 5 tasks except 5L. This file was written before the phase 5 tasks were done. Where a name or a text here differs from their notes, use theirs.
- `frontend/e2e/quiz.spec.ts`, `frontend/playwright.config.ts`

## The test questions
`frontend/e2e/content/` has 10 questions. Answered as in `QUESTIONS` in `quiz.spec.ts`, the two marked ✗ are wrong:

| Topic | Question | Section | Tags |
|---|---|---|---|
| A → Module 1 → Topic One | What color is a clear daytime sky? | Build | |
| | ✗ Select all the even numbers. | Test | numbers |
| A → Module 1 → Topic Two → Subtopic Alpha | What does this print? | Build | code, numbers |
| | Water is wet. | Deploy | |
| A → Module 1 → Topic Two → Subtopic Beta | Which of these creates a Python dictionary? | Deploy | code |
| | Which of these is NOT a fruit? | Monitor | |
| A → Module 2 → Topic Three | Select all the numbers greater than 10. | Test | numbers |
| | How many apples are left? | Build | numbers |
| B → Module 1 → Topic Four | ✗ The sun is cold. | Deploy | |
| | Select all the weekend days. | Monitor | |

A and B stand for "Placeholder Course A" and "Placeholder Course B", and the tags' names start with `placeholder-`.

## Steps
1. Move `QUESTIONS`, `acceptDisclaimer`, `questionOnScreen` and `answer` out of `quiz.spec.ts` into `e2e/helpers.ts`. Import it as `"./helpers.ts"`, with its extension: this folder is checked with Node's module rules, and the build fails without it.
2. `e2e/exam.spec.ts`, one test:
   - Choose Exam Mode ("10 questions"), and answer all questions as in `QUESTIONS`. `answer` works in both modes. Reload the page at question 6, which must come back.
   - No question says "Correct" or "Incorrect", and the sections come in the order Build, Test, Deploy, Monitor.
   - The results: 80%; Build 3 of 3 (100%), Test 1 of 2 (50%), Deploy 2 of 3 (66%), Monitor 2 of 2 (100%); 10 questions in the list, and 2 with "Only show the ones I got wrong".
   - "Back to the start", then "Your history": one row with "Exam Mode" and "80% (8 of 10)". Its details show the same score and 10 questions.
3. `e2e/practice.spec.ts`, two tests:
   - **Filters:** "Topic Two (4)" ticks its subtopics and gives 4 questions. With the tag `placeholder-numbers` it gives 1, "What does this print?". "Topic Four" with the tag `placeholder-code` gives "No question matches" and a disabled button.
   - **Flags and retry:** on "Topic One", flag the question that gets the right answer, and answer the other one wrong. Then "Only the ones I flagged (1)" starts a quiz of the first, and "Only the ones I got wrong last time (1)" a quiz of the second.
4. Find things by role and text, as a visitor would, and not by CSS class.

**Two traps:**
- `questionOnScreen` doesn't wait. First wait for the heading "Question 1 of 2", or it looks before the question is there.
- Playwright answers every browser dialog with "Cancel" unless the test handles it. Starting a quiz while another one has answers opens one (5A), so the new quiz wouldn't start.

A version of these tests ran against a scratch copy of the finished phase before this file was written. All 6 tests passed in about 9 seconds, several times in a row.

## Out of scope
- Signing in (6J), and checks against production (7E)
- Other browsers than Chromium

## Done when
- `make check` passes, and `make e2e` passes three times in a row.
- The exam test fails if an expected section score is changed, and the retry test fails if the flag is never clicked. Undo both changes.
- Ports 8001 and 4173 are free afterwards.
- After a push, the owner sees the job `e2e` pass on GitHub.

## Completion notes
_Not started._
