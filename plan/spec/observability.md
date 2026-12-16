# Observability

- The browser and the backend both send OpenTelemetry traces to Honeycomb.
- Each user action produces one trace across the browser, the API and the database. W3C trace context headers link the parts together.
- Spans carry custom attributes:
  - the quiz mode, the quiz settings and the number of questions
  - the score
  - the question bank version
  - whether the user is signed in
  - the app version
- Telemetry contains no personal data such as names or emails. Signed-in users are identified only by an internal user ID.
- Honeycomb boards, SLOs and alerts (triggers) cover the main user journeys, within the limits of the Honeycomb plan (see "Honeycomb plan limits" below):
  - loading the question bank
  - finishing a quiz, in either mode
  - saving an attempt
  - signing in
- Production alerts page the person on call through PagerDuty (see [on-call.md](on-call.md)).
- Development and production use separate Honeycomb environments.

## Honeycomb plan limits
Checked in December 2026 on honeycomb.io/pricing:
- **Free:** 2 triggers and no SLOs.
- **Pro** (from $150 a month): 100 triggers and 2 SLOs. More need the Enterprise plan.

The project uses the Free plan through phase 6. Phase 4's first paging alert uses one of its two triggers. The four SLOs listed above don't fit the Free plan, and only two fit Pro, so the owner chooses the plan at the start of phase 7 (task 7H) and the phase 7 tasks are fitted to it.

## Telemetry setup
- **Backend:** the OpenTelemetry Python SDK automatically instruments FastAPI, SQLAlchemy and outgoing HTTP calls. Custom spans and attributes come from a small helper in `shared/`. Data goes to Honeycomb over OTLP. In production the backend runs on Lambda, which pauses it between requests, so it must send its traces before each response ends (task 4M).
- **Frontend:** Honeycomb's OpenTelemetry Web SDK (`@honeycombio/opentelemetry-web`) traces page loads, fetch calls, user interactions and Core Web Vitals, and passes trace context to the backend.
- Keys come from environment variables and are never committed. The browser uses a write-only ingest key. An OpenTelemetry Collector can be added in front later.

### Spans for what visitors do in a quiz
The quiz runs in the browser without calling the API, so the frontend records these itself. Only `app.quiz.id`, a random ID made for each quiz, ties a quiz's spans together. They aren't in one trace.

| Span | When | Attributes |
|---|---|---|
| all three | | `app.quiz.id`, `app.quiz.mode`, `app.quiz.order`, `app.quiz.question_count`, `app.bank.version` |
| `quiz.start` | the first question appears | |
| `quiz.answer` | an answer is submitted | `app.question.id`, `app.question.revision_id`, `app.question.type`, `app.question.section`, `app.answer.correct` |
| `quiz.finish` | "See results" | `app.quiz.correct_count`, `app.quiz.score_percent` |
