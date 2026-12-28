export const base = (import.meta.env.VITE_API_BASE_URL || "/api/v1").replace(
  /\/$/,
  "",
);
export class ApiError extends Error {
  constructor(
    public status: number,
    public requestId?: string,
  ) {
    super("Request failed");
  }
}
export async function check(kind: "health" | "ready", signal: AbortSignal) {
  const path = kind === "health" ? "/health/" : "/health/ready/";
  const response = await fetch(base + path, {
    credentials: "same-origin",
    signal: AbortSignal.any([signal, AbortSignal.timeout(8000)]),
  });
  const body = await response.json();
  if (!response.ok || body?.status !== (kind === "health" ? "ok" : "ready"))
    throw new ApiError(response.status, body?.error?.request_id);
  return new Date().toLocaleTimeString();
}
