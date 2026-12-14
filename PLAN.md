# PLAN: LangChain Certification Practice Quiz

> **Read this first.** This file explains what the project is for, what it does and what it is built with. Anyone working on this repo, human or AI agent, should start here. It does not list build steps. The rules for organizing code are in [VERTICAL-SLICE-ARCHITECTURE.md](VERTICAL-SLICE-ARCHITECTURE.md).

## 1. Goal

Build a free online practice quiz that prepares people for the LangChain Academy certification exam.

LangChain Academy offers a 20-question practice quiz. This project goes further. It has a bank of **hundreds of questions**, written to be **harder than the real exam**. Someone who passes this quiz consistently can be confident of passing the official 40-question certification.

The project is also a learning exercise for its owner. It gives hands-on experience with:
- running a website for outside users and monitoring it with **OpenTelemetry tracing in Honeycomb**
- adding sign-in with **WorkOS**
- building a **LangChain deep agent** into a real product

### What success looks like
- Moving between questions is instant, with no loading and no network request for each question.
- Questions can be added, changed or removed without touching application code.
- The whole quiz works without signing in. Signing in adds saved history.
- Any user action can be followed from start to finish in Honeycomb, from the click in the browser to the database query.

## 2. Users

| User | What they do |
|---|---|
| Visitor | Takes quizzes without an account. Their history stays in their browser. |
| Signed-in learner | Takes quizzes too. Their history is saved to their account and is available on any device. |
| Content author | Writes and edits questions in content files (section 4.2). |

## 3. Features

### 3.1 Question bank
- Questions come from the study notes in [quiz-Q&A.md](quiz-Q&A.md). The notes are flashcards, each with a question and a written answer. Each note becomes one or more exam-style questions.
- Question types:
  - **Single choice**: exactly one correct answer among several choices.
  - **Multiple select**: "select all that apply". The answer counts as correct only if the user picks exactly the right set.
  - **True / false**.
  - **Code**: any of the types above where the question or the choices contain code, e.g. "Which `define_deep_agent` call is valid?"
- Questions and choices are written in Markdown, so code blocks are shown with syntax highlighting.
- **Hard on purpose:**
  - Wrong choices are believable. They come from related concepts, such as skill metadata vs. skill instructions, or `.env` vs. `instructions.md`.
  - Exact details matter: file names, argument names such as `interrupt_on`, and default values such as the 85% summarization threshold.
  - Some questions describe a scenario ("Your agent does X. Why?"). Others ask "Which of these is NOT true?"
  - Multiple-select questions give no partial credit.
- **Accuracy:** every correct answer is checked against official LangChain course material and docs, not just the notes.
- Every question has a **topic path** that follows the headings in the notes: Course → Module → Topic → Subtopic. Example: *Building and Deploying Managed Agents → Module 1 → Tools and Middleware → MCP*.

### 3.2 Taking a quiz
- **Filter by topic:** pick one or more topics at any level, from a whole course down to a single subtopic.
- **Choose the order:**
  - *Shuffled*: questions from all the chosen topics are mixed together.
  - *By topic*: questions are grouped by topic, and topics appear in course order.
- Answer choices are shuffled every time (except true/false), so users can't memorize where the right answer sits.
- **Choose the length:** all matching questions, or a set number of them.
- After each answer, the user sees whether they were right and what the correct answer is.
- At the end, a results summary shows the overall score and the score for each topic.
- A quiz in progress survives a page refresh or a closed tab.
- **Flag questions** to come back to later.
- **Retry:** start a quiz made only of flagged questions, or only of questions answered wrong before.

### 3.3 Attempt history
Users never have to sign in.

| | Not signed in | Signed in |
|---|---|---|
| Where history is kept | This browser only | The user's account, on the server |
| Survives clearing browser data | No | Yes |
| Available on other devices | No | Yes |

- Each attempt records:
  - the date and time
  - the quiz settings (topics, order and length)
  - every question shown and the answer or answers chosen
  - whether each answer was right
  - the final score
- Flags and the list of missed questions are stored the same way as history.
- When a visitor signs in, the app offers to move the history stored in their browser into their account.
- The server grades saved attempts itself, using the answers the user chose. It does not trust a right or wrong result sent by the browser.
- History stays accurate when questions change later. Each attempt is linked to the exact version (revision) of each question the user saw.

### 3.4 Sign-in
- Sign-in is optional. It uses WorkOS AuthKit, which provides a hosted sign-in page.
- Users can sign out at any time.

