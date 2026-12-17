# 5A: Continue a quiz after a refresh

**Needs:** 3C, 3G, 3H
**Implements:** plan/spec/quiz-modes.md ("Both modes": a quiz survives a refresh or a closed tab), plan/spec/bank-loading.md (a quiz keeps the bank version it started with), plan/spec/observability.md (when `quiz.start` is recorded)
**Who:** agent; the owner tries it

## Goal
A page refresh or a closed tab no longer loses a quiz. The start page offers to continue it at the same question, with the same questions and the same order of choices, even if a newer bank has arrived since. Exam Mode (5D) runs to hundreds of questions, so this comes before it.

## Read first
- Completion notes of 3C, 3E, 3F, 3G, 3H and 3J
- `frontend/src/features/take_quiz/`, `frontend/src/features/home/`, `frontend/src/app/routes.tsx`
- `frontend/src/shared/question_bank/store.ts`, `frontend/e2e/quiz.spec.ts`

## Decisions
These were tried in a scratch copy with headless Chrome before this file was written, including a deploy, a rollback and a newer bank in the middle of a quiz.
- **The whole quiz is saved after every change, with its questions.** It then never depends on the bank: a newer one can arrive, and the API can be down. A question is about 1 KB. Saving a quiz of 300 questions blocks the page for less than 1 ms, or 3 ms on a CPU six times slower.
- **While the page is open, the copy in memory counts.** It is in TanStack Query's cache, and each change is written to IndexedDB in the background. So a quiz also works where IndexedDB is blocked.
- **"Start quiz" creates the quiz, saves it and opens `/quiz`,** which only shows the saved quiz. Today, opening `/quiz` starts a new quiz, so a refresh would throw the old one away.
- **A finished quiz stays saved until the next one starts,** so a refresh keeps the results.
- **Starting a quiz replaces the saved one.** If that one is unfinished and has answers, the browser asks first (`window.confirm`).
- **A saved quiz in another format is ignored.** Later tasks in this phase add fields to `Quiz`, and each of them raises `QUIZ_FORMAT`. Losing an unfinished quiz that way is fine while the site has hardly any visitors.
- **The browser's database only ever gains stores,** so older code can use a newer database as it is. That happens after a rollback (4D), and in a tab that was open during a deploy. Otherwise the older code couldn't open the database at all.

## Steps
1. Create `src/shared/database.ts`, the only place that opens the database. Move the opening out of `question_bank/store.ts`, which then calls `withDatabase(action)`. That opens the database, runs the action and closes it again in a `finally`.
   ```ts
   const NAME = "langchain-quiz";
   const VERSION = 2;

   function upgrade(db: IDBPDatabase<QuizDatabase>, oldVersion: number) {
     // To add a store: raise VERSION and add a line here. Never change or remove a store, because
     // older code may still use it (see `open`).
     if (oldVersion < 1) db.createObjectStore("bank");
     if (oldVersion < 2) db.createObjectStore("quizzes");
   }

   /** The database can be newer than this code: after a rollback, or in a tab from before a deploy. */
   async function open(): Promise<IDBPDatabase<QuizDatabase>> {
     try {
       return await openDB<QuizDatabase>(NAME, VERSION, { upgrade });
     } catch (error) {
       if (error instanceof DOMException && error.name === "VersionError") {
         return openDB<QuizDatabase>(NAME); // As it is. It has every store this code knows.
       }
       throw error;
     }
   }
   ```
   In `QuizDatabase`, every value is `unknown`, because other code may have written it. The module that reads a store checks what it gets.
2. `src/features/take_quiz/store.ts`: `QUIZ_FORMAT = 1`, `readQuiz()` and `writeQuiz(quiz)`. They keep `{ format, quiz }` under the key `"practice"`. Reading gives `null` for another format or any error, and writing ignores errors.
3. `src/features/take_quiz/useSavedQuiz.ts` returns `{ quiz, save }`. `quiz` is `undefined` while it's being read and `null` if there is none. `save(quiz)` calls `setQueryData`, then `void writeQuiz(quiz)`. The query:
   ```ts
   queryFn: async () => {
     const stored = await readQuiz();
     // A quiz may have been started in the meantime.
     return client.getQueryData<Quiz>(queryKey) ?? stored;
   },
   networkMode: "always", // Or it would wait while the browser is offline.
   staleTime: Infinity,
   gcTime: Infinity,
   ```
4. `src/features/take_quiz/useStartQuiz.ts` returns a function that takes the bank. It makes the quiz with `startQuiz(crypto.randomUUID(), bank)`, saves it, records `quiz.start` and goes to `/quiz`. If that would replace an unfinished quiz with answers, it asks first: "You have an unfinished quiz (question 4 of 10). Start a new one and lose those answers?" Move `quizAttributes` into `logic.ts`, because the page needs it too.
5. `src/features/take_quiz/ContinueQuiz.tsx`: "You have an unfinished quiz." and the link "Continue at question 4 of 10" to `/quiz`. It shows nothing when there is no quiz or it's finished.
6. `TakeQuizPage.tsx` no longer uses the bank. It shows "Loading your quiz…" while the quiz is read, `<Navigate to="/" replace />` if there is none, the results if it's finished, and the question otherwise. In `QuestionCard.tsx`, tick the boxes of an answered question from `answer`, with `(answer ?? selected).includes(choice.id)`. Otherwise they are empty after a refresh. Remove the effect and the `useRef` guard that recorded `quiz.start`.
7. `HomePage.tsx` gets two props, `onStart(bank)` and `continueQuiz: ReactNode`, and "Start quiz" becomes a button (`primary-button`). A new `src/app/HomeRoute.tsx` joins it to `take_quiz`. It needs its own file, because ESLint wants components apart from the exported `routes`.
8. Tests. Give each test an empty database with `import "fake-indexeddb/auto"` and `vi.stubGlobal("indexedDB", new IDBFactory())`. Rendering again with a new `QueryClient` acts as a refresh. jsdom has no `confirm`, so stub it.
   - the database: a version 1 database keeps its bank after the upgrade, and one of version 99 still works
   - starting: the quiz is saved, `quiz.start` is recorded once in `StrictMode`, and "Cancel" keeps the old quiz
   - a quiz that is started while the saved one is still being read isn't overwritten (this fails without the `??` in step 3)
   - the page: a refresh in the middle keeps the question, the choices' order and a given answer with its ticked boxes, a refresh after the end shows the results again, and no saved quiz leads to `/`
9. `e2e/quiz.spec.ts`: "Start quiz" is a button now. Add a test that reloads at question 3 and finds the same prompt and the same order of choices.
10. In plan/spec/observability.md, `quiz.start` is recorded when "Start quiz" is clicked. In plan/CONVENTIONS.md, add `database.ts` to the frontend's `shared/`, with the rule that the database only ever gains stores.

## Out of scope
- One saved quiz for each mode (5D)
- Saving finished quizzes as history (5F), and flags (5H)
- Two tabs with the same quiz: the last answer wins

## Done when
- `make check` and `make e2e` pass.
- In a browser, with the placeholder bank and both dev servers in the background (use browser tools if you have them): answer 3 questions, stop the API, reload, and go on at question 4 with the same choices in the same order. The results survive a reload too.
- The owner has tried it: refresh in the middle, close the tab and continue from the start page, then start a new quiz and see the browser ask first. Their browser still has the database from before this task, so in the Network tab the first `GET /api/question-bank` should answer `304`: the upgrade kept the bank. Stop the servers you started.

## Completion notes
_Not started._
