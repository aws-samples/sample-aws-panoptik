/** Base API fetch wrapper with error handling and auth. */

const BASE_URL = "/api";

/** Access token getter — set by AuthProvider. */
let _getAccessToken: (() => string | null) | null = null;

export function setAccessTokenGetter(getter: () => string | null): void {
  _getAccessToken = getter;
}

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function apiFetch<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const url = `${BASE_URL}${path}`;

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options?.headers as Record<string, string>),
  };

  // Attach auth token if available
  const token = _getAccessToken?.();
  if (token && token !== "dev-token") {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    throw new ApiError(401, "Authentication required");
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `API error: ${response.status} ${response.statusText}`,
    );
  }

  return response.json() as Promise<T>;
}

export async function apiFetchBlob(
  path: string,
  options?: RequestInit,
): Promise<Blob> {
  const url = `${BASE_URL}${path}`;

  const headers: Record<string, string> = {
    ...(options?.headers as Record<string, string>),
  };

  const token = _getAccessToken?.();
  if (token && token !== "dev-token") {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    throw new ApiError(401, "Authentication required");
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      `API error: ${response.status} ${response.statusText}`,
    );
  }

  return response.blob();
}
