# 5D: Exam Mode

**Needs:** 5C
**Implements:** plan/spec/quiz-modes.md (Exam Mode), plan/spec/scope.md (the open question about submitting in Exam Mode), plan/spec/observability.md (quiz mode)
**Who:** agent; the owner tries it

## Goal
The visitor picks a mode before starting. Exam Mode asks every question in the order of the real exam's sections: Build, Test, Deploy, Monitor. It says nothing about right or wrong until the end.

## Read first
- Completion notes of 3J, 5A, 5C and 5K (if it's done). This file was written before the phase 5 tasks were done. Where a name here differs from their notes, use theirs.
- `frontend/src/features/configure_quiz/`, `frontend/src/features/take_quiz/`, `frontend/src/app/`

## Decisions
The owner decided these:
- **Picking a choice submits it, as in Practice Mode.** In single choice and true/false questions the choice is final right away. Multiple select has its "Submit" button. This answers an open question in plan/spec/scope.md.
- **There is no way back to earlier questions.** LangChain's public exam guide doesn't say whether the real exam has one.
- **Each mode has its own unfinished quiz,** so a short practice quiz doesn't throw away an exam of hundreds of questions. The start page can then offer two quizzes to continue.

Tried in headless Chrome, by mouse and by keyboard:
- **The question card works the same in both modes.** After an answer, the choices are locked, the picked one says "Your answer", and "Next question" or "See results" appears. An exam only leaves out what is right or wrong.
- **"Next question" stays,** although there is no feedback to read. If an answer opened the next question by itself, a double-click could answer that one too, and nobody could flag a question after answering it (5H).
- **Each mode has its own address:** `/quiz` for practice and `/exam` for the exam. A refresh then knows which quiz to show.

## Steps
1. In `src/shared/quiz_settings.ts`, add `export type QuizMode = "practice" | "exam";`.
2. In `src/shared/question_bank/bank.ts`, add `EXAM_SECTIONS`: the four sections in the exam's order, each with its `id` and the `name` to show. 5E uses it too.
3. In `configure_quiz/logic.ts`, add `examQuestions(bank, random = Math.random)`: shuffle all questions, then put them section by section in the order of `EXAM_SECTIONS`, and shuffle the choices as in Practice Mode.
4. In `ConfigureQuizPage.tsx`, add the fieldset "Mode" at the top:
   - "**Practice Mode**: choose what to work on, and see after each answer whether it was right." This one is selected at first.
   - "**Exam Mode**: every question, in four sections: Build, Test, Deploy and Monitor. The answers come at the end."

   Exam Mode hides all the Practice options. `QuizRequest` gets `mode`, and its `settings` are `null` in Exam Mode.
5. In `take_quiz`:
   - `Quiz` gets `mode`, and `settings` can be `null`. Raise `QUIZ_FORMAT`.
   - `readQuiz(mode)` and `useSavedQuiz(mode)` use the mode as the key, so practice quizzes keep the key `"practice"`. The query key includes the mode.
   - Put the two addresses in one place, `QUIZ_PATHS: Record<QuizMode, string>`.
   - `useStartQuiz` saves and opens the quiz of the request's mode, and only asks about an unfinished quiz of that mode. `ContinueQuiz` gets the prop `mode`, and `SetupRoute.tsx` shows it twice: the exam first.
   - `TakeQuizPage` gets the prop `mode`. Answering and `quiz.answer` don't change.
   - `QuestionCard` gets the prop `exam`. It then shows "Section: Build" above "Question 3 of 10", and after an answer it leaves out "Correct" or "Incorrect", the mark "Correct answer" and the green color. Nothing else differs from Practice Mode.
   - In `quizAttributes`, `quiz.mode` is the mode. In an exam, `quiz.order` is `by_section`, and the topics and tags are "all".
6. In `src/app/routes.tsx`, add `/exam`.
7. Tests: the order of the sections, each question once, every question type without feedback after a right and a wrong answer, a refresh between an answer and "Next question", and one unfinished quiz for each mode. `e2e/quiz.spec.ts` needs no change, because Practice Mode is selected at first. 5J tests a whole exam.
8. In plan/spec/quiz-modes.md, move the line about answering from "Practice Mode" to "Both modes", and add that each mode keeps its own unfinished quiz. Remove the open question from plan/spec/scope.md. Update plan/spec/observability.md for the values of `app.quiz.mode` and `app.quiz.order`.

No text may suggest a connection with the real exam (plan/spec/disclaimer.md). "In the order of the real exam's sections" is fine, "the official exam" isn't.

## Out of scope
- The score per section and the list of every question (5E). Until then, an exam ends with the same results page as a practice quiz.
- A time limit (not planned), and a shorter exam of 40 questions like the real one
- Going back to earlier questions

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank: an exam has 10 questions, 3 in Build, then 2 in Test, 3 in Deploy and 2 in Monitor. Nothing says "Correct" or "Incorrect" before the results. A reload after answering question 5 shows the same answer, still locked.
- A whole exam works with only Tab, the arrow keys, Space and Enter.
- With an exam at question 7 and a practice quiz at question 1, the start page offers both.
- The owner has tried it. Stop the servers you started.

## Completion notes
_Not started._
