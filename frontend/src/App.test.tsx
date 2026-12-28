import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import { restore } from "./api/session";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function mount(path = "/status") {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
function mock(role = "Viewer", active = false) {
  const user = {
    id: "1",
    username: "demo",
    role,
    permissions: role === "Admin" ? ["audit:read", "user:read"] : [],
  };
  let ready = false;
  const fetch = vi.fn(async (url: string, init: RequestInit) => {
    void init;
    if (url.endsWith("/health/")) return Response.json({ status: "ok" });
    if (url.endsWith("/ready/")) {
      if (ready) return Response.json({ status: "ready" });
      ready = true;
      return Response.json(
        { error: { request_id: "sample-id" } },
        { status: 503 },
      );
    }
    if (url.endsWith("/csrf/")) return Response.json({ csrf_token: "csrf" });
    if (url.endsWith("/refresh/"))
      return active
        ? Response.json({ access: "renewed" })
        : Response.json({}, { status: 401 });
    if (url.endsWith("/me/")) return Response.json(user);
    if (url.endsWith("/token/"))
      return Response.json({ access: "access", user });
    if (url.endsWith("/logout/")) return new Response(null, { status: 204 });
    return Response.json({ count: 0, results: [], next: null, previous: null });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}
it("shows readiness failure and recovers on retry", async () => {
  mock();
  await restore();
  mount();
  await screen.findByText("Request sample-id");
  fireEvent.click(screen.getByText("Check again"));
  await screen.findByText("All checks passed");
});
it("redirects signed-out users and protects admin routes", async () => {
  const fetch = mock();
  await restore();
  mount("/users");
  await screen.findByText("Sign in to ALAM");
  expect(screen.getByRole("img", { name: "ALAM" })).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Username"), {
    target: { value: "demo" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "fixture" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  await screen.findByText("Viewer account");
  expect(screen.queryByText("Users")).toBeNull();
  const call = fetch.mock.calls.find(([url]) => url.endsWith("/token/"));
  expect((call?.[1].headers as Headers).get("X-CSRFToken")).toBe("csrf");
  expect(localStorage.length + sessionStorage.length).toBe(0);
  fireEvent.click(screen.getByText("Sign out"));
  await screen.findByText("Sign in to ALAM");
  expect(screen.getByRole("img", { name: "ALAM" })).toBeTruthy();
});
it("denies direct access for Viewer", async () => {
  const fetch = mock("Viewer", true);
  await restore();
  mount("/audit");
  await screen.findByText("Access denied.");
  expect(fetch.mock.calls.some(([url]) => url.includes("audit-events"))).toBe(
    false,
  );
});
it("restores the administrator and loads the authorized audit page", async () => {
  const fetch = mock("Admin", true);
  await restore();
  mount("/audit");
  await screen.findByText("No events yet.");
  expect(screen.getByText("Users")).toBeTruthy();
  const call = fetch.mock.calls.find(([url]) => url.includes("audit-events"));
  expect((call?.[1].headers as Headers).get("Authorization")).toBe(
    "Bearer renewed",
  );
});

it("opens registration on first use, checks confirmation and returns to login", async () => {
  const fetch = mock();
  fetch.mockImplementation(async (path, options) => {
    if (path.endsWith("/refresh/")) return Response.json({}, { status: 401 });
    if (path.endsWith("/register/"))
      return options?.method === "POST"
        ? Response.json({ role: "Admin" }, { status: 201 })
        : Response.json({ open: true, code_issued: true });
    return Response.json({ csrf_token: "test" });
  });
  await restore();
  mount("/");
  await screen.findByText("Register the first Admin");
  const fill = (label: string, value: string) =>
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  fill("Username", "owner");
  fill("Registration code", "fixture");
  fill("Email address", "owner@example.invalid");
  fill("Password", "temporary-fixture");
  fill("Confirm password", "different-fixture");
  fireEvent.click(screen.getByRole("button", { name: "Register Admin" }));
  await screen.findByText("Passwords do not match.");
  fill("Confirm password", "temporary-fixture");
  fireEvent.click(screen.getByRole("button", { name: "Register Admin" }));
  await screen.findByText(/Admin account created/);
  expect(screen.queryByText("Register the first Admin")).toBeNull();
  const data = fetch.mock.calls.find(
    ([path, opt]) => path.endsWith("/register/") && opt?.method === "POST",
  );
  expect(Object.keys(JSON.parse(String(data?.[1].body))).sort()).toEqual([
    "code",
    "email",
    "password",
    "username",
  ]);
});
it("offers reset without exposing whether a user exists", async () => {
  const fetch = mock();
  await restore();
  mount("/login");
  fireEvent.click(await screen.findByText("Forgot password?"));
  fireEvent.change(screen.getByLabelText("Email address"), {
    target: { value: "demo@example.invalid" },
  });
  fetch
    .mockResolvedValueOnce(Response.json({ csrf_token: "csrf" }))
    .mockResolvedValueOnce(new Response(null, { status: 202 }));
  fireEvent.click(screen.getByText("Send reset link"));
  await screen.findByText("Check your email");
});
it("handles missing reset information without accepting passwords", async () => {
  mock();
  await restore();
  mount("/reset-password");
  await screen.findByText("Reset link missing");
  expect(document.querySelector("input")).toBeNull();
});
