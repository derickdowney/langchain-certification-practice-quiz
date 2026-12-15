# 1H: Browser tracing, joined to backend traces

**Needs:** 1F, 1G
**Implements:** plan/spec/observability.md; the "follow any action from click to database" success criterion in plan/spec/README.md
**Who:** agent, with one step for the owner

## Goal
Page loads, clicks and fetch calls in the browser create traces in Honeycomb. A fetch to `/api` continues the same trace on the backend, so one trace runs from the browser to the database query.

## Read first
- Completion notes of 1F and 1G
- Completion notes of 1E, for the region the Honeycomb account is in (step 4)
- `frontend/src/main.tsx`
- `backend/shared/telemetry.py`, for the attribute naming to mirror

## Steps
1. Create `frontend/.env.example` with the variable names:
   - `VITE_HONEYCOMB_API_KEY=`
   - `VITE_APP_VERSION=dev`
   - `VITE_APP_ENV=development`

   Vite builds every `VITE_` value into the public JavaScript, which is why the key must be a write-only ingest key. Vite never reads `.env.example` itself.
2. **Owner:** copy `frontend/.env.example` to `frontend/.env.local` (git-ignored), then fill in `VITE_HONEYCOMB_API_KEY` with the `browser-dev` key from 1E. The agent asks for this and never handles the key itself.
3. Add the packages in two steps, because their versions must match:
   - `npm install @honeycombio/opentelemetry-web`
   - Then add `@opentelemetry/api` and `@opentelemetry/auto-instrumentations-web` at the versions that SDK declares, not the latest. Read them from `node_modules/@honeycombio/opentelemetry-web/package.json`: `@opentelemetry/api` under `dependencies` and `@opentelemetry/auto-instrumentations-web` under `peerDependencies`. For example, if they say `~1.9.1` and `^0.65.0`, run `npm install "@opentelemetry/api@~1.9.1" "@opentelemetry/auto-instrumentations-web@^0.65.0"`.
   - Check that npm printed no `ERESOLVE` warnings and that `npm ls @opentelemetry/api` shows one version, with every other line saying `deduped`.

   This matters because the SDK registers tracing through its own copy of `@opentelemetry/api`, and a newer copy of that package refuses to use what an older copy registered. With the latest of each package, npm installs two copies, and the app's copy silently does nothing: fetch calls get no `traceparent` header, and the custom spans of 3G are never recorded. Nothing reports an error.
4. Create `src/shared/telemetry.ts` with `startTelemetry()`:
   - Read `import.meta.env` inside the function, not when the module loads, so tests can change the values (step 7). If `VITE_APP_VERSION` or `VITE_APP_ENV` is missing, use `dev` and `development`.
   - If `VITE_HONEYCOMB_API_KEY` is empty or missing, do nothing. This covers tests, CI and machines without a key.
   - Otherwise, create `new HoneycombWebSDK({...})` and call its `start()`. Its options:
     - `apiKey`
     - `serviceName: "langchain-quiz-web"`
     - `resourceAttributes`: `service.version` from `VITE_APP_VERSION` and `deployment.environment.name` from `VITE_APP_ENV`
     - `instrumentations: [getWebAutoInstrumentations()]`
     - if 1E's completion notes say the account is in the EU region, `endpoint: "https://api.eu1.honeycomb.io/v1/traces"`. The default is the US endpoint.

     This gives page-load, fetch and user-interaction spans. The Honeycomb SDK also records Core Web Vitals.
   - Fetches to the same origin (`/api/...`) get a `traceparent` header by default. No CORS settings are needed, because the frontend and the API share one site (plan/spec/sign-in.md).
   - The SDK's `debug: true` option prints spans to the console, which helps while checking. Don't commit it switched on.
5. Call `startTelemetry()` in `src/main.tsx` before rendering.
6. The backend should need no change, because its FastAPI instrumentation already reads `traceparent`. If it doesn't, fix that in `backend/shared/telemetry.py`.
7. Add a unit test: `startTelemetry()` with no key does not throw and starts nothing (mock the SDK module). Vitest loads `frontend/.env.local` like Vite does, so on the owner's machine the key is set during tests. The test must empty it itself with `vi.stubEnv("VITE_HONEYCOMB_API_KEY", "")`, not count on it being missing. Mocking the SDK is also the only way to test this code: under Vitest, `@honeycombio/opentelemetry-web` resolves to its Node build, which does nothing, so a test never sees real spans or headers.

## Out of scope
- Custom quiz spans and attributes, and a helper for them (3G)
- Sending browser telemetry through an OpenTelemetry Collector (an open question in plan/spec/scope.md)

## Done when
- `make check` passes. Tests run without a key and send nothing.
- `(cd frontend && npm ls @opentelemetry/api)` shows a single version.
- With both dev servers running in the background, loading http://localhost:5173 in a browser creates these in Honeycomb's `development` environment:
  - a page-load trace in the `langchain-quiz-web` dataset
  - one trace that contains the browser's fetch span for `/api/health`, with the backend's `GET /api/health` span and its `SELECT` span below it. It is one trace ID across both datasets.

  `curl` can't do this check, because the page's JavaScript must run. Load the page with browser tools if you have them; otherwise ask the owner to. Check the traces with the Honeycomb MCP tools if they're connected; otherwise ask the owner to look in the Honeycomb trace view.
- The `/api/health` request carries a `traceparent` header, as seen in the browser's devtools (by you with browser tools, or by the owner).

## Completion notes
- Versions: `@honeycombio/opentelemetry-web` 1.5.1, with `@opentelemetry/api` `~1.9.1` and `@opentelemetry/auto-instrumentations-web` `^0.65.0`, as that SDK declares. `npm ls @opentelemetry/api` shows only 1.9.1.
- The owner confirmed in Honeycomb (`development`) that the checks under *Done when* work.
- The `traceparent` header on `/api/health` was checked in headless Chrome against a stand-in API that printed it. The backend needed no change.
- `src/vite-env.d.ts` declares the three `VITE_` variables as optional strings, so add new ones there.
- Tests mock both SDK modules. One covers no key (nothing starts), the other the options passed to the SDK.
- Tracing adds about 22 kB (gzipped) to the JavaScript.
