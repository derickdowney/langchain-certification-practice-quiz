import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// React Testing Library only cleans up by itself when Vitest's globals are on.
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
