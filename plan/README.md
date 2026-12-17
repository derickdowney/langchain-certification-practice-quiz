# Build plan

This folder holds the product spec, and the build plan that breaks it into small tasks. Each task is one commit that an agent can finish in one session. Read this file first, then your own task's file and only what it tells you to read.

| Path | What it is | Who reads it |
|---|---|---|
| `README.md` | This file: the product in brief, how to do a task, and the task index | Every agent |
| `tasks/` | One file per task | The agent doing that task |
| `CONVENTIONS.md` | Code architecture (vertical slices), layout, commands and rules | Agents whose task touches code |
| `spec/` | What we're building and why, one file per area | Agents writing a task file (TEMPLATE.md says which files). Agents doing a task: only the files its *Implements* line names, and only when the task file leaves a question open |
| `TEMPLATE.md` | How to write a task file | Agents writing a task file |

## The product in brief

A free, unofficial practice quiz for the LangChain Academy certification exam, written to be harder than the real thing. It has no affiliation with LangChain, and says so on every page. The browser downloads the whole question bank once and runs quizzes locally. **Exam Mode** presents every question in the exam's four sections: Build, Test, Deploy and Monitor. **Practice Mode** lets the user filter questions by topic and tag. Signing in with WorkOS is optional and saves history to a FastAPI + PostgreSQL backend. Every user action is traced in Honeycomb, and production alerts page the owner through PagerDuty. Questions live in YAML files under `content/` and are imported into the database. The site runs on AWS Lambda, with a Neon Postgres database.

**Placeholder questions for now.** The owner is still working through the LangChain Academy course. Until it's done, the app is built and tested against 10 placeholder questions that aren't about LangChain (task 2E). Real questions replace them in phase 8. Don't write real questions in any other task.

## How to do a task

1. **Pick one.** If the owner gave a key (e.g. `3B`), do that task. If any task it needs is not ticked, say so and stop. Otherwise, take the first unticked task in the index below whose needed tasks are all ticked. Skip phase 8: its tasks are only done when the owner asks for them by key. If no task is left, say so and stop.
2. **Find its file:** `plan/tasks/<KEY>-*.md`. Task files are written just in time. If the file doesn't exist yet, write it by following [TEMPLATE.md](TEMPLATE.md), show it to the owner and stop. Don't stage or commit it: the session that does the task commits it along with the work, so each task stays one commit. Someone does the task itself in a later session.
3. **Read** the task file, then everything its *Read first* section lists, which always includes the *Completion notes* of the tasks it needs. If the task touches code, read all of [CONVENTIONS.md](CONVENTIONS.md) too. The task file should have everything else you need. If it leaves a question open, read the spec files its *Implements* line names, and only those. Never read all of `spec/`.
   Then run `git status`. `quiz-Q&A.md` is often modified: that's the owner's, so leave it alone. If step 2 wrote this task's file in an earlier session, that file is new and uncommitted, which is expected. So are edits to `plan/README.md` that only touch this task's index line or add lines for tasks split from it, because writing the file may correct its needs or split it (`git diff plan/README.md` shows them). If anything else is changed or new, it may be the owner's work or an unfinished earlier try at this task: ask the owner which before you touch it.
4. **For tasks marked [you],** the work needs the owner's accounts or decisions. Guide the owner one step at a time, and check what you can yourself, for example that a key works. Never ask the owner to paste a secret into the chat.
5. **Do the steps.** Stay inside the task: anything under *Out of scope* belongs to another task.
6. **Check your work.** Every item under *Done when* must pass, and so must `make check` once it exists. Fix anything you broke. If an item needs the owner, such as looking at a page in a browser or at Honeycomb, ask them and wait for the answer.
7. **Write the Completion notes** in the task file. Include the decisions you made, names you chose, anything that differs from the file, and what later tasks should know. A few lines is enough.
8. **Tick the task** in the index below: change `- [ ]` to `- [x]`.
9. **Hand over for review.** The owner stages every change, so they can review it first: never run `git add` (or `git commit -a`, or `git commit <paths>`, which stage for you). Report to the owner what changed, what to review and anything surprising. List the files this task changed, so the owner knows what to stage: a folder the task created, such as `frontend/`, can be listed whole, and the owner's unrelated changes are left out. Then wait until the owner says the changes are staged.
10. **Commit what the owner staged.** Run `git diff --cached --name-status` and compare it with your list. If something is missing, or something else is staged (such as `quiz-Q&A.md`), ask the owner before you commit. Then run `git commit` without paths or `-a`. The message is the task file's first heading without the `# ` and without `[you]`, e.g. `1E: Create the Honeycomb account and environments`. Don't push unless the owner or the task says to. Then stop. Do one task per session.

