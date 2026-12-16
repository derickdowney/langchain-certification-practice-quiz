import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// React Testing Library only cleans up by itself when Vitest's globals are on.
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// jsdom has no showModal or close.
HTMLDialogElement.prototype.showModal = function () {
  this.open = true;
};
HTMLDialogElement.prototype.close = function () {
  this.open = false;
};

// jsdom has no layout, so it has no scrollIntoView either.
Element.prototype.scrollIntoView = () => {};
