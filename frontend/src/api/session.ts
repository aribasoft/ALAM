import { base } from "./client";
import { useSyncExternalStore } from "react";
export type User = {
  id: string;
  username: string;
  role: string;
  permissions: string[];
  is_active: boolean;
  email: string | null;
  mfa_enabled: boolean;
  mfa_required: boolean;
  must_change_password: boolean;
};
export type Role = { id: string; name: string };
export type Audit = {
  id: number;
  action: string;
  actor: string;
  target_id: string;
  created_at: string;
  ip_address: string;
};
export type Page<T> = {
  count: number;
  results: T[];
  next: string | null;
  previous: string | null;
};

export class Failure extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}
export const message = (e: unknown) =>
  e instanceof Failure ? e.message : "Could not reach ALAM. Try again.";
async function send<T>(
  path: string,
  method = "GET",
  body?: unknown,
  token?: string,
  csrf?: string,
  key?: string,
): Promise<T> {
  const headers = new Headers({ Accept: "application/json" });
  if (key) headers.set("Idempotency-Key", key);
  if (token) headers.set("Authorization", "Bearer " + token);
  if (csrf) headers.set("X-CSRFToken", csrf);
  if (body) headers.set("Content-Type", "application/json");
  const response = await fetch(base + path, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
    credentials: "same-origin",
    signal: AbortSignal.timeout(15000),
  });
  if (
    response.status === 204 ||
    (response.status === 202 && path === "/auth/forgot-password/")
  )
    return undefined as T;
  const data = await response.json();
  if (!response.ok) {
    const msg =
      response.status === 429
        ? "Too many attempts. Try again in " +
          (response.headers.get("Retry-After") || 60) +
          " seconds."
        : data.error?.details?.password?.[0] ||
          data.error?.details?.username?.[0] ||
          data.error?.details?.email?.[0] ||
          data.error?.message ||
          "Request failed.";
    throw new Failure(response.status, msg);
  }
  return data;
}
async function cookiePost<T>(path: string, body?: unknown, token?: string) {
  const { csrf_token } = await send<{ csrf_token: string }>("/auth/csrf/");
  return send<T>(path, "POST", body, token, csrf_token);
}
type Session = { access: string; user: User };
let current: Session | null | undefined;
const listeners = new Set<() => void>();
function subscribe(fn: () => void) {
  listeners.add(fn);
  return () => {
    listeners.delete(fn);
  };
}
export function useSession() {
  return useSyncExternalStore(subscribe, () => current);
}
function update(value: Session | null) {
  current = value;
  listeners.forEach((fn) => fn());
}
async function serialized<T>(fn: () => Promise<T>) {
  return navigator.locks ? navigator.locks.request("alam-auth", fn) : fn();
}
let pending: Promise<void> | undefined;
export function restore() {
  if (!pending) {
    const before = current;
    pending = serialized(async () => {
      if (before !== current) return;
      try {
        const { access } = await cookiePost<{ access: string }>(
          "/auth/token/refresh/",
        );
        const user = await send<User>("/auth/me/", "GET", undefined, access);
        if (current === before) update({ access, user });
      } catch {
        if (current === before) update(null);
      }
    }).finally(() => {
      pending = undefined;
    });
  }
  return pending;
}
export async function signIn(data: Record<string, string>) {
  await serialized(async () =>
    update(await cookiePost<Session>("/auth/token/", data)),
  );
}
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
  idempotencyKey?: string,
): Promise<T> {
  const session = current;
  if (!session) throw new Failure(401, "Sign in again.");
  const key =
    idempotencyKey ??
    (method === "POST" &&
    (path === "/nodes/" ||
      path === "/playbooks/sync/" ||
      /\/(test-connection|collect-info|cancel)\/$/.test(path))
      ? crypto.randomUUID()
      : undefined);
  const request = (access: string) =>
    path === "/auth/logout/"
      ? serialized(() => cookiePost<T>(path, undefined, access))
      : send<T>(path, method, body, access, undefined, key);
  try {
    return await request(session.access);
  } catch (e) {
    if (!(e instanceof Failure) || e.status !== 401) throw e;
    if (session === current) await restore();
    if (!current || current.user.id !== session.user.id) throw e;
    return request(current.access);
  }
}
export async function signOut() {
  await api("/auth/logout/", "POST");
  update(null);
}
export async function changePassword(data: Record<string, string>) {
  await api("/auth/change-password/", "POST", data);
  update(null);
}

export function registrationStatus() {
  return send<{ open: boolean; code_issued: boolean }>("/auth/register/");
}
export async function submitPublic(
  action: "register" | "forgot-password" | "reset-password",
  fields: Record<string, string>,
) {
  await serialized(() => cookiePost("/auth/" + action + "/", fields));
  if (action === "reset-password") update(null);
}
export async function updateProfile() {
  const session = current;
  const user = await api<User>("/auth/me/");
  if (session && current?.user.id === user.id) update({ ...current, user });
}
export async function disableMfa(fields: Record<string, string>) {
  await api("/auth/mfa/disable/", "POST", fields);
  update(null);
}

export async function changeEmail(data: Record<string, string>) {
  await api("/auth/change-email/", "POST", data);
  update(null);
}