**When something is wrong,** stop and ask the owner instead of guessing. For example, the task file may be unclear, or it may contradict the code or the spec. If you find needed work that no task covers, add a line for it to the index, using the next free letter in the right phase and ending the line with "(added during <KEY>)". Mention it to the owner, but don't do the work.

## Index

Each line has the task's key, [you] if the owner must do it, a one-line summary and the tasks it needs. Keys never change. A new task gets the next free letter in its phase.

### Phase 1: Foundations
- [x] **1A** Backend project: uv, Ruff, pytest, the slice folders and the `Result` type
- [x] **1B** Local Postgres in Docker Compose, settings from the environment, database sessions (needs 1A)
- [x] **1C** Alembic migrations and a test-database fixture (needs 1B)
- [x] **1D** FastAPI app and the first slice: `GET /api/health` (needs 1C)
- [x] **1E** [you] Create the Honeycomb account, its development and production environments, and the development keys (needs 1B)
- [x] **1F** Backend tracing to Honeycomb, with a helper for custom attributes (needs 1D, 1E)
- [x] **1G** Frontend project: Vite, React, TypeScript, tests, lint, and a page that calls the API (needs 1D)
- [x] **1H** Browser tracing, joined to backend traces through `traceparent` (needs 1F, 1G)
- [x] **1I** CI on GitHub Actions running `make check` against a real Postgres (needs 1D, 1G)

### Phase 2: Question content pipeline
- [x] **2A** YAML format for the course outline, the approved tags and the question files, and its validation (needs 1A)
- [x] **2B** `import-questions --check` command, the placeholder course outline and tags, and a content check in CI (needs 2A, 1I)
- [x] **2C** Database tables for topics, questions, revisions and bank versions (needs 1C)
- [x] **2D** Import questions into the database: add, revise, retag, retire, and publish a new bank version (needs 2B, 2C)
- [x] **2E** 10 placeholder questions that exercise every question type, exam section and topic depth, some with tags (needs 2D)
- [ ] **2F** Write questions as plain `Q:`, `A:` and `W:` lines under headings instead of YAML. The owner's notes move into `content/`, where unfinished questions are drafts (needs 2D, 2E, 3H) (added after 3H)

### Phase 3: Walking skeleton
- [x] **3A** Serve the published bank, including each question's tags, at `GET /api/question-bank` with an `ETag` and `304 Not Modified` (needs 1F, 2D, 2E)
- [x] **3B** Grading rule in the backend and frontend `shared/` folders, both tested against one shared set of cases (needs 1G, 2A)
- [x] **3C** Cache the bank in IndexedDB, start from it, and refresh it in the background (needs 1G, 3A)
- [x] **3D** Markdown and code display component (needs 1G)
- [x] **3E** Take a quiz of all questions, shuffled, one at a time, with right/wrong shown after each answer. Each question's choices are shuffled too, except true/false (needs 3B, 3C, 3D)
- [x] **3J** Answer in one click: picking a choice submits it right away in single choice and true/false questions, which no longer have a button for it. Multiple select keeps its button, which says "Submit" instead of "Check answer". Moving between choices with the arrow keys must not submit one. Record the new behavior in `spec/quiz-modes.md`, and update the task files that rely on the old one (3G, 3H) (needs 3E) (added during 3E)
- [x] **3F** Results summary: overall score and score per topic (needs 3E)
- [x] **3G** Custom spans and attributes for starting, answering and finishing a quiz (needs 1H, 3F, 3J)
- [x] **3H** Playwright end-to-end test of the skeleton, run in CI, starting with the disclaimer dialog. It uses its own copy of the placeholder content (`frontend/e2e/content/`) in its own database, `quiz_e2e`. Create that database both in the local init script and in a way that works on an existing volume (init scripts run only on an empty one), and in CI (needs 1I, 3F, 3I, 3J)
- [x] **3I** Say clearly that the site is unofficial, as described in `spec/disclaimer.md`: the dialog on landing, the banner on every page, the titles, the link previews and a root `README.md` (needs 1G) (added after 2A)

