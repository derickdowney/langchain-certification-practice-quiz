# 3C: Keep the question bank in the browser

**Needs:** 1G, 3A
**Implements:** plan/spec/bank-loading.md
**Who:** agent; the owner looks at the result if you have no browser tools

## Goal
The browser downloads the question bank once and keeps it in IndexedDB. On later visits the app starts from that copy right away, and checks in the background whether there is a newer one. Every screen gets the bank from one hook, `useQuestionBank()`, and never waits for the server if it has a copy.

## Read first
- Completion notes of 1G and 3A
- plan/tasks/3A-serve-question-bank.md, "The response": the JSON this task stores
- `frontend/src/shared/api.ts` and its test, `frontend/src/features/home/`, `frontend/src/app/App.tsx`

## How it works
- **Format:** `BANK_FORMAT = 1` is the only format this code can read. It matches `BANK_FORMAT` in `backend/features/get_question_bank/handler.py`, and the two always change together. A stored copy with another format counts as no copy, and no `ETag` is sent for it. Otherwise the server could answer `304` for a copy that the code can't read.
- **The check** sends the stored copy's `ETag` in `If-None-Match`. When code sets that header itself, `fetch` returns the `304` instead of hiding it behind the browser's own cache. Store the `ETag` exactly as it arrived, because a proxy may have added `W/` to it.
- **When something fails:**
  - The check fails, but there is a copy: the app carries on with the copy and shows no error.
  - The download fails, and there is no copy: the screen says so and offers "Try again".
  - IndexedDB is blocked or fails: the app works from the download alone.

## Steps
1. `npm install idb` and `npm install -D fake-indexeddb` (jsdom has no IndexedDB).
2. In `src/shared/api.ts`, add `apiGetIfChanged<T>(path, etag: string | null): Promise<{ data: T; etag: string | null } | null>`. It sends `If-None-Match` only when there is an `etag`, returns `null` on a `304`, and throws `ApiError` on any other answer that isn't 2xx. `apiGet` can't do this, because `response.ok` is false for a `304`.
3. Create `src/shared/question_bank/bank.ts` with `BANK_FORMAT` and the types `QuestionBank`, `BankQuestion`, `BankChoice`, `QuestionType` and `ExamSection`. Keep the JSON's own names, such as `revision_id`, so nothing has to be converted.
4. Create `src/shared/question_bank/store.ts`:
   - The database is `langchain-quiz`, version 1, with one object store, `bank`. It holds one entry under the key `current`: `{ bank, etag }`.
   - `readStoredBank(): Promise<StoredBank | null>` gives `null` when there is no copy, when its format isn't `BANK_FORMAT`, or on any error.
   - `saveBank(stored: StoredBank): Promise<void>` ignores errors. The next visit just downloads the bank again.
   - Open the database for each call, and close it afterwards. An open connection in one tab would block another tab from upgrading the database when a later task adds a store (5A, 5F).
   - Don't name a callback `use`: ESLint takes it for React's `use` hook.
5. Create `src/shared/question_bank/useQuestionBank.ts`. It returns `{ status: "loading" }`, `{ status: "error", retry }` or `{ status: "ready", bank }`, from two TanStack queries:
   - `["question-bank", "stored"]` reads the stored copy, with `networkMode: "always"`. By default, TanStack Query pauses every query while the browser is offline, even one that only reads IndexedDB.
   - `["question-bank", "latest"]` starts once the first has finished (`enabled: stored.isSuccess`). It calls `apiGetIfChanged("/question-bank", ...)`. On `null` it returns the stored bank. On a new bank it checks the format (a different one is an error), saves it and returns it.
   - Both have `staleTime: Infinity` and `gcTime: Infinity`, so there is one check per page load, however many screens use the hook.
   - The bank is `latest.data ?? stored.data?.bank`. If there is one, the status is `ready`, whatever happened to the check. `error` is only for a failed check with no copy.

   Two queries are simpler than one that returns the copy and then replaces its own data, because the two results can't overwrite each other.
6. `HomePage.tsx` shows the bank instead of the API's health: "Loading the questions…", "10 questions ready", or "The questions couldn't be loaded." with a "Try again" button. The download then starts on the first page, before anyone starts a quiz. Update its test. `GET /api/health` stays, but no page calls it any more.
7. Write the tests:
   - `api.test.ts`: the header is sent with an `etag` and left out without one; a `304` gives `null`; a `503` throws an `ApiError`.
   - `useQuestionBank.test.tsx`:
     - a first visit downloads the bank and stores it with its `ETag`
     - with a copy, the copy is ready while the check is still waiting, and then the new bank replaces it and is stored
     - a `304` keeps the copy
     - a copy in another format is ignored, and no `If-None-Match` is sent
     - a failed check keeps the copy
     - with no copy, a failure gives `error`, and `retry` recovers
     - with `indexedDB.open` throwing an error, the bank still loads

   Import `fake-indexeddb/auto`, and also give each test an empty database with `vi.stubGlobal("indexedDB", new IDBFactory())` (from `fake-indexeddb`). The `auto` import is needed because `idb` also uses the other IndexedDB globals, such as `IDBDatabase`. Without it every read and write fails, and `store.ts` hides the error, so the copy just seems to be missing. Create the `QueryClient` with `retry: false`, as `HomePage.test.tsx` does.
8. In plan/CONVENTIONS.md, name `shared/question_bank/` in the frontend layout, and say that screens get the bank only through `useQuestionBank()`.

## Out of scope
- Keeping the bank version of a quiz in progress after a refresh (5A). While the page stays open, 3E takes care of it.
- Storing attempts or flags (5F, 5H)
- Custom telemetry (3G). The request is already traced, and the backend adds `app.bank.version` (3A).

## Done when
- `make check` passes.
- In a browser, with the placeholder bank imported and both dev servers running in the background (use browser tools if you have them, otherwise ask the owner to look):
  - the first visit to http://localhost:5173 shows "10 questions ready", and IndexedDB has the database `langchain-quiz` with the bank in it
  - after a reload, `GET /api/question-bank` answers `304`
  - with the backend stopped, a reload still shows "10 questions ready"
  - with the backend stopped and the site's data cleared, the page says the questions couldn't be loaded. That takes about 7 seconds, because of TanStack Query's retries. Once the backend is running again, "Try again" works
- The servers you started are stopped.

## Completion notes
- `src/shared/question_bank/` has `bank.ts`, `store.ts` and `useQuestionBank.ts`, with the names from the steps. The hook's result type is exported as `QuestionBankState`.
- Versions: idb 8.0.4, fake-indexeddb 6.2.9.
- When a newer bank arrives, `bank` changes on any screen that is open. 3E must keep the bank its quiz started with.
- A component test that doesn't import `fake-indexeddb/auto` has no IndexedDB, so the hook just downloads the bank. Stubbing `fetch` is then enough, as in `HomePage.test.tsx`.
- `apiGet` now has no callers outside its tests. It stays for phase 6.
- Checked in headless Chrome: 200 on the first visit, 304 after a reload, "10 questions ready" with the backend stopped, the error after about 7 seconds with no copy, and then "Try again" worked. With the backend stopped, Vite's proxy answers 502.
