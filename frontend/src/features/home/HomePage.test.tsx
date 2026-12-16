import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { expect, test, vi } from "vitest";
import { HomePage } from "@/features/home/HomePage";
import { SITE_NAME } from "@/shared/disclaimer";

// jsdom has no IndexedDB, so these tests always download the bank.
const bankResponse = () =>
  Response.json({ format: 1, version: "a", topics: [], questions: [{}, {}] });

function renderPage() {
  // retry: false, because the default retries would outlast the test's timeout.
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

test("shows how many questions are ready", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => bankResponse()),
  );
  renderPage();

  expect(screen.getByRole("heading", { name: SITE_NAME })).toBeInTheDocument();
  expect(screen.getByText("Loading the questions…")).toBeInTheDocument();
  expect(screen.queryByRole("link")).not.toBeInTheDocument();
  expect(await screen.findByText("2 questions ready")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Start quiz" })).toHaveAttribute(
    "href",
    "/quiz",
  );
});

test("offers to try again when the questions can't be loaded", async () => {
  const fetchMock = vi.fn(async () => Response.json({}, { status: 503 }));
  vi.stubGlobal("fetch", fetchMock);
  renderPage();

  expect(
    await screen.findByText("The questions couldn't be loaded."),
  ).toBeInTheDocument();

  fetchMock.mockImplementation(async () => bankResponse());
  await userEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByText("2 questions ready")).toBeInTheDocument();
});
