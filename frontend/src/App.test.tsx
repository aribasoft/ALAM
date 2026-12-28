import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function mount() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
it("shows readiness failure and recovers on retry", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(Response.json({ status: "ok" }))
    .mockResolvedValueOnce(
      Response.json({ error: { request_id: "sample-id" } }, { status: 503 }),
    )
    .mockResolvedValueOnce(Response.json({ status: "ok" }))
    .mockResolvedValueOnce(Response.json({ status: "ready" }));
  vi.stubGlobal("fetch", fetch);
  mount();
  await screen.findByText("Request sample-id");
  fireEvent.click(screen.getByText("Check again"));
  await screen.findByText("All checks passed");
  expect(fetch).toHaveBeenCalledTimes(4);
});
it("never collects credentials in the placeholder", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error()));
  mount();
  await screen.findByText("Check failed");
  fireEvent.click(screen.getByText("Sign in"));
  await screen.findByText(/Sign-in is unavailable/);
  expect(document.querySelector("input")).toBeNull();
});
