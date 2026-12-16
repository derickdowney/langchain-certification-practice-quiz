import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { DISCLAIMER, SITE_NAME } from "./src/shared/disclaimer.ts";

// Link previews don't run JavaScript, so the wording must be in the HTML itself.
const disclaimerInHtml = {
  name: "disclaimer-in-html",
  transformIndexHtml: (html: string) =>
    html
      .replaceAll("%SITE_NAME%", SITE_NAME)
      .replaceAll("%DISCLAIMER%", DISCLAIMER),
};

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), disclaimerInHtml],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    // 127.0.0.1, not localhost: the API listens only on IPv4, and Node may try ::1 first.
    // The end-to-end tests set API_URL. `vite preview` uses this proxy too.
    proxy: { "/api": process.env.API_URL ?? "http://127.0.0.1:8000" },
  },
  test: {
    environment: "jsdom",
    // Only src/: the files in e2e/ belong to Playwright.
    include: ["src/**/*.test.{ts,tsx}"],
    setupFiles: "src/test-setup.ts",
  },
});
