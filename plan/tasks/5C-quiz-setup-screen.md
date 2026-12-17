# 5C: Quiz setup screen

**Needs:** 5A, 5B
**Implements:** plan/spec/quiz-modes.md (Practice Mode: filter by topic, order and length), plan/spec/observability.md (quiz settings)
**Who:** agent; the owner looks at the result

## Goal
The start page lets the visitor choose which topics to practice, in which order and how many questions, and shows how many questions that gives. It replaces the placeholder home page. The choice between Exam Mode and Practice Mode joins it in 5D, because every push deploys and Exam Mode doesn't exist yet.

## Read first
- Completion notes of 5A and 5B. This file was written before those tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/features/home/`, `frontend/src/features/take_quiz/`, `frontend/src/app/`, `frontend/src/app/global.css`

## The screen
From top to bottom, after the site's name and the link to an unfinished quiz (5A):

| Part | Control |
|---|---|
| Order | two radio buttons: "Shuffled" and "By topic, in course order" |
| "How many questions at most?" | a number field, at least 1, with the placeholder "All" |
| Topics | a tree of checkboxes with the number of questions behind each name, under "Leave them all empty to practice every topic." |
| The last row | the number of questions, e.g. "12 questions", and "Start quiz" |

Tried in headless Chrome with 10 and with 300 questions, at 320, 375 and 1000 px:
- **The last row sticks to the bottom of the window,** because the real outline makes the topic list several screens long on a phone. That is also why the topics come last.
- **Keep the row's text short.** "Your quiz will have 12 questions." took two lines on a phone, and the taller row then covered the checkbox that had the focus.
- **The browser stops unusable numbers,** such as 0 or 2.5, through `min={1}`. No code is needed for it.

## Steps
1. Create `src/features/configure_quiz/ConfigureQuizPage.tsx`. Take over the loading, error and empty states from `HomePage.tsx`, then delete `features/home/`. Its props are `onStart(request)` and `continueQuiz`, where a `QuizRequest` is `{ bank, settings, questions }`.
   - The form keeps one object: `useState(DEFAULT_SETTINGS)`.
   - The number of questions is in a `<p role="status">`, so screen readers announce changes.
   - On submit, call `onStart` with the questions from `practiceQuestions(bank, settings)`.
2. Create `TopicPicker.tsx` in the same slice: nested `<ul>` lists of `<label>`s with a checkbox, drawn from `topicTree`, `tickOf` and `toggleTopic`. HTML has no attribute for "half ticked", so set it on the element: `ref={(box) => { if (box) box.indeterminate = tick === "some"; }}`.
3. In `take_quiz/logic.ts`:
   - `startQuiz(id, request)` takes a `QuizRequest` and no longer shuffles. Remove `shuffle` and `Random`. All the randomness is in `configure_quiz` now.
   - Add `settings` to `Quiz`, and raise `QUIZ_FORMAT`.
   - Declare `QuizRequest` here too. Slices don't import each other, and TypeScript checks in the host that the two fit.
   - In `quizAttributes`: `quiz.order` comes from the settings. `quiz.topics` is "all", or the chosen paths, e.g. "Course A → Module 1; Course B". `quiz.max_questions` is the number, and is left out when there is no limit, because a column in Honeycomb holds one type.
4. Rename `src/app/HomeRoute.tsx` to `SetupRoute.tsx` and use `ConfigureQuizPage`.
5. Open every page at its top. Otherwise "Back to the start" at the end of the results opens this long page halfway down. In `App.tsx`:
   ```tsx
   const router = createBrowserRouter([{ element: <Pages />, children: routes }]);

   function Pages() {
     const { key } = useLocation();
     const type = useNavigationType();
     useLayoutEffect(() => {
       if (type !== "POP") window.scrollTo(0, 0); // "POP" is the Back button, which keeps its place.
     }, [key, type]);
     return <Outlet />;
   }
   ```
   React Router's own `<ScrollRestoration />` was tried too. With it, the Back button lost its place.
6. Style it in `global.css`. The last row is `position: sticky; bottom: 0` with a white background. Give the inputs `scroll-margin: 8rem 0 6rem`, so that neither the banner nor the row covers the one that has the focus.
7. Tests: the defaults ask every question, a chosen topic changes the number and half-ticks its parent, and the settings and questions reach `onStart`. Update the tests of `take_quiz`, which still shuffle. In `e2e/quiz.spec.ts`, "10 questions ready" becomes the status "10 questions".
8. Add `app.quiz.topics` and `app.quiz.max_questions` to the table in plan/spec/observability.md.

## Out of scope
- Choosing the mode (5D), tags (5K), flagged and missed questions (5I)
- Remembering the last choices for the next visit
- The final visual design (an open question in plan/spec/scope.md)

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank: "Topic One" gives 2 questions and half-ticks "Module 1" and "Placeholder Course A". Adding "Subtopic Beta" gives 4. With "By topic" and at most 3, the quiz has 3 questions, grouped by topic.
- With Tab and Shift+Tab, at 320 × 568 and 375 × 667 px, the control that has the focus is never under the banner or the last row, and nothing scrolls sideways.
- "Back to the start" from the results opens this page at its top.
- The owner has looked at it, on a wide window and a narrow one. Stop the servers you started.

## Completion notes
_Not started._