### Phase 4: Go live and on call
Hosting is chosen: AWS Lambda and Neon, for about $1 a month. Read "Hosting" in `spec/architecture.md` before writing a task file for this phase.
- [ ] **4A** [you] Decide whether the live site is hidden, or marked as a preview, while it serves placeholder questions, and what the disclaimer says until then. Record the answer in `spec/disclaimer.md` and `spec/scope.md` (needs 3I)
- [ ] **4B** Production container image that runs on Lambda (through the Lambda Web Adapter) and anywhere else: one server for the built frontend and the API under `/api`, with no `.env` files in the image. The browser's `VITE_*` settings are build arguments, because Vite builds them into the JavaScript (needs 1H)
- [ ] **4M** Make the backend work well on Lambda: read production secrets from Parameter Store at startup, send traces before each response ends, and allow for Neon waking up (the 3-second connection timeout in `shared/db.py` may be too short) (needs 1F, 4B) (added after 2A)
- [ ] **4C** [you] Create the production accounts and secrets. In AWS, turn on MFA and a $5 budget alert before anything else. Create the Neon database (Free plan, `us-east-1`) and the production Honeycomb ingest keys, and put the secrets in Parameter Store. Check what Neon does when the Free plan's hours run out, and record it (needs 1E)
- [ ] **4L** Terraform in `infra/` for the AWS setup: ECR, Lambda, API Gateway with a request limit, the HTTPS certificate, DNS, how long logs are kept, and the role GitHub deploys with. The domain name is a single variable. The owner points `langchain-quiz.com` at Route 53 (needs 4B, 4C, 4M) (added after 2A)
- [ ] **4D** Deploy `main` automatically after CI passes: run migrations on Neon first, then release a new Lambda version, with the commit SHA as the app version. Keep the previous version, so that rolling back is one quick step (needs 1I, 3H, 3I, 4A, 4L)
- [ ] **4E** Import `content/` into production once for the first deploy, then whenever it changes on `main`, without a redeploy. GitHub Actions runs the import straight against Neon (needs 4D, 2D)
- [ ] **4F** [you] Set up PagerDuty: account, phone app, notification rules, service, escalation policy, on-call schedule, and the connection from Honeycomb's production environment. The Free plan has low-urgency incidents but no change events (checked in December 2026): record that in `spec/on-call.md` (needs 1E)
- [ ] **4G** Fault-injection setting for game days, off by default (needs 1D, 1F)
- [ ] **4K** [you] Connect Honeycomb to Claude Code (the Honeycomb MCP server), so agents can check traces themselves. It requires Honeycomb Intelligence, which the owner couldn't turn on during 1E. Optional: if it still isn't available, record why and tick this anyway (needs 1E) (added during 1E)
- [ ] **4H** First paging alert: a Honeycomb trigger on errors from `GET /api/question-bank` that pages through PagerDuty, with a runbook (needs 3A, 4E, 4F)
- [ ] **4I** Each deploy and each rollback adds a Honeycomb marker. PagerDuty change events are left out, because its Free plan doesn't include them (needs 4D)
- [ ] **4J** [you] First drill: break the question bank on purpose, handle the page, and write the first postmortem (needs 4G, 4H, 4I)

### Phase 5: Quiz features
- [ ] **5A** A quiz in progress survives a refresh and keeps the bank version it started with (needs 3C, 3G, 3H)
- [ ] **5B** Practice Mode question selection: topic filter, order and length (pure logic) (needs 3E)
- [ ] **5C** Quiz setup screen with the Practice Mode options. The choice of a mode comes with 5D, because every push deploys (needs 5A, 5B)
- [ ] **5K** Filter Practice Mode by tag, next to the topic filter: the selection logic, and a control that offers only the tags published questions use (needs 5C) (added during 2A)
- [ ] **5D** Exam Mode: choose it on the setup screen, then every question in Build, Test, Deploy, Monitor order, with no feedback until the end (needs 5C)
- [ ] **5E** Exam results: score per section, and a review of every question with its correct answer (needs 3F, 5D)
- [ ] **5F** Save finished attempts in the browser, in the structured attempt format that phase 6 also sends to the server, with each question's revision ID (needs 5A, 5D)
- [ ] **5G** History screen: past attempts and the details of each (needs 5E, 5F)
- [ ] **5H** Flag questions during a quiz, in the exam results and in the history (needs 5G)
- [ ] **5I** Retry: Practice Mode options for flagged questions only and missed questions only (needs 5H)
- [ ] **5J** Playwright tests for both modes, the history, the topic and tag filters, flags and retry (needs 3H, 5I, 5K)
- [ ] **5L** [you] Email LangChain a link to the site and ask for their blessing, as described in `spec/disclaimer.md`. The agent drafts the email and the owner sends it, before sharing the site widely. Record the answer (needs 3I, 4D, 5E) (added after 2A)

