# 3B: Grading rule, tested against one set of cases

**Needs:** 1G, 2A
**Implements:** plan/spec/history.md (grading on the server), plan/spec/architecture.md ("Grading rules are a core domain rule"), plan/spec/question-bank.md (no partial credit)
**Who:** agent

## Goal
One rule decides whether an answer is right. The browser needs it for instant feedback (3E), and the server needs it to grade saved attempts itself (6E). The rule is therefore written twice, once in each language, and both copies are tested against the same file of cases, so they can't drift apart.

## Read first
- Completion notes of 1G and 2A
- `backend/shared/models.py`: `QuestionRevision.choices`, a JSONB list of `{id, text, correct}`
- `backend/shared/result.py`, for the style of a small module in `shared/`

## The rule
An answer is the list of the ids of the choices the user selected. It is right only if it holds **exactly** the ids of the correct choices. This one rule covers all three question types, because `true_false` questions are stored as two choices, `True` (id 0) and `False` (id 1).
- There is no partial credit.
- The order of the ids doesn't matter, and an id listed twice counts once.
- Selecting nothing is wrong. Every question has at least one correct choice.
- An id that the question doesn't have makes the answer wrong. The server can't trust what a browser sends.

## Steps
1. Create the cases in `frontend/src/shared/grading-cases.json`, as a list of objects like this one:
   ```json
   {
     "name": "all the correct choices, in another order",
     "choices": [
       { "id": 0, "correct": true },
       { "id": 1, "correct": false },
       { "id": 2, "correct": true }
     ],
     "selected": [2, 0],
     "right": true
   }
   ```
   Cover at least these:

   | Case | Correct ids | Selected | Right |
   |---|---|---|---|
   | one correct choice, selected | 1 | 1 | yes |
   | one correct choice, another selected | 1 | 0 | no |
   | true/false, right | 0 | 0 | yes |
   | true/false, wrong | 0 | 1 | no |
   | all the correct choices, in another order | 0, 2 | 2, 0 | yes |
   | a correct choice missing | 0, 2 | 0 | no |
   | a wrong choice added | 0, 2 | 0, 1, 2 | no |
   | the right number of choices, but one is wrong | 0, 2 | 0, 1 | no |
   | nothing selected | 1 | none | no |
   | the correct choice listed twice | 1 | 1, 1 | yes |
   | one of two correct choices, listed twice | 0, 2 | 0, 0 | no |
   | an id the question doesn't have | 0 | 0, 9 | no |

   The file is in `frontend/` because `npm run build` also type-checks the frontend's tests. If it were in `backend/`, the frontend could no longer be built from its own folder, which 4B's container image may do.
2. Create `backend/shared/grading.py` with `is_correct(choices: Iterable[Mapping[str, Any]], selected: Collection[int]) -> bool`. It takes the choices as they are stored, so 6E can pass `QuestionRevision.choices` directly. The docstring states the rule, and says that `frontend/src/shared/grading.ts` repeats it.
3. Create `backend/shared/test_grading.py`. It reads the cases from `Path(__file__).resolve().parents[2] / "frontend/src/shared/grading-cases.json"` and runs one parametrized test per case, with the case's name as the test id.
4. Create `frontend/src/shared/grading.ts` with `isCorrect(choices: readonly { id: number; correct: boolean }[], selected: readonly number[]): boolean`. Its comment says that `backend/shared/grading.py` repeats the rule, and that the server's result is the one that is saved.

   TypeScript is set to ES2023 here, so newer methods such as `Set.isSubsetOf` fail the type check, although they work in the browser and in Vitest.
5. Create `frontend/src/shared/grading.test.ts`, which imports the JSON file and runs `test.each(cases)("$name", ...)`. No TypeScript setting has to change for the import.
6. In plan/CONVENTIONS.md, add `grading.ts` to the list of files in the frontend's `shared/`. Under "Tests and content", say that the grading rule exists in both languages, and that a change to it starts with `grading-cases.json`.

## Out of scope
- Adding up a score (3F in the browser, 6E on the server)
- The types of the whole question bank in the frontend (3C)
- Using the rule in a screen (3E) or in an API route (6E)

## Done when
- `make check` passes.
- `(cd backend && uv run pytest shared/test_grading.py -v)` and `(cd frontend && npx vitest run src/shared/grading.test.ts)` both run the same number of cases, at least 12.
- Changing one `"right"` value in the JSON file makes both commands fail. Change it back afterwards.

## Completion notes
- `is_correct(choices, selected)` is in `backend/shared/grading.py`, and `isCorrect(choices, selected)` in `frontend/src/shared/grading.ts`. Both run 14 cases: the 12 in the table, and two with ten choices. The rule itself has no limit on the number of choices; the content check sets that (2A).
- Both compare sets of ids. Neither has a special case for an empty answer: it is wrong because every question has at least one correct choice, which the import checks.
- Flipping one `"right"` value made one test fail in each language.
- For 3E and 6E: both functions ignore a choice's other fields, so pass the choices as they come from the bank or the database.
