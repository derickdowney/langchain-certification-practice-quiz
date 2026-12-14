# PLAN: LangChain Certification Practice Quiz

> **Read this first.** This file explains what the project is for, what it does and what it is built with. Anyone working on this repo, human or AI agent, should start here. It does not list build steps. The rules for organizing code are in [VERTICAL-SLICE-ARCHITECTURE.md](VERTICAL-SLICE-ARCHITECTURE.md).

## 1. Goal

Build a free online practice quiz that prepares people for the LangChain Academy certification exam.

LangChain Academy offers a 20-question practice quiz. This project goes further. It has a bank of **hundreds of questions**, written to be **harder than the real exam**. It has two modes:
- **Exam Mode** presents every question, in the same four sections as the real exam: Build, Test, Deploy and Monitor.
- **Practice Mode** lets users choose which topics to work on.

Someone who passes this quiz consistently can be confident of passing the official 40-question certification.

The project is also a learning exercise for its owner. It gives hands-on experience with:
- running a website for outside users and monitoring it with **OpenTelemetry tracing in Honeycomb**
- being **on call** for that website with **PagerDuty**: getting paged when it breaks, responding to the incident and writing up what happened
- adding sign-in with **WorkOS**
- building a **LangChain deep agent** into a real product

### What success looks like
- Moving between questions is instant, with no loading and no network request for each question.
- Questions can be added, changed or removed without touching application code.
- The whole quiz works without signing in, in both modes. Signing in adds saved history.
- Any user action can be followed from start to finish in Honeycomb, from the click in the browser to the database query.
- When the live site breaks, the person on call is paged. The page links to a runbook and to the Honeycomb data needed to find the cause.

## 2. Users

| User | What they do |
|---|---|
| Visitor | Takes quizzes in either mode without an account. Their history stays in their browser. |
| Signed-in learner | Takes quizzes too. Their history is saved to their account and is available on any device. |
| Content author | Writes and edits questions in content files (section 4.2). |
| On-call responder | The project owner. Gets paged through PagerDuty when the live site has a problem, fixes it and writes up what happened (section 3.6). |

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
- Every question also belongs to one **exam section**: Build, Test, Deploy or Monitor. These are the four sections of the real certification exam, and Exam Mode groups questions by them. The section is set separately from the topic path, because the notes are not organized by section. For example, Module 1 covers both building and deploying agents.

### 3.2 Quiz modes
Every quiz runs in one of two modes. The user picks the mode before starting.

| | Exam Mode | Practice Mode |
|---|---|---|
| Questions | Every published question | Only questions from the chosen topics |
| Order | Grouped into the four exam sections, in order: Build, Test, Deploy, Monitor | Shuffled, or grouped by topic |
| Length | All questions | All matching questions, or a set number |
| Right/wrong feedback | At the end, in the results | After each answer |
| Results | Overall score, score per section and score per topic | Overall score and score per topic |

#### Exam Mode
- Follows the layout of the real certification exam. Every published question appears, grouped into four sections in the exam's order: Build, Test, Deploy, Monitor.
- Questions are shuffled within each section.
- There are no filters. The point is to test everything.
- Like the real exam, it gives no right/wrong feedback along the way. At the end, the results show the score for each section, so the user can see which part of the exam needs work. They also show every question with its correct answer.

#### Practice Mode
- **Filter by topic:** pick one or more topics at any level, from a whole course down to a single subtopic.
- **Choose the order:**
  - *Shuffled*: questions from all the chosen topics are mixed together.
  - *By topic*: questions are grouped by topic, and topics appear in course order.
- **Choose the length:** all matching questions, or a set number of them.
- After each answer, the user sees whether they were right and what the correct answer is.
- **Retry:** start a quiz made only of flagged questions, or only of questions answered wrong before. Wrong answers in either mode count, so an Exam Mode run can be followed by a Practice Mode retry of just the misses.

#### Both modes
- Answer choices are shuffled every time (except true/false), so users can't memorize where the right answer sits.
- A quiz in progress survives a page refresh or a closed tab. This matters most in Exam Mode, which runs to hundreds of questions.
- **Flag questions** to come back to later.

### 3.3 Attempt history
Users never have to sign in.

| | Not signed in | Signed in |
|---|---|---|
| Where history is kept | This browser only | The user's account, on the server |
| Survives clearing browser data | No | Yes |
| Available on other devices | No | Yes |

- Each attempt records:
  - the date and time
  - the mode, and for Practice Mode the quiz settings (topics, order and length)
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
  - the quiz mode, the quiz settings and the number of questions
  - the score
  - the question bank version
  - whether the user is signed in
  - the app version
- Telemetry contains no personal data such as names or emails. Signed-in users are identified only by an internal user ID.
- Honeycomb boards, SLOs and alerts (triggers) cover the main user journeys:
  - loading the question bank
  - finishing a quiz, in either mode
  - saving an attempt
  - signing in
- Production alerts page the person on call through PagerDuty (section 3.6).
- Development and production use separate Honeycomb environments.

### 3.6 On-call and incident response
The owner is on call for the live site, the way a developer on a software team would be. PagerDuty handles the on-call side (section 4.7).

- When a production alert fires, PagerDuty pages the person on call.
- The responder handles each incident in these steps:
  1. **Acknowledge** the page in PagerDuty, so it stops escalating.
  2. **Investigate:** open the alert's runbook and the linked Honeycomb board, and follow the failing traces to the cause.
  3. **Mitigate:** stop the harm to users first, for example by rolling back a deploy. A full fix can come later.
  4. **Resolve** the incident in PagerDuty once users are no longer affected.
  5. **Write a postmortem:** a short, blameless write-up of what happened, how it was found, how it was fixed and what will stop it happening again.
