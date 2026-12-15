import { expect, test, vi } from "vitest";
import { apiGet, ApiError } from "@/shared/api";

test("fetches the path under /api and returns the parsed JSON", async () => {
  const fetchMock = vi.fn(async () => Response.json({ status: "ok" }));
  vi.stubGlobal("fetch", fetchMock);

  await expect(apiGet("/health")).resolves.toEqual({ status: "ok" });
  expect(fetchMock).toHaveBeenCalledWith("/api/health");
});

test("throws an ApiError with the status on a non-2xx response", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({}, { status: 503 })),
  );

  const error = await apiGet("/health").catch((e: unknown) => e);
  expect(error).toBeInstanceOf(ApiError);
  expect(error).toMatchObject({ status: 503 });
});
