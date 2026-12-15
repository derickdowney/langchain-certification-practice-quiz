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
1. From the repo root, run `npm create vite@latest frontend -- --template react-ts --eslint --no-interactive --no-immediate`, then `(cd frontend && npm install)`. The flags matter:
   - `--eslint`: the React templates now default to Oxlint, but this project uses ESLint.
   - `--no-interactive` and `--no-immediate`: without them, the command asks questions your shell can't answer, or installs and starts a dev server that never returns.

   npm may warn that it blocked the install script of `fsevents`, an optional macOS file watcher. That's harmless: don't approve it.

   Add `frontend/.nvmrc` containing `26`, and `"engines": { "node": ">=26" }` in `package.json`. Then delete the template's demo content: `src/App.tsx`, `src/App.css`, `src/index.css` (step 3 replaces it with `src/app/global.css`), the `src/assets/` folder, everything in `public/` (and the `<link rel="icon">` in `index.html` that points there) and the template's `README.md`. Set the `<title>` in `index.html` to "LangChain Certification Quiz".
2. Add packages:
   - runtime: `react-router` (the current major version; since v7 everything is imported from `"react-router"`, not `react-router-dom`) and `@tanstack/react-query`
   - dev: `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `prettier` and `eslint-config-prettier`
3. Set up `src/`:
   - Keep `src/main.tsx` as the entry point. It imports `src/app/global.css` and renders `<App />` from `src/app/App.tsx`, in place of the template files step 1 deleted.
   - `src/app/App.tsx` sets up `QueryClientProvider` and `RouterProvider`.
   - `src/app/routes.tsx` lists routes, one line per feature page.
   - `src/app/global.css` holds minimal plain CSS: a readable font, a centered column and nothing more. The visual design is still an open question (plan/spec/scope.md).
   - Create empty `src/features/` and `src/shared/` folders.
4. Add the `@/` alias for `src/` in `vite.config.ts` and in `tsconfig.app.json`. In `tsconfig.app.json`, add only `"paths": { "@/*": ["./src/*"] }`. Don't add `baseUrl`, which many examples include: TypeScript 6 rejects it as deprecated (error TS5101), and `tsc -b` fails.
5. In `vite.config.ts`:
   - add a dev server proxy sending `/api` to `http://127.0.0.1:8000`. Use the IP address, not `localhost`: `fastapi dev` listens only on 127.0.0.1, and Node may resolve `localhost` to the IPv6 address `::1` first.
   - add Vitest settings under `test`: `environment: "jsdom"` and `setupFiles: "src/test-setup.ts"`, which imports `@testing-library/jest-dom/vitest`. Import `defineConfig` from `"vitest/config"` instead of `"vite"`, so the `test` key type-checks.
6. Set up the `package.json` scripts: `dev`, `build` (`tsc -b && vite build`), `typecheck` (`tsc -b`), `lint` (`eslint .`), `test` (`vitest run`), `format` (`prettier --write .`) and `format:check` (`prettier --check .`). Add `eslint-config-prettier` to the ESLint flat config (`eslint.config.js`). Add a `.prettierignore` listing `dist/` and `package-lock.json`: npm writes the lock file in a layout Prettier would reformat, so `format:check` would fail on it. Then run `npm run format` once: the template's files use single quotes and no semicolons, which Prettier's defaults change.
7. Create `src/shared/api.ts` with `apiGet<T>(path: string): Promise<T>`. It fetches `/api${path}`, parses the JSON and, on a non-2xx response, throws an `ApiError` that carries the status. Test it with a stubbed `fetch` (`vi.stubGlobal`).
8. Add a placeholder home page in `src/features/home/HomePage.tsx`. It shows the heading "LangChain Certification Quiz" and a status line from `GET /api/health`, fetched with `useQuery`: "API: checking…", "API: ok" or "API: unreachable" (any error counts as unreachable). Register it at `/`. Test it in `HomePage.test.tsx` for the ok and error cases. In tests, create the `QueryClient` with `retry: false`: TanStack Query retries a failed query 3 times by default, so the error case would otherwise wait several seconds and time out. Task 5C replaces this page, which is why its folder breaks the `verb_noun` naming rule.
9. Makefile:
   - `dev-frontend`: `cd frontend && npm run dev`
   - `check-frontend`: in `frontend/`, run `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test` and `npm run build`
   - make `check` run both `check-backend` and `check-frontend`
   - extend `fmt` to the frontend: in `frontend/`, run `npm run lint -- --fix` and `npm run format`

## Out of scope
- Browser tracing (1H)
- Markdown display (3D)
- The IndexedDB cache (3C)
- Visual design

## Done when
- `make check` passes for both the backend and the frontend.
- With `make dev-backend` and `make dev-frontend` running in the background, `curl -s localhost:5173/api/health` prints the backend's "ok" body, which shows the proxy works.
- In a browser, http://localhost:5173 shows "API: ok", and "API: unreachable" once the backend is stopped. Use browser tools if you have them; otherwise ask the owner to look. Stop the servers you started.
- None of the template's demo files are left.

## Completion notes
- Main versions: Vite 8.4, Vitest 5.1, React 19.3, React Router 8.5, TanStack Query 5.108, TypeScript 6.0, ESLint 10. Exact versions are in `package-lock.json`.
- `src/app/App.tsx` creates the `QueryClient` and the browser router. `src/app/routes.tsx` exports the `routes` array, one line per page.
- `src/test-setup.ts` also runs React Testing Library's `cleanup` and `vi.unstubAllGlobals()` after each test, because Vitest's globals are off. Tests import `test`, `expect` and `vi` from `"vitest"`.
- `apiGet` throws `ApiError` (with `status`) only when the API answers with a non-2xx status. If there is no answer at all, `fetch`'s own `TypeError` comes through.
- The app uses TanStack Query's default retries, so the page shows "API: checking…" for about 7 seconds before "API: unreachable".
- Kept the template's `frontend/.gitignore`, which also ignores `*.local`. `public/` is gone: create it again when there is a favicon.
- Checked in headless Chrome: "API: ok" with the API running, "API: unreachable" with it stopped.
