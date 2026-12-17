# 5E: Exam results

**Needs:** 3F, 5D
**Implements:** plan/spec/quiz-modes.md (Exam Mode results: score per section, and every question with its correct answer), plan/spec/scope.md (the open question about a passing score)
**Who:** agent; the owner looks at the result

## Goal
After an exam, the visitor sees how they did in each of the four sections, and can go through every question with their own answer and the correct one. The history (5G) shows the same list for past quizzes in both modes.

## Read first
- Completion notes of 3D, 3F, 3J and 5D. This file was written before 5D was done. Where a name here differs from its notes, use that one.
- `frontend/src/features/review_results/`, `frontend/src/features/take_quiz/QuestionCard.tsx`, `frontend/src/app/routes.tsx`

## Decisions
The owner agreed to the first three:
- **The sections are one table in the exam's order,** with "7 of 10 (70%)" in each row, above "Score per Topic". Two lists, as for the topics, would mix up an order that people know by heart.
- **The same colors as the topics:** green when every answer in the section was right, otherwise red.
- **The list of every question comes last,** with a checkbox above it, "Only show the ones I got wrong". It is only shown after an exam, because Practice Mode has shown each answer already.
- **Render the whole list at once.** In headless Chrome, the results of 300 questions were on screen after 0.14 s, or 1 s on a CPU six times slower. With 600 questions it took 0.25 s and 1.7 s. Nothing smarter is needed.
- **Don't reuse `QuestionCard`.** It belongs to another slice and is about answering. The list repeats about 20 lines of its markup and shares its CSS classes.

## Steps
1. In `review_results/logic.ts`, add `scoreBySection(answered): SectionScore[]`, a `Score` with the section's `name`, in the order of `EXAM_SECTIONS` (5D). Leave out sections without questions.
2. In `ResultsSummary.tsx`, add the prop `exam: boolean`. In an exam, the heading "Score per Section" and its table come between the overall score and "Score per Topic". Name the table with `aria-labelledby`, so that tests and screen readers can find it.
3. Create `QuestionList.tsx` in the same slice, with the prop `answered`:
   - the heading "Every Question" and the checkbox
   - for each question, "Question 3: Incorrect" as an `<h3>`, the prompt, and all choices in the order they were shown, marked "Correct answer" and "Your answer" as on the question card (`choice`, `choice-chosen`, `choice-correct` and `choice-marks`)
   - with the checkbox ticked, the questions keep their numbers
4. In `routes.tsx`, show `<QuestionList>` below `<ResultsSummary>` when `quiz.mode` is `"exam"`. They stay two components, because the history (5G) shows the list for both modes.
5. Style it in `global.css`. Give the list of choices a class of its own. A rule like `.question-review ul` would also hit the lists inside prompts. The cursor of `.choice` is for clicking, so reset it here.
6. Tests: the section scores (order, a missing section, the percentage rounded down), the marks of a right, a wrong and a half-right multiple select answer, the checkbox, and no sections or list after a practice quiz.
7. In plan/spec/scope.md, move the passing score from "Open questions" to "Not planned for now".

## Out of scope
- The same list right after a practice quiz. The history will have it (5G).
- A passing score. The owner decided against one.
- Flags in the list (5H), and practicing the misses (5I)

## Done when
- `make check` and `make e2e` pass.
- In a browser, an exam with the placeholder bank where only "Select all the even numbers." and "The sun is cold." are wrong shows Build 3 of 3 (100%), Test 1 of 2 (50%), Deploy 2 of 3 (66%) and Monitor 2 of 2 (100%). The list has 10 questions, and 2 with the checkbox ticked.
- The question about Sam's picnic has a list in its prompt, which still looks like a list.
- At 320 px wide nothing scrolls sideways, except long code inside its own box.
- The owner has looked at it, on a wide window and a narrow one. Stop the servers you started.

## Completion notes
_Not started._
