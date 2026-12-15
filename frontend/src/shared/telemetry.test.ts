import { HoneycombWebSDK } from "@honeycombio/opentelemetry-web";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { startTelemetry } from "@/shared/telemetry";

// Under Vitest the real SDK resolves to a Node build that does nothing, so mock it.
const start = vi.hoisted(() => vi.fn());
vi.mock("@honeycombio/opentelemetry-web", () => ({
  HoneycombWebSDK: vi.fn(function () {
    return { start };
  }),
}));
vi.mock("@opentelemetry/auto-instrumentations-web", () => ({
  getWebAutoInstrumentations: () => [],
}));

beforeEach(() => {
  vi.clearAllMocks();
});

afterEach(() => {
  vi.unstubAllEnvs();
});

test("starts nothing without a key", () => {
  // Vitest loads .env.local, which may hold a real key, so empty it here.
  vi.stubEnv("VITE_HONEYCOMB_API_KEY", "");

  startTelemetry();

  expect(HoneycombWebSDK).not.toHaveBeenCalled();
});

test("starts the SDK with the key, version and environment", () => {
  vi.stubEnv("VITE_HONEYCOMB_API_KEY", "test-key");
  vi.stubEnv("VITE_APP_VERSION", "abc123");
  vi.stubEnv("VITE_APP_ENV", "production");

  startTelemetry();

  expect(HoneycombWebSDK).toHaveBeenCalledWith(
    expect.objectContaining({
      apiKey: "test-key",
      serviceName: "langchain-quiz-web",
      resourceAttributes: {
        "service.version": "abc123",
        "deployment.environment.name": "production",
      },
    }),
  );
  expect(start).toHaveBeenCalledOnce();
});
