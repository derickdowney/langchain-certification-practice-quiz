# 3J: Submit an answer in one click

**Needs:** 3E
**Implements:** plan/spec/quiz-modes.md (Practice Mode: answering)
**Who:** agent; the owner looks at the result

## Goal
The owner asked for fewer clicks. In single choice and true/false questions, picking a choice submits it right away. Multiple select keeps a button, because it can need several choices, and the button says "Submit" instead of "Check answer".

## Read first
- Completion notes of 3D and 3E
- `frontend/src/features/take_quiz/QuestionCard.tsx` and `TakeQuizPage.test.tsx`
- `frontend/src/app/global.css`, from "One question of a quiz" to the end
- plan/tasks/3G-quiz-telemetry.md and plan/tasks/3H-end-to-end-test.md, which step 5 changes

## How answering works

| | Single choice and true/false | Multiple select |
|---|---|---|
| Each choice is | a button, without a radio circle | a checkbox, as now |
| What submits | a click on a choice, or Enter or Space while it has the focus | the "Submit" button, which is disabled until something is ticked |
| Up and Down keys | move the focus between the choices, and never submit | the same |
| After the answer | nothing changes from 3E: the marks, "Correct" or "Incorrect", then "Next question" or "See results" | the same |

## Decisions
These were tried out in Chrome before this file was written. The buttons were also tried in Firefox and in WebKit, which is Safari's engine.
- **Buttons, not radio buttons that submit when selected.** The arrow keys select a radio button as they move. The first press would submit the second choice, so a keyboard user could never reach the third.
- **Markdown inside a `<button>` is fine here.** The HTML standard doesn't allow block elements such as `<p>` in one, but React and all three browsers accept them. Long code in a choice still scrolls sideways, and neither scrolling nor swiping submits.
- **The button at the bottom always takes up its space,** and is invisible until it is needed. If it were added after the answer, the page would jump by up to 98 px on a phone, instead of 34 px.
- **"Next question" stays.** Visitors need time to see whether they were right.
- **Accepted:** holding Enter down can also press "Next question", which skips that question's feedback. So can double-tapping a choice at the very bottom of a phone's screen. Both are rare.
- **Practice Mode only.** Exam Mode shows no feedback until the end, so nobody would notice a slip there. 5D decides.

## Steps
1. In `QuestionCard.tsx`:
   - For `multiple_select`, keep the `<label>` with its checkbox. For the other types, each choice is a `<button type="button">` that calls `onAnswer([choice.id])`. Both have the class `choice` and the same content: the `MarkdownText` and the marks. The `selected` state is now only for multiple select.
   - Change "Check answer" to "Submit". Always render that button, with `style={{ visibility: multiple || answered ? "visible" : "hidden" }}`, which also hides it from the keyboard and from screen readers. Use an inline style, because the tests don't load `global.css`.
   - Move the focus to that button in an effect that runs when `answered` becomes true. Remove the `focus()` call in `submit`: an invisible button can't take the focus, so it has to wait for the render.
   - After the answer, give each selected choice the class `choice-chosen`. The present style, `.choice:has(:checked)`, only finds checkboxes.
   - Add an `onKeyDown` to the `<fieldset>`, for every question type. Up and Down move the focus to the previous or next choice, and wrap around. `event.currentTarget.elements` lists the choices. Call `preventDefault()`, or the page scrolls as well. Ignore events whose target isn't in that list: Chrome lets the focus into a code block that scrolls, and the arrow keys should scroll there.
2. In `global.css`:
   - On `.choice`, undo the browser's own button style: `font: inherit`, `color: inherit`, `text-align: left` and `background: none`.
   - Add `.choice:focus-visible` to the rule for `.choice:has(:focus-visible)`, and `.choice.choice-chosen` to the one for `.choice:has(:checked)`. Keep `.choice.choice-correct` after them, so that a right answer stays green.
   - Indent the marks only next to a checkbox: `.choice input ~ .choice-marks`.
   - Give `.primary-button` a `scroll-margin-bottom` of 1rem. Otherwise it can end up right at the edge of the screen when the focus scrolls to it.
