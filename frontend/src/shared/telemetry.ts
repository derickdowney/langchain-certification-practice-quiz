import { HoneycombWebSDK } from "@honeycombio/opentelemetry-web";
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
