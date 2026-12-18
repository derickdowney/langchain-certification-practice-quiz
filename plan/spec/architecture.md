# Architecture

## Database: PostgreSQL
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
- In production it runs on Neon (see "Hosting" below).
- Code accesses it through SQLAlchemy 2.x. Schema changes use Alembic migrations.
- In local development, Postgres runs in Docker Compose.

## Code organization: vertical slices
All code follows the vertical-slice rules in [plan/CONVENTIONS.md](../CONVENTIONS.md#architecture-vertical-slices): code is organized by feature, not by technical layer.

```
backend/
  features/                   # one folder per user action
    get_health/               # report whether the API can reach the database (the template for every slice)
    get_question_bank/        # serve the published bank and its version
    import_questions/         # check the questions in content/ and sync them to the database (CLI)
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
content/                      # the question bank: questions/ (text files, whose headings are the course outline) and tags.txt (the approved tags)
docs/
  runbooks/                   # one per alert that can page
  postmortems/                # one per incident or game day
```

- Each backend slice contains at least three files (the full list is in [plan/CONVENTIONS.md](../CONVENTIONS.md#backend-backend)):
  - `handler.py`: pure logic
  - a thin adapter: `web.py` or `cli.py`
  - `test_handler.py`
- The slice list above is a starting point. To add a feature, add a folder and one registration line.
- Grading rules are a core domain rule, so they live in one place: `backend/shared/`. The frontend repeats the same small rule so it can give instant feedback, but the backend's result is the one that is saved.

## Hosting

Chosen in December 2026. It costs about $1 a month and still gives the owner experience with AWS.

```
Browser ─► Route 53 ─► API Gateway (HTTPS) ─► Lambda (React + API) ─► Neon Postgres
GitHub Actions ─► ECR ─► Lambda
```

| Part | Choice |
|---|---|
| App | One container image on AWS Lambda, in `us-east-2` (Ohio). It serves the built frontend, and the API under `/api`. The Lambda Web Adapter lets the normal web server run there |
| Front door | An API Gateway HTTP API, with an HTTPS certificate from ACM |
| Domain | `langchain-quiz.com`, with its DNS in Route 53 |
| Database | Neon Postgres 18 on the Free plan, in the same region |
| Secrets | AWS Systems Manager Parameter Store, as encrypted values |
| Infrastructure | Terraform, in `infra/`. Secrets never go in its files or its state |
| Deploys | GitHub Actions, with temporary AWS credentials through OIDC, so no AWS key is stored in GitHub |

What this means for the app:
- **Slow first visit:** after a quiet spell, Lambda and Neon both have to start up, so the first page can take a few seconds. Returning visitors notice it less, because the question bank is stored in their browser.
- **Traces:** Lambda pauses the app between requests, so traces must be sent before each response ends. Otherwise some are lost.
- **Database hours:** the Free plan allows 100 compute-hours a month, which is about 400 hours awake at the smallest size (a month has about 730). The database sleeps after 5 minutes without queries. Anything that queries it on a schedule, such as an uptime check, must run sparingly: if the hours run out, the site could lose its database until the next month. Neon's pay-as-you-go plan has no monthly minimum, so it is the way out.
  - **When the hours run out** (Neon's documentation, December 2026): the database is suspended until the next month or until the plan is upgraded, and connections fail with SQLSTATE `53000`. No data is lost. **The Free plan sends no warning.** The same happens after 5 GB of data transfer in a month.
  - **Where to see the hours used:** the Neon console, the project's **Overview** page, in the **Usage** section on the right, as "Compute" in CU-hours.
  - The compute is fixed at 0.25 CU (both ends of the autoscaling range), and suspends after 5 minutes without queries.
- **Waking the database:** the connection timeout must allow for Neon starting up.
- **Migrations and imports** run from GitHub Actions, which can reach Neon directly.
- **Rolling back** means pointing Lambda at the previous version of the app, which is kept.
- **Costs stay bounded:** the AWS account is a project in the AWS projects console, with a **spend limit of $20 a month** (the lowest it allows). It emails at 50%, 75% and 90%, and texts at 90%. At the limit the project **pauses**: its resources stop, so the site goes down, but the data is kept. Raising the limit resumes it, and some resources may then need starting by hand. **After 90 days paused, AWS deletes the project and everything in it.** API Gateway also limits how many requests it accepts, so a flood of requests can't use up the limit quickly.
- **Region:** the project's account allows only `us-east-2` (Ohio). In other regions, a service control policy set by AWS refuses Lambda, Parameter Store, ECR, API Gateway and the rest. Global services such as IAM and Route 53 work as usual.

The same image also runs outside Lambda, so the app isn't tied to it. [ecs-fargate.md](ecs-fargate.md) describes a bigger AWS setup as a possible future step.

## Technology stack

| Area | Choice |
|---|---|
| Frontend | React + TypeScript, built with Vite |
| Routing / server data | React Router, TanStack Query |
| Browser storage | IndexedDB (through the `idb` library) |
| Markdown and code display | react-markdown with syntax highlighting |
| Backend | Python 3.14, FastAPI, Pydantic v2 |
| Python tooling | uv (packages), Ruff (lint and format), Pyrefly (type checks), pytest |
| Database | PostgreSQL, SQLAlchemy 2.x, Alembic |
| Question content | Plain text files in a format of our own, which the import command checks |
| Authentication | WorkOS AuthKit with the WorkOS Python SDK |
| Observability | OpenTelemetry → Honeycomb (OTLP) |
| On-call and incidents | PagerDuty, paged by Honeycomb triggers and SLO burn alerts |
| Study coach (future) | LangChain deep agents (managed deep agents, `mda` CLI) on LangSmith |
| Frontend tests | Vitest + React Testing Library; Playwright for end-to-end tests |
| Local development | Docker Compose (Postgres) |
| Hosting | AWS Lambda and API Gateway, Neon Postgres, Terraform |
