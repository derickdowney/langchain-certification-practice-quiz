import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { HomePage } from "@/features/home/HomePage";
import { SITE_NAME } from "@/shared/disclaimer";

function renderPage() {
  // retry: false, because the default retries would outlast the test's timeout.
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={client}>
      <HomePage />
    </QueryClientProvider>,
  );
}

test("shows that the API is ok", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({ status: "ok", database: "ok" })),
  );
  renderPage();

  expect(screen.getByRole("heading", { name: SITE_NAME })).toBeInTheDocument();
  expect(screen.getByText("API: checking…")).toBeInTheDocument();
  expect(await screen.findByText("API: ok")).toBeInTheDocument();
});

test("shows that the API is unreachable on an error", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({}, { status: 503 })),
  );
  renderPage();

  expect(await screen.findByText("API: unreachable")).toBeInTheDocument();
});
