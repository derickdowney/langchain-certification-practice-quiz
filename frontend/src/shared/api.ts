/** The API answered with a non-2xx status. */
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, path: string) {
    super(`GET /api${path} failed with status ${status}`);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`/api${path}`);
  if (!response.ok) {
    throw new ApiError(response.status, path);
  }
  return (await response.json()) as T;
}

/**
 * Like `apiGet`, for a caller that may already have a copy. Gives `null` when the copy with this
 * `etag` is still current (304).
 */
export async function apiGetIfChanged<T>(
  path: string,
  etag: string | null,
): Promise<{ data: T; etag: string | null } | null> {
  // When code sets this header itself, fetch returns the 304 instead of handling it.
  const response = await fetch(`/api${path}`, {
    headers: etag ? { "If-None-Match": etag } : {},
  });
  if (response.status === 304) {
    return null;
  }
  if (!response.ok) {
    throw new ApiError(response.status, path);
  }
  return {
    data: (await response.json()) as T,
    etag: response.headers.get("ETag"),
  };
}
