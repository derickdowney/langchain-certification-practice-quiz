# 1E: Create the Honeycomb account and environments [you]

**Needs:** 1B
**Implements:** plan/spec/observability.md
**Who:** the owner, guided by an agent

## Goal
Give the app somewhere to send traces. Honeycomb keeps data apart by **environment**, and this project uses two: `development` and `production` (plan/spec/observability.md). Create both now, but only make keys for development. Production keys come in task 4C.

## Read first
- Completion notes of 1B (it created `backend/.env` and `backend/.env.example`)

## Steps
The owner does these steps in the browser. The agent explains each one, waits for the owner and checks what it can. The owner never pastes a key into the chat.

1. Sign up at honeycomb.io. The free plan is enough until phase 7. It allows only 2 triggers and no SLOs, and task 7H decides whether to upgrade ("Honeycomb plan limits" in plan/spec/observability.md). Note whether the account is in the US or the EU region.
2. Create two environments, `development` and `production`. If sign-up created a default environment, rename it to `development` or delete it.
3. In `development`, create two **ingest keys**, one per service, so that each can be revoked on its own:
   - `backend-dev`, for the API
   - `browser-dev`, for the browser. Ingest keys can only send data, which is why one is safe to include in browser code.
   Give both permission to create datasets.
4. The owner adds the backend key to `backend/.env` by editing the file directly:
   ```
   OTEL_EXPORTER_OTLP_ENDPOINT=https://api.honeycomb.io
   OTEL_EXPORTER_OTLP_HEADERS=x-honeycomb-team=<backend-dev key>
   ```
   Accounts in Honeycomb's EU region use `https://api.eu1.honeycomb.io` instead.
5. The agent adds the same two names, with empty values, to `backend/.env.example`.
6. The owner saves the `browser-dev` key in a password manager. Task 1H puts it in `frontend/.env.local`.
7. The agent checks the backend key without printing it:
   ```bash
   (cd backend && set -a && . ./.env && set +a && \
   curl -s "${OTEL_EXPORTER_OTLP_ENDPOINT}/1/auth" -H "X-Honeycomb-Team: ${OTEL_EXPORTER_OTLP_HEADERS#x-honeycomb-team=}")
   ```
   The parentheses keep the key's variables, and the `cd`, out of your shell. Using the endpoint variable sends the check to the right region. The reply should name the `development` environment. If it returns 401 even though the key is right, the endpoint may not accept ingest keys. In that case skip this check: 1F confirms the key when the first trace arrives.
8. Optional but useful: connect Honeycomb to Claude Code with the `honeycomb:honeycomb-setup` skill. Agents can then check traces in later tasks (1F, 1H) themselves.

## Out of scope
- Production keys (4C)
- Sending traces (1F, 1H)
- Boards, SLOs and alerts (phases 4 and 7)

## Done when
- Both environments exist in Honeycomb.
- `backend/.env` has the two `OTEL_` lines, `backend/.env.example` has the names with empty values, and `git status` doesn't show `backend/.env`.
- The `browser-dev` key is saved somewhere safe.
- The key check passed, or was skipped for the reason given in step 7.
- The completion notes say which region the account is in (US or EU), because 1H needs it.

## Completion notes
- The account is in the **US** region, so the endpoint is `https://api.honeycomb.io`.
- Environments: `development` and `production`. `production` has no keys yet (4C).
- The owner created the ingest keys `backend-dev` (in `backend/.env`) and `browser-dev` (in the owner's password manager, for 1H).
- A full ingest key is the Key ID followed directly by the Key Secret, 64 characters in all. The Honeycomb page shows them separately. 1H and 4C need this too.
- The step 7 check passed: `/1/auth` accepts ingest keys, and replied with type `ingest`, environment `development` and `createDatasets: true`.
- Step 8 was not done: the owner couldn't turn on Honeycomb Intelligence, which the Honeycomb MCP server requires. Task 4K tries again. Until then, the owner checks traces in the Honeycomb UI.