### Phase 6: Accounts and saved history
- [ ] **6A** [you] Create the WorkOS account and AuthKit setup. Choose the sign-in callback path under `/api`, which 6B then uses. Add the keys and a cookie password for development to `backend/.env`, and the production ones to Parameter Store. The app's name on the sign-in page says "unofficial" (`spec/disclaimer.md`). Every push to `main` deploys, so production must have them before 6B's code arrives (needs 4C)
- [ ] **6B** Sign-in: `sign_in` and `complete_sign_in` slices, users table, sealed session cookie (needs 6A, 1F)
- [ ] **6C** `sign_out` and `get_current_user` slices, and the shared session check (needs 6B)
- [ ] **6D** Frontend sign-in and sign-out, and the "signed in" telemetry attribute (needs 6C, 1H)
- [ ] **6E** Attempt tables and `submit_attempt`: the server grades and saves an attempt in the format from 5F (needs 6C, 3B, 2C, 5F)
- [ ] **6F** `list_attempts` and `get_attempt` slices (needs 6E)
- [ ] **6G** Signed-in users save attempts to the server, and their history and the "missed only" retry come from it (needs 6D, 6F, 5G, 5I)
- [ ] **6H** Flags on the server: `flag_question` and `list_flagged_questions`, used when signed in (needs 6C, 5H)
- [ ] **6I** After sign-in, offer to move browser history into the account (`import_local_history`) (needs 6G, 6H)
- [ ] **6J** End-to-end tests for the signed-in flows, which settles how they sign in (an open question in `spec/scope.md`). The method must also work against production, because 7E's synthetic check signs in the same way, so a sign-in shortcut that exists only in development or tests won't do (needs 6I, 3H)

### Phase 7: Reliability
7H comes first: the SLOs and alerts below don't fit Honeycomb's Free plan (see `spec/observability.md`).
- [ ] **7H** [you] Choose the Honeycomb plan for alerting (Free: 2 triggers, no SLOs; Pro: 100 triggers, 2 SLOs, from $150 a month). The budget is tight, so expect to stay on Free. Record the choice in `spec/observability.md`, and rewrite 7A–7D to fit its limits (needs 4H)
- [ ] **7A** Honeycomb SLOs for loading the bank, finishing a quiz, saving an attempt and signing in (needs 4D, 6G, 7H)
- [ ] **7B** Burn alerts on each SLO, sent to PagerDuty as high or low urgency (needs 7A, 7E, 4F)
- [ ] **7C** A Honeycomb board for each main journey (needs 7A)
- [ ] **7D** A runbook for every alert that can page (needs 7B)
- [ ] **7E** Scheduled synthetic check that runs the main journeys against production, so alerts have steady traffic to judge. It signs in the way 6J's tests do, and settles an open question in `spec/scope.md`. Each run wakes the database, so run it sparingly to stay within Neon's free hours (about every 30 minutes at most). It must also report when the site doesn't answer at all, because the app sends no traces then (needs 4D, 6J)
- [ ] **7F** [you] Game day: database outage, by cutting the app off from Neon (needs 7D)
- [ ] **7G** [you] Game day: a bad deploy, fixed by rolling back (needs 7D)

### Phase 8: Real questions (once the owner has finished the course)
Only the owner starts these, by key, when they're ready. Until then the app runs on the placeholder questions. Add a task here for each new topic as the notes grow.
- [ ] **8A** Describe what belongs in each exam section: Build, Test, Deploy, Monitor
- [ ] **8B** Add the real course outline from the notes, next to the placeholder outline (needs 2B)
- [ ] **8C** A guide for writing questions, and the first real topic file: MCP (needs 8A, 8B, 2D)
- [ ] **8D** Questions for Managed Agents Overview (needs 8C)
- [ ] **8E** Questions for Context, part 1: context, context windows and `instructions.md` (needs 8C)
- [ ] **8F** Questions for Context, part 2: skills (needs 8E)
- [ ] **8G** Questions for Context Hub (needs 8C)
- [ ] **8H** Questions for Tools (needs 8C)
- [ ] **8I** Questions for Human in the Loop (needs 8C)
- [ ] **8J** Questions for Middleware (needs 8C)
- [ ] **8K** Bank coverage report: questions per section and per topic, and the gaps (needs 2D)
- [ ] **8L** Remove the placeholder questions, outline and tags from `content/`. The end-to-end tests keep their own copy from 3H (needs 8K, 3H)
- [ ] **8M** Questions for Subagents (needs 8C)
- [ ] **8N** Tag the real questions: propose the approved tags for `content/tags.yaml`, then have an LLM suggest each question's tags from that list. The owner reviews both. Do it once most topics are written, and again as topics are added (needs 8C) (added during 2A)