3. In `TakeQuizPage.test.tsx`, update the tests that click "Check answer", and cover:
   - a single choice question has no "Submit" button; one click on a choice answers it, and the focus moves to "Next question"
   - Up and Down move the focus, wrap around and leave the status empty; Enter then submits the choice that has the focus
   - ticking a box in a multiple select question doesn't submit it
4. Record the new behavior in the spec:
   - plan/spec/quiz-modes.md, under "Practice Mode", before the line about seeing whether the answer was right: "**Answering:** in single choice and true/false questions, picking a choice submits it right away. Multiple select has a "Submit" button. An answer can't be changed. On the keyboard, the arrow keys only move between the choices, and Enter or Space picks one."
   - plan/spec/scope.md, under "Open questions": "Whether picking a choice in Exam Mode submits it right away, as in Practice Mode. There is no feedback there, so nobody would notice a slip (task 5D; see [quiz-modes.md](quiz-modes.md))."
5. Update the task files that rely on the old button:
   - **3F, 3G and 3H:** add 3J to the completion notes under *Read first*.
   - **3G and 3H:** add 3J to *Needs*, and to their lines in the index in plan/README.md.
   - **3G:** in the table of spans, `quiz.answer` happens when an answer is submitted, not on "Check answer". Replace the bullet about `app.quiz.id` with: "`app.quiz.id` is a random ID made for each quiz. **Only this ID ties a quiz's spans together,** so never rely on a span's parent. An answer given in one click is in the trace of the browser's `click` span, because it's recorded while that click is handled. A multiple select answer and `quiz.finish` come from the form's `submit` event, after the `click` span has ended, so each is a trace of its own. This was checked in a real browser, so don't try to fix it."
   - **3H:** in step 8, "The whole quiz", add how to answer: click the choice, which is a button, or for multiple select tick the boxes and click "Submit".

## Out of scope
- How answers are submitted in Exam Mode (5D)
- Changing an answer: the right one is already on screen
- Moving to the next question automatically
- The results (3F), telemetry (3G) and the end-to-end test (3H), apart from their task files

## Done when
- `make check` passes, and `grep -rn "Check answer" frontend/src` finds nothing.
- The arrow-key test really checks something: make the key handler also click the choice it moves to, and the test fails. Change it back.
- In a browser, with the placeholder bank imported and both dev servers running in the background (use browser tools if you have them):
  - a whole quiz works with the mouse alone: one click answers every question that isn't multiple select
  - a whole quiz works with the keyboard alone, and the arrow keys never submit
  - at 375 × 667 px, "Correct" or "Incorrect" and "Next question" are in view after each answer
- The owner has looked at one question of each type, on a wide window and a narrow one. On the narrow one, include `placeholder-apples-left` (a long prompt), where the page may move to show the result. Stop the servers you started.

## Completion notes
- The key handler is `moveWithArrowKeys`, at the end of `QuestionCard.tsx`.
- Different from step 1: the effect calls `focus({ preventScroll: true })` and then `scrollIntoView({ block: "nearest" })`. `focus()` alone doesn't scroll when "Submit" was clicked and has the focus already, which left the result of a multiple select question below the screen on a phone.
- `src/test-setup.ts` defines an empty `scrollIntoView`, because jsdom has none.
- In tests, find a choice by its role: `button` in single choice and true/false questions, `checkbox` in multiple select. After the answer, its name includes the marks, e.g. "Blue Correct answer Your answer".
- Checked in headless Chrome with whole quizzes, by mouse and by keyboard, at 375 × 667, 320 × 568, 1000 × 500 and 1000 × 800 px. The result was in view after every answer.
- The owner tried it and approved it.
