// Also defines the other IndexedDB globals, such as IDBDatabase, which idb needs.
import "fake-indexeddb/auto";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, waitFor } from "@testing-library/react";
import { IDBFactory } from "fake-indexeddb";
import type { ReactNode } from "react";
import { beforeEach, expect, test, vi } from "vitest";
import { BANK_FORMAT, type QuestionBank } from "@/shared/question_bank/bank";
import { readStoredBank, saveBank } from "@/shared/question_bank/store";
import { useQuestionBank } from "@/shared/question_bank/useQuestionBank";

// An empty database for each test.
beforeEach(() => {
  vi.stubGlobal("indexedDB", new IDBFactory());
});

function bank(version: string, format = BANK_FORMAT): QuestionBank {
  return { format, version, topics: [["Course"]], questions: [] };
}

function bankResponse(version: string, format = BANK_FORMAT): Response {
  return Response.json(bank(version, format), {
    headers: { ETag: `"${format}-${version}"` },
  });
}

function stubFetch(answer: () => Promise<Response>) {
  const fetchMock = vi.fn<typeof fetch>(answer);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function renderBank() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
  const { result } = renderHook(() => useQuestionBank(), { wrapper });
  /** Wait until the check for a newer bank has ended, whether it worked or not. */
  const checkToEnd = () =>
    waitFor(() => {
      const check = client.getQueryState(["question-bank", "latest"]);
      expect(check?.status).not.toBe("pending");
      expect(check?.fetchStatus).toBe("idle");
    });
  return { result, checkToEnd };
}

test("a first visit downloads the bank and stores it with its ETag", async () => {
  const fetchMock = stubFetch(async () => bankResponse("a"));
  const { result } = renderBank();

  expect(result.current).toEqual({ status: "loading" });
  await waitFor(() =>
    expect(result.current).toEqual({ status: "ready", bank: bank("a") }),
  );
  expect(fetchMock).toHaveBeenCalledExactlyOnceWith("/api/question-bank", {
    headers: {},
  });
  expect(await readStoredBank()).toEqual({ bank: bank("a"), etag: '"1-a"' });
});

test("the copy is ready during the check, then the new bank replaces it", async () => {
  await saveBank({ bank: bank("a"), etag: 'W/"1-a"' });
  let answer: (response: Response) => void = () => {};
  const fetchMock = stubFetch(
    () => new Promise<Response>((resolve) => (answer = resolve)),
  );
  const { result } = renderBank();

  await waitFor(() => expect(fetchMock).toHaveBeenCalled());
  expect(result.current).toEqual({ status: "ready", bank: bank("a") });
  expect(fetchMock).toHaveBeenCalledExactlyOnceWith("/api/question-bank", {
    headers: { "If-None-Match": 'W/"1-a"' },
  });

  answer(bankResponse("b"));
  await waitFor(() =>
    expect(result.current).toEqual({ status: "ready", bank: bank("b") }),
  );
  expect(await readStoredBank()).toEqual({ bank: bank("b"), etag: '"1-b"' });
});

test("a 304 keeps the copy", async () => {
  await saveBank({ bank: bank("a"), etag: '"1-a"' });
  stubFetch(async () => new Response(null, { status: 304 }));
  const { result, checkToEnd } = renderBank();

  await checkToEnd();
  expect(result.current).toEqual({ status: "ready", bank: bank("a") });
  expect(await readStoredBank()).toEqual({ bank: bank("a"), etag: '"1-a"' });
});

test("a copy in another format is ignored, and its ETag isn't sent", async () => {
  await saveBank({ bank: bank("a", 0), etag: '"0-a"' });
  const fetchMock = stubFetch(async () => bankResponse("a"));
  const { result } = renderBank();

  await waitFor(() =>
    expect(result.current).toEqual({ status: "ready", bank: bank("a") }),
  );
  expect(fetchMock).toHaveBeenCalledExactlyOnceWith("/api/question-bank", {
    headers: {},
  });
});

test("a download in another format is an error, and isn't stored", async () => {
  stubFetch(async () => bankResponse("a", 2));
  const { result } = renderBank();

  await waitFor(() => expect(result.current.status).toBe("error"));
  expect(await readStoredBank()).toBeNull();
});

test("a failed check keeps the copy", async () => {
  await saveBank({ bank: bank("a"), etag: '"1-a"' });
  stubFetch(async () => Response.json({}, { status: 503 }));
  const { result, checkToEnd } = renderBank();

  await checkToEnd();
  expect(result.current).toEqual({ status: "ready", bank: bank("a") });
});

test("without a copy, a failure is an error, and retry recovers", async () => {
  const fetchMock = stubFetch(async () => Response.json({}, { status: 503 }));
  const { result } = renderBank();
  await waitFor(() => expect(result.current.status).toBe("error"));

  fetchMock.mockImplementation(async () => bankResponse("a"));
  act(() => {
    if (result.current.status === "error") {
      result.current.retry();
    }
  });
  await waitFor(() =>
    expect(result.current).toEqual({ status: "ready", bank: bank("a") }),
  );
});

test("the bank still loads when IndexedDB doesn't work", async () => {
  vi.stubGlobal("indexedDB", {
    open: () => {
      throw new Error("blocked");
    },
  });
  stubFetch(async () => bankResponse("a"));
  const { result } = renderBank();

  await waitFor(() =>
    expect(result.current).toEqual({ status: "ready", bank: bank("a") }),
  );
});
