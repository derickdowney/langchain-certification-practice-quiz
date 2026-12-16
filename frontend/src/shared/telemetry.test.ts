import { HoneycombWebSDK } from "@honeycombio/opentelemetry-web";
import { trace, type Tracer } from "@opentelemetry/api";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { recordAction, startTelemetry } from "@/shared/telemetry";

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
  vi.restoreAllMocks();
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

test("recordAction starts and ends one span, with prefixed attributes", () => {
  const end = vi.fn();
  const startSpan = vi.fn(() => ({ end }));
  vi.spyOn(trace, "getTracer").mockReturnValue({
    startSpan,
  } as unknown as Tracer);

  recordAction("quiz.finish", { "quiz.id": "a", "quiz.correct_count": 8 });

  expect(startSpan).toHaveBeenCalledExactlyOnceWith("quiz.finish", {
    attributes: { "app.quiz.id": "a", "app.quiz.correct_count": 8 },
  });
  expect(end).toHaveBeenCalledOnce();
});

test("recordAction does nothing when tracing never started", () => {
  expect(() => recordAction("quiz.start", { "quiz.id": "a" })).not.toThrow();
});
