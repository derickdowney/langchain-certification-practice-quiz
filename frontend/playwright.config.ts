import { defineConfig, devices } from "@playwright/test";

const API_URL = "http://127.0.0.1:8001";
const APP_URL = "http://127.0.0.1:4173";
const ci = Boolean(process.env.CI);

// Run with `make e2e`, which first creates an empty quiz_e2e database.
export default defineConfig({
  testDir: "e2e",
  forbidOnly: ci,
  retries: ci ? 1 : 0,
  reporter: ci ? [["list"], ["html", { open: "never" }]] : "list",
  use: { baseURL: APP_URL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // The ports differ from the dev servers', so both can run at once. The empty values are on
  // purpose: they win over the .env files, so the tests never send traces with a real key.
  webServer: [
    {
      cwd: "../backend",
      command: [
        "uv run alembic upgrade head",
        "uv run python -m bootstrap.cli import-questions --content-dir ../frontend/e2e/content",
        "uv run uvicorn bootstrap.web:app --port 8001",
      ].join(" && "),
      url: `${API_URL}/api/health`,
      env: {
        APP_ENV: "test",
        DATABASE_URL: "postgresql+psycopg://quiz:quiz@localhost:5432/quiz_e2e",
        OTEL_EXPORTER_OTLP_ENDPOINT: "",
      },
    },
    {
      command:
        "npm run build && npx vite preview --host 127.0.0.1 --port 4173 --strictPort",
      url: APP_URL,
      env: { API_URL, VITE_HONEYCOMB_API_KEY: "" },
    },
  ],
});
