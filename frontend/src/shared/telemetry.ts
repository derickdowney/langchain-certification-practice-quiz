import { HoneycombWebSDK } from "@honeycombio/opentelemetry-web";
import { trace } from "@opentelemetry/api";
import { getWebAutoInstrumentations } from "@opentelemetry/auto-instrumentations-web";

/**
 * Trace page loads, clicks and fetch calls, and send the traces to Honeycomb.
 * Does nothing without a key, so tests, CI and machines without one send nothing.
 *
 * The key ends up in the public JavaScript, so it must be a write-only ingest key.
 */
export function startTelemetry(): void {
  // Read here, not when the module loads, so tests can change the values.
  const apiKey = import.meta.env.VITE_HONEYCOMB_API_KEY;
  if (!apiKey) {
    return;
  }

  new HoneycombWebSDK({
    apiKey,
    serviceName: "langchain-quiz-web",
    resourceAttributes: {
      "service.version": import.meta.env.VITE_APP_VERSION || "dev",
      "deployment.environment.name":
        import.meta.env.VITE_APP_ENV || "development",
    },
    instrumentations: [getWebAutoInstrumentations()],
  }).start();
}

/**
 * Record something the visitor did, as a span of its own. Each attribute's name gets the
 * prefix `app.`. Does nothing unless `startTelemetry` started the tracing.
 *
 * Never pass personal data or text that the visitor typed.
 */
export function recordAction(
  name: string,
  attributes: Record<string, string | number | boolean>,
): void {
  const prefixed = Object.fromEntries(
    Object.entries(attributes).map(([key, value]) => [`app.${key}`, value]),
  );
  trace
    .getTracer("langchain-quiz-web")
    .startSpan(name, { attributes: prefixed })
    .end();
}