### 3.5 Observability
- The browser and the backend both send OpenTelemetry traces to Honeycomb.
- Each user action produces one trace across the browser, the API and the database. W3C trace context headers link the parts together.
- Spans carry custom attributes:
  - the quiz settings and the number of questions
  - the score
  - the question bank version
  - whether the user is signed in
  - the app version
- Telemetry contains no personal data such as names or emails. Signed-in users are identified only by an internal user ID.
- Honeycomb boards, SLOs and alerts (triggers) cover the main user journeys:
  - loading the question bank
  - finishing a quiz
  - saving an attempt
  - signing in
- Development and production use separate Honeycomb environments.

### 3.6 Study coach agent (future)
- A LangChain deep agent that reviews a signed-in user's attempt history and finds their weak topics. It then suggests what to study next and exercises to try.
- It is built as a managed deep agent and deployed to LangSmith, which also practices the skills the certification covers.
- It reads data only through tools that call this project's API, and only for the user who asked.
- It is traced like the rest of the system.
- It is not part of the first release. Attempt history is stored in a structured format now so the agent can use it later.

## 4. Key design decisions

### 4.1 Load every question once, then work locally
- On the first visit, the browser downloads the whole published question bank as one JSON file. A few hundred questions come to well under 1 MB.
- The bank is stored in the browser's **IndexedDB**. Compared with localStorage, IndexedDB holds far more than about 5 MB, stores structured data, and does not freeze the page while it reads or writes.
- Each bank has a version, which is a hash of its contents. On later visits:
  - The app starts right away from the stored copy.
  - In the background, it asks the server whether a newer version exists, using an HTTP `ETag`. The server answers `304 Not Modified` if nothing changed.
  - A newer version downloads without interrupting the user. A quiz in progress keeps the version it started with.
- Everything else runs in the browser: filtering, shuffling, moving between questions and right/wrong feedback. The server is needed only to load the bank, save history for signed-in users, and handle sign-in.
- **Accepted trade-off:** the downloaded file includes the correct answers, so a determined user could find them with the browser's developer tools. That is acceptable for a practice quiz, and the server still grades saved history itself.

### 4.2 Questions are content, not code
- Questions live in YAML files under `content/questions/`, one file per topic. The files are tracked in git, so every change has a history and can be reviewed.
- An **import command** checks every file against the question schema and syncs the questions into the database. The app serves whatever is in the database.
- To change questions, edit the YAML and run the import. No code change or redeploy is needed.
- Each question has a permanent ID:
  - Editing a question creates a new revision.
  - Removing it from the YAML retires it. A retired question is left out of new quizzes but kept for history.
- A web screen for editing questions may come later. It would write to the same tables.

Example (illustrative only; the import command defines the final schema):

```yaml
# content/questions/building-and-deploying-managed-agents/module-1/tools-and-middleware/mcp.yaml
topic: [Building and Deploying Managed Agents, Module 1, Tools and Middleware, MCP]
questions:
  - id: mcp-tool-name-prefix
    type: single_choice
    prompt: >
      Your agent connects to two MCP servers that both offer a tool called `search`.
      How does a managed deep agent keep the two tools apart?
    choices:
      - text: Each tool's name gets its server's name as a prefix
        correct: true
      - text: The second server's `search` tool is skipped
      - text: You must rename one of the tools with `include_tools`
      - text: The tool from the server defined first in `tools/mcp.py` wins
```

### 4.3 Database: PostgreSQL
- It stores:
  - the question bank: topics, questions and revisions
  - users, identified by their WorkOS user ID
  - attempts and the answers within them
  - flags
- Why PostgreSQL:
  - The data is relational: user → attempts → answers → question revisions.
  - JSONB columns suit question choices and the answers users select.
  - SQLAlchemy and OpenTelemetry both support it well.
  - Cheap managed hosting is widely available.
- Code accesses it through SQLAlchemy 2.0. Schema changes use Alembic migrations.
- In local development, Postgres runs in Docker Compose.

### 4.4 Code organization: vertical slices
All code follows [VERTICAL-SLICE-ARCHITECTURE.md](VERTICAL-SLICE-ARCHITECTURE.md): code is organized by feature, not by technical layer.