- Every alert that can page has a **runbook** in `docs/runbooks/`: what the alert means, what to check first and how to fix the usual causes. Postmortems go in `docs/postmortems/`. Both are tracked in git.
- **Game days:** a small site may rarely break on its own, so the owner also breaks it on purpose and responds as if it were real.
  - A fault-injection setting, off by default, can make chosen endpoints slow or return errors.
  - Other drills include stopping the database or deploying a broken build.
  - Each game day ends with a postmortem, like a real incident.

### 3.7 Study coach agent (future)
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
- Everything else runs in the browser: building the question list for either mode, filtering, shuffling, moving between questions and right/wrong feedback. The server is needed only to load the bank, save history for signed-in users, and handle sign-in.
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
    section: build   # build, test, deploy or monitor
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
  shared/                     # database models and session, grading rules, telemetry, session check, fault injection, Result type
  hosts/                      # FastAPI web app and CLI; they only register slices
  bootstrap/                  # settings from the environment → dependencies → host
frontend/src/
  features/                   # the same idea: one folder per user action
    configure_quiz/           # pick Exam or Practice Mode; for Practice: topics, order, length, "flagged/missed only"
    take_quiz/
    review_results/
    view_history/
    sign_in/
  shared/                     # question bank cache (IndexedDB), API client, telemetry, UI building blocks
  app/                        # router and providers; they only register features
content/questions/            # the question bank (YAML)
docs/
  runbooks/                   # one per alert that can page
  postmortems/                # one per incident or game day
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

### 4.7 On-call with PagerDuty
- **Honeycomb detects, PagerDuty notifies.** Honeycomb triggers and SLO burn alerts are the only source of pages. They reach PagerDuty through Honeycomb's built-in PagerDuty integration. PagerDuty decides who is paged, how, and who is next if nobody answers.
- **Page on symptoms, not causes.** Pages come from what users feel: errors and slowness on the main journeys, and SLOs burning their error budget. Causes such as high CPU may show on boards, but they do not page on their own.
- **Two levels of urgency:**
  - *High:* the site or a main journey is broken, or an SLO is burning its budget fast. PagerDuty pages right away, at any hour, by push notification and phone call.
  - *Low:* an SLO is burning slowly, or something is wrong that does not stop users. PagerDuty opens an incident to handle during the day, without waking anyone.
- **Set up as a team would be.** There is one PagerDuty service for the production app, with an escalation policy and an on-call schedule. The owner is the only person on the schedule at first, but others can join the rotation later without other changes.
- **Only production pages.** Only the production Honeycomb environment is connected to PagerDuty. Development alerts never page anyone.
- **Every page carries its context.** Each alert links to its runbook and to the Honeycomb board or query to start from.
- **Deploys are visible.** Each production deploy sends a PagerDuty change event and adds a Honeycomb marker, so a responder can quickly see whether a recent deploy lines up with the problem.
- PagerDuty keys are secrets, like the Honeycomb keys, and are never committed.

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
| On-call and incidents | PagerDuty, paged by Honeycomb triggers and SLO burn alerts |
| Study coach (future) | LangChain deep agents (managed deep agents, `mda` CLI) on LangSmith |
| Frontend tests | Vitest + React Testing Library; Playwright for end-to-end tests |
| Local development | Docker Compose (Postgres) |
| Hosting | Not decided yet |

## 6. Not planned for now
- A time limit for Exam Mode
- A written explanation for each answer
- A web screen for editing questions (content files are used instead)
- Stopping users from looking up answers (see 4.1)
- Native mobile apps (the site should work in a phone's browser)
- Leaderboards, payments or social features

## 7. Open questions
- Where to host the frontend, the backend and the database.
- Whether to show a passing score, i.e. a "ready for the exam" mark, overall or for each exam section.
- Whether browser telemetry goes straight to Honeycomb or through an OpenTelemetry Collector.
- How to keep alerts reliable on a site with little traffic. Real traffic may be too sparse for SLOs to mean much, so a scheduled synthetic check that runs the main journeys may be needed.
- How the study coach appears in the app (chat, a report after each attempt, or both), and how its usage is limited.
- The visual design and the styling library.

## 8. Glossary
- **Question bank**: all published questions.
- **Bank version**: a hash that identifies one exact state of the question bank.
- **Revision**: one version of one question. Editing a question creates a new revision.
- **Topic path**: where a question belongs: Course → Module → Topic → Subtopic.
- **Exam section**: one of the four parts of the real exam: Build, Test, Deploy or Monitor. Every question belongs to one.
- **Exam Mode**: a quiz of every published question, grouped into the four exam sections, with feedback only at the end.
- **Practice Mode**: a quiz of questions the user chooses by topic, in the order and length they choose, with feedback after each answer.
- **Attempt**: one run through a quiz: its mode, settings, questions, answers and score.
- **Slice**: one feature folder (see VERTICAL-SLICE-ARCHITECTURE.md).
- **On call**: being the person who responds when the live site breaks.
- **Page**: an urgent alert that PagerDuty sends to the person on call.
- **Incident**: a production problem someone must respond to. PagerDuty tracks it from the first page until it is resolved.
- **Escalation policy**: PagerDuty's rule for who is paged, and who is paged next if nobody acknowledges in time.
- **Runbook**: instructions for responding to one specific alert.
- **Postmortem**: a blameless write-up after an incident: what happened, why, and what will prevent it next time.
- **Game day**: a planned exercise that breaks the site on purpose to practice incident response.
