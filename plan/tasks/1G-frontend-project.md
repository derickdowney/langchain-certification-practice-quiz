# 1G: Frontend project

**Needs:** 1D
**Implements:** plan/spec/architecture.md
**Who:** agent

## Goal
Create the React + TypeScript app with the tooling and folder layout that every later frontend task uses. Also show that it can reach the API through the Vite dev proxy. When this task is done, `make check` covers the frontend too.

## Read first
- Completion notes of 1D
- plan/CONVENTIONS.md: "Frontend" and "Commands"

## Steps
1. From the repo root, run `npm create vite@latest frontend -- --template react-ts`. Your shell can't answer prompts, so if the command asks anything (such as whether to install and start now), rerun it with the flags that skip those questions (see `npm create vite@latest -- --help`). Add `frontend/.nvmrc` containing `26`, and `"engines": { "node": ">=26" }` in `package.json`. Delete the template's demo content: the counter, the logos, `App.css` and the files in `assets/`.
2. Add packages:
   - runtime: `react-router` (the current major version; since v7 everything is imported from `"react-router"`, not `react-router-dom`) and `@tanstack/react-query`
   - dev: `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `prettier` and `eslint-config-prettier`
3. Set up `src/`:
   - Keep `src/main.tsx` as the entry point. It renders `<App />` from `src/app/App.tsx`.
   - `src/app/App.tsx` sets up `QueryClientProvider` and `RouterProvider`.
   - `src/app/routes.tsx` lists routes, one line per feature page.
   - `src/app/global.css` holds minimal plain CSS: a readable font, a centered column and nothing more. The visual design is still an open question (plan/spec/scope.md).
   - Create empty `src/features/` and `src/shared/` folders.
4. Add the `@/` alias for `src/` in `vite.config.ts` and in `tsconfig.app.json` (`paths`).
5. In `vite.config.ts`:
   - add a dev server proxy sending `/api` to `http://localhost:8000`
   - add Vitest settings: `environment: "jsdom"` and `setupFiles: "src/test-setup.ts"`, which imports `@testing-library/jest-dom/vitest`
6. Set up the `package.json` scripts: `dev`, `build` (`tsc -b && vite build`), `typecheck` (`tsc -b`), `lint` (`eslint .`), `test` (`vitest run`), `format` (`prettier --write .`) and `format:check` (`prettier --check .`). Add `eslint-config-prettier` to the ESLint flat config, and add a `.prettierignore` for `dist/`.
7. Create `src/shared/api.ts` with `apiGet<T>(path: string): Promise<T>`. It fetches `/api${path}`, parses the JSON and, on a non-2xx response, throws an `ApiError` that carries the status. Test it with a stubbed `fetch` (`vi.stubGlobal`).
8. Add a placeholder home page in `src/features/home/HomePage.tsx`. It shows the heading "LangChain Certification Quiz" and a status line from `GET /api/health`, fetched with `useQuery`: "API: checking…", "API: ok" or "API: unreachable" (any error counts as unreachable). Register it at `/`. Test it in `HomePage.test.tsx` for the ok and error cases. In tests, create the `QueryClient` with `retry: false`: TanStack Query retries a failed query 3 times by default, so the error case would otherwise wait several seconds and time out. Task 5C replaces this page, which is why its folder breaks the `verb_noun` naming rule.
9. Makefile:
   - `dev-frontend`: `cd frontend && npm run dev`
   - `check-frontend`: in `frontend/`, run `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test` and `npm run build`
   - make `check` run both `check-backend` and `check-frontend`

## Out of scope
- Browser tracing (1H)
- Markdown display (3D)
- The IndexedDB cache (3C)
- Visual design

## Done when
- `make check` passes for both the backend and the frontend.
- With `make dev-backend` and `make dev-frontend` running, http://localhost:5173 shows "API: ok". With the backend stopped, it shows "API: unreachable". Stop the servers you started.
- None of the template's demo files are left.

## Completion notes
_Not started._