```
backend/
  features/                   # one folder per user action
    get_question_bank/        # serve the published bank and its version
    import_questions/         # check the YAML in content/ and sync it to the database (CLI)
    submit_attempt/           # grade and save a signed-in user's attempt
    list_attempts/            # a user's attempt history
    get_attempt/              # one attempt, with every question and answer
    import_local_history/     # move attempts stored in the browser into an account
    flag_question/            # flag or unflag a question
    list_flagged_questions/
    sign_in/                  # send the user to WorkOS AuthKit
    complete_sign_in/         # handle the WorkOS callback and start a session
    sign_out/
    get_current_user/
  shared/                     # database models and session, grading rules, telemetry, session check, Result type
  hosts/                      # FastAPI web app and CLI; they only register slices
  bootstrap/                  # settings from the environment → dependencies → host
frontend/src/
  features/                   # the same idea: one folder per user action
    configure_quiz/           # topic filter, order, length, "flagged/missed only"
    take_quiz/
    review_results/
    view_history/
    sign_in/
  shared/                     # question bank cache (IndexedDB), API client, telemetry, UI building blocks
  app/                        # router and providers; they only register features
content/questions/            # the question bank (YAML)
```

- Each backend slice contains three files:
  - `handler.py`: pure logic
  - a thin adapter: `web.py` or `cli.py`
  - `test_handler.py`
- The slice list above is a starting point. To add a feature, add a folder and one registration line.
- Grading rules are a core domain rule, so they live in one place: `backend/shared/`. The frontend repeats the same small rule so it can give instant feedback, but the backend's result is the one that is saved.

### 4.5 Sign-in flow
- FastAPI runs the WorkOS AuthKit flow with the WorkOS Python SDK. It redirects the user to WorkOS, handles the callback and starts a session.
- The session lives in a secure, httpOnly, encrypted ("sealed") cookie, so JavaScript in the browser never handles tokens.
- The frontend and the API are served from the same site, with the API under `/api`, which keeps the cookie setup simple.
- The question bank endpoint is public. The history, flag and import endpoints require a session.
- The database stores the WorkOS user ID and only the profile data needed for display.

### 4.6 Telemetry setup
- **Backend:** the OpenTelemetry Python SDK automatically instruments FastAPI, SQLAlchemy and outgoing HTTP calls. Custom spans and attributes come from a small helper in `shared/`. Data goes to Honeycomb over OTLP.
- **Frontend:** Honeycomb's OpenTelemetry Web SDK (`@honeycombio/opentelemetry-web`) traces page loads, fetch calls, user interactions and Core Web Vitals, and passes trace context to the backend.
- Keys come from environment variables and are never committed. The browser uses a write-only ingest key. An OpenTelemetry Collector can be added in front later.

## 5. Technology stack

| Area | Choice |
|---|---|
| Frontend | React + TypeScript, built with Vite |
| Routing / server data | React Router, TanStack Query |
| Browser storage | IndexedDB (through the `idb` library) |
| Markdown and code display | react-markdown with syntax highlighting |
| Backend | Python 3.12+, FastAPI, Pydantic v2 |
| Python tooling | uv (packages), Ruff (lint and format), pytest |
| Database | PostgreSQL, SQLAlchemy 2.0, Alembic |
| Question content | YAML files, validated with Pydantic |
| Authentication | WorkOS AuthKit with the WorkOS Python SDK |
| Observability | OpenTelemetry → Honeycomb (OTLP) |
| Study coach (future) | LangChain deep agents (managed deep agents, `mda` CLI) on LangSmith |
| Frontend tests | Vitest + React Testing Library; Playwright for end-to-end tests |
| Local development | Docker Compose (Postgres) |
| Hosting | Not decided yet |

## 6. Not planned for now
- A timed exam-simulation mode
- A written explanation for each answer
- A web screen for editing questions (content files are used instead)
- Stopping users from looking up answers (see 4.1)
- Native mobile apps (the site should work in a phone's browser)
- Leaderboards, payments or social features

## 7. Open questions
- Where to host the frontend, the backend and the database.
- Whether to show a passing score, i.e. a "ready for the exam" mark.
- Whether browser telemetry goes straight to Honeycomb or through an OpenTelemetry Collector.
- How the study coach appears in the app (chat, a report after each attempt, or both), and how its usage is limited.
- The visual design and the styling library.

## 8. Glossary
- **Question bank**: all published questions.
- **Bank version**: a hash that identifies one exact state of the question bank.
- **Revision**: one version of one question. Editing a question creates a new revision.
- **Topic path**: where a question belongs: Course → Module → Topic → Subtopic.
- **Attempt**: one run through a quiz: its settings, questions, answers and score.
- **Slice**: one feature folder (see VERTICAL-SLICE-ARCHITECTURE.md).
