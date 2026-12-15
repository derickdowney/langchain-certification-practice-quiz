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
