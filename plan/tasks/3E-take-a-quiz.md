# 3E: Take a quiz

**Needs:** 3B, 3C, 3D
**Implements:** plan/spec/quiz-modes.md (answer feedback, shuffled choices), plan/spec/bank-loading.md (a quiz in progress keeps its version)
**Who:** agent; the owner looks at the result

## Goal
A visitor can take a quiz of every question in the bank: shuffled, one question at a time, with right or wrong shown after each answer. Everything runs in the browser, so moving to the next question is instant. This is the first version of Practice Mode, without its options. Phase 5 adds the modes, filters and saved progress to the same slice.

## Read first
- Completion notes of 3B, 3C and 3D. This file was written before those tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/shared/question_bank/`, `frontend/src/shared/grading.ts`, `frontend/src/shared/ui/MarkdownText.tsx`
- `frontend/src/app/routes.tsx`, `frontend/src/features/home/`

## Steps
1. Create `src/features/take_quiz/logic.ts`, with no React and no browser APIs:
   - `Quiz`, plain data that can be turned into JSON, because 5A saves it:
     - `bankVersion: string` and `topics: string[][]`, copied from the bank (the results in 3F need the topics in course order)
     - `questions: BankQuestion[]`, in quiz order, each with its `choices` in the order shown
     - `answers: number[][]`: `answers[i]` has the choice ids selected for `questions[i]`
     - `position: number`: the question on screen. The quiz is finished when it equals `questions.length`.
   - `shuffle(items, random)`: a Fisher–Yates shuffle that returns a new list. Don't sort by a random number, which gives some orders more often than others.
   - `startQuiz(bank, random = Math.random): Quiz` shuffles the questions, and the choices of each one except `true_false`. Choices keep their `id`, which is what grading and saved attempts use.
   - `answerQuestion(quiz, selected): Quiz` records the answer to the question on screen. If it already has one, it returns the quiz unchanged.
   - `nextQuestion(quiz): Quiz` moves on, but only once the question on screen is answered.
2. Create `src/features/take_quiz/TakeQuizPage.tsx`:
   - It calls `useQuestionBank()` and shows "Loading the questions…", the error with a "Try again" button, or "There are no questions yet." for an empty bank.
   - When the bank is ready, it renders an inner component that holds the quiz in `useState(() => startQuiz(bank))`. The quiz is then built once, so a newer bank that arrives in the background doesn't change a quiz in progress. Random calls elsewhere in a component's body would give a new order on every render, and ESLint rejects them.
   - While there is a question at `position`, it renders `<QuestionCard key={question.id} ... />`. The `key` gives each question a fresh card, with nothing selected.
   - At the end it shows the heading "Quiz finished" and a link to `/`. 3F replaces this.
3. Create `src/features/take_quiz/QuestionCard.tsx`, a `<form>` with:
   - an `<h1>`, "Question 3 of 10"
   - the prompt, in `MarkdownText`
   - "Select all that apply." for `multiple_select`
   - a `<fieldset>` labelled by the prompt with `aria-labelledby`. A `<legend>` can't hold the lists and code blocks that prompts have. Each choice is a `<label>` with a radio button, or a checkbox for `multiple_select`, and its text in `MarkdownText`.
   - an empty `<p role="status">`, which is there from the start so that screen readers announce the text that appears in it
   - one submit button. It says "Check answer", and is disabled until something is selected. After the answer it says "Next question", or "See results" on the last question. Using one button for both keeps the keyboard focus in place, and Enter works for both.
4. After "Check answer":
   - the status says "Correct" or "Incorrect", using `isCorrect` from `shared/grading.ts`
   - every correct choice is marked "Correct answer", and every selected one "Your answer". Use words as well as color.
   - the `<fieldset>` is `disabled`, so the answer can't be changed
5. When a card appears, move the focus to its `<h1>` (`tabIndex={-1}` and `focus()` in an effect). Otherwise the focus stays on the button at the bottom, and screen readers don't notice the new question. Give the heading a `scroll-margin-top` a little taller than the disclaimer banner, which sticks to the top and would cover it.
6. Register `/quiz` in `src/app/routes.tsx`. On `HomePage.tsx`, add a "Start quiz" link to `/quiz`, shown when the bank is ready. Its test then needs a `<MemoryRouter>`.
7. Style it in `src/app/global.css`. Each choice is easy to tap, and the whole row is clickable. Set `min-width: 0` on the `<fieldset>` **and** on the `.markdown` box inside a flex row. Without both, one long line of code makes the whole page scroll sideways on a phone (checked at 320 px wide).
8. Write the tests, with a small bank built in the test:
   - `logic.test.ts`: every question appears once; choices are shuffled but keep their ids; `true_false` choices keep their order; the bank itself isn't changed; answering twice keeps the first answer; `nextQuestion` does nothing before an answer; the quiz finishes after the last question. Pass in a fake `random` to get a known order.
   - `TakeQuizPage.test.tsx`, with `useQuestionBank` mocked (`vi.mock`), inside `<StrictMode>`:
     - the loading, error and empty states
     - a right and a wrong answer to a single choice question, and the marks on the choices
     - a multiple select answer with one correct choice missing is "Incorrect"
     - the button is disabled until something is selected
     - the focus moves to the next question's heading
     - a new bank version arriving halfway doesn't change the quiz
     - the last question leads to "Quiz finished"

## Out of scope
- The score and the results (3F)
- Telemetry (3G)
- The end-to-end test (3H)
- Keeping a quiz through a page refresh (5A)
- Choosing topics, tags, order and length (5B, 5C, 5K), and Exam Mode (5D)
- Flags (5H)

## Done when
- `make check` passes.
- In a browser, with the placeholder bank imported and both dev servers running in the background (use browser tools if you have them):
  - "Start quiz" leads through all 10 questions to "Quiz finished". Starting again gives another order.
  - the browser's network tab shows no request to `/api` while moving between questions
  - the whole quiz works with the keyboard alone
  - at 320 px wide nothing scrolls sideways except long code inside its own block
- The owner has looked at one question of each type, before and after answering, including `placeholder-python-print` (code) and `placeholder-apples-left` (a long prompt). Stop the servers you started.

## Completion notes
- `logic.ts` has the names from step 1, plus `isAnswered(quiz)` and `isFinished(quiz)`. The quiz itself lives in `QuizInProgress`, inside `TakeQuizPage.tsx`.
- `QuestionCard` takes `question`, `number`, `total`, `answer` (`null` until the question is answered), `onAnswer(selected)` and `onNext()`. What is selected before that is the card's own state.
- "Check answer" also moves the focus to the button. Enter submits from a choice too, and the focus would be lost when the choices are disabled.
- The heading's `scroll-margin-top` is 8rem, because the banner is 100 px tall on a phone. 3F's heading gets the focus too, so it needs the same.
- `.primary-button` in `global.css` is for the main button of any screen.
- In the tests, `Math.random` always gives 0. A shuffle then moves the first item to the end, so the order is known.
- Checked in headless Chrome, at 1000 px and 320 px wide: a whole quiz with the keyboard alone, another order each time, no calls to our API between questions, and nothing scrolls sideways. The requests to `api.honeycomb.io` are traces.
- The owner tried the quiz and approved it, then asked for answers in one click. That is task 3J, which replaces "Check answer".
