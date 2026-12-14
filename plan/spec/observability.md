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
- Honeycomb boards, SLOs and alerts (triggers) cover the main user journeys:
  - loading the question bank
  - finishing a quiz, in either mode
  - saving an attempt
  - signing in
- Production alerts page the person on call through PagerDuty (see [on-call.md](on-call.md)).
- Development and production use separate Honeycomb environments.

## Telemetry setup
- **Backend:** the OpenTelemetry Python SDK automatically instruments FastAPI, SQLAlchemy and outgoing HTTP calls. Custom spans and attributes come from a small helper in `shared/`. Data goes to Honeycomb over OTLP.
- **Frontend:** Honeycomb's OpenTelemetry Web SDK (`@honeycombio/opentelemetry-web`) traces page loads, fetch calls, user interactions and Core Web Vitals, and passes trace context to the backend.
- Keys come from environment variables and are never committed. The browser uses a write-only ingest key. An OpenTelemetry Collector can be added in front later.
