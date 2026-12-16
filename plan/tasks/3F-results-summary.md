# 3F: Results summary

**Needs:** 3E
**Implements:** plan/spec/quiz-modes.md (Practice Mode results: overall score and score per topic)
**Who:** agent; the owner looks at the result

## Goal
After the last question, the visitor sees their overall score and their score for each topic, so they know what to study next. Exam Mode's results (5E) and the history (5G) build on the same slice.

## Read first
- Completion notes of 3B, 3C, 3E and 3J. This file was written before those tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/features/take_quiz/`, `frontend/src/app/routes.tsx`

## Decisions
- **The results are their own slice,** `review_results`, and slices don't import each other. The host puts them together: `routes.tsx` passes `TakeQuizPage` a function that renders the results.
- **One row per topic that had a question in the quiz,** in course order. It shows the full path, e.g. `Placeholder Course A → Module 1 → Topic One`, because names such as "Module 1" appear in several courses. Parent topics get no row of their own.
- **The topics are in two sections:** "Topics with Any Incorrect Answers" in red, then "Topics with All Correct Answers" in green. One wrong answer is enough for the first. Each section is in course order, and an empty one is left out. The scores say the same in words as the colors. (Added at the owner's request.)
- **The percentage is rounded down,** so that "100%" always means every answer was right: 199 of 200 shows 99%.
- **No pass mark.** Whether to show one is an open question in plan/spec/scope.md.

## Steps
1. In `src/features/take_quiz/logic.ts`, add `answeredQuestions(quiz): { question: BankQuestion; selected: number[] }[]`, which pairs each question with its answer.
2. Give `TakeQuizPage` a prop, `renderResults: (quiz: Quiz) => ReactNode`. It shows the result of calling it in place of "Quiz finished".
3. Create `src/features/review_results/logic.ts`:
   - its own types: `AnsweredQuestion` (the same shape as in step 1), `Score` (`{ correct, total }`) and `TopicScore` (a `Score` with its `topic` path)
   - `score(answered): Score`, using `isCorrect` from `shared/grading.ts`
   - `percent(score): number`, rounded down, and 0 when the total is 0
   - `scoreByTopic(answered, topics): TopicScore[]`. `topics` is the bank's list, which is in course order. Leave out topics with no questions in the quiz. Compare whole paths, not only the last name.

   `Map.groupBy` fails the type check here, because TypeScript is set to ES2023.
4. Create `src/features/review_results/ResultsSummary.tsx`, with the props `answered` and `topics`:
   - the heading "Your results", which gets the focus when it appears, like the question headings in 3E
   - "Your score: 80%" and "Out of 10 total questions, you got 8 correct and 2 wrong."
   - the heading "Score per Topic", then a `<table>` for each section, with the section's name as its caption. Each row has the topic's path and "1 of 2". Use `<th scope="row">` for the path.
   - a link to `/`, "Back to the start". A new quiz started from there is shuffled again.
5. In `src/app/routes.tsx`, pass `renderResults={(quiz) => <ResultsSummary answered={answeredQuestions(quiz)} topics={quiz.topics} />}` to `TakeQuizPage`.
6. Style the table in `src/app/global.css`. At 320 px wide, long topic paths wrap and the scores stay visible.
7. Write the tests:
   - `logic.test.ts`: the overall score; 199 of 200 is 99%; 0 of 0 is 0%; topics in course order; a topic with no questions is left out; two topics with the same name in different courses stay apart.
   - `ResultsSummary.test.tsx`: the overall line, the rows and the focus.
   - Update `TakeQuizPage.test.tsx`: the last question calls `renderResults` with every answer.
8. In plan/CONVENTIONS.md, next to the frontend's slice rules, add that when one slice's screen must show another's, the host passes it in as a prop, as `routes.tsx` does here.

## Out of scope
- The score per exam section, and the list of every question with its correct answer (5E)
- Saving the attempt (5F). Until then, a refresh loses the results.
- A quiz of only the missed questions (5I)
- Telemetry (3G)

## Done when
- `make check` passes.
- In a browser, with the placeholder bank imported and both dev servers running in the background (use browser tools if you have them), a quiz with two answers wrong on purpose shows "Your score: 80%" and "Out of 10 total questions, you got 8 correct and 2 wrong." and five topic rows of 2 questions each: the topics with a wrong answer first, and each section in the order of `content/topics.yaml`. Topic Five has no row.
- The owner has looked at the results, on a wide window and a narrow one. Stop the servers you started.

## Completion notes
- The slice is `features/review_results/`, with the names from the steps. `ResultsSummary.tsx` also has `TopicTable`, which shows one section of topics.
- `answeredQuestions(quiz)` is in `take_quiz/logic.ts`. `routes.tsx` joins the two slices through `renderResults`.
- The owner changed the page while reviewing it: the score comes first, then "Out of 10 total questions, you got 8 correct and 2 wrong.", then the topics in two colored sections. The texts above are the final ones. 5E should follow the same style for the exam sections.
- `TakeQuizPage` no longer needs a router in its tests, because the link is now in `ResultsSummary`.
- Checked in headless Chrome, at 1000 px and 320 px wide, with two wrong answers and with none. The owner approved the page.
