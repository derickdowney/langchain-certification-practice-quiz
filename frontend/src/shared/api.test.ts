import { expect, test, vi } from "vitest";
import { apiGet, apiGetIfChanged, ApiError } from "@/shared/api";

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

test("sends the ETag of the caller's copy, and gives the data with its new ETag", async () => {
  const fetchMock = vi.fn(async () =>
    Response.json({ version: "new" }, { headers: { ETag: 'W/"1-new"' } }),
  );
  vi.stubGlobal("fetch", fetchMock);

  await expect(apiGetIfChanged("/bank", '"1-old"')).resolves.toEqual({
    data: { version: "new" },
    etag: 'W/"1-new"',
  });
  expect(fetchMock).toHaveBeenCalledWith("/api/bank", {
    headers: { "If-None-Match": '"1-old"' },
  });
});

test("sends no If-None-Match without an ETag", async () => {
  const fetchMock = vi.fn(async () => Response.json({}));
  vi.stubGlobal("fetch", fetchMock);

  await expect(apiGetIfChanged("/bank", null)).resolves.toEqual({
    data: {},
    etag: null,
  });
  expect(fetchMock).toHaveBeenCalledWith("/api/bank", { headers: {} });
});

test("gives null when the copy is still current", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(null, { status: 304 })),
  );

  await expect(apiGetIfChanged("/bank", '"1-old"')).resolves.toBeNull();
});

test("throws an ApiError when asking for changes fails", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => Response.json({}, { status: 503 })),
  );

  const error = await apiGetIfChanged("/bank", null).catch((e: unknown) => e);
  expect(error).toBeInstanceOf(ApiError);
  expect(error).toMatchObject({ status: 503 });
});
