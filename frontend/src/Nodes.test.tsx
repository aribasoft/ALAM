import { afterEach, it, expect, vi } from "vitest";
import {
  cleanup,
  render,
  fireEvent,
  screen,
  waitFor,
} from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Health, NodeForm, Readings } from "./Nodes";
import { api } from "./api/session";
vi.mock("./api/session", async (importOriginal) => ({
  ...(await importOriginal<typeof import("./api/session")>()),
  api: vi.fn(),
}));
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});
function setup() {
  const done = vi.fn();
  render(
    <QueryClientProvider client={new QueryClient()}>
      <NodeForm groups={[]} can={() => true} done={done} close={vi.fn()} />
    </QueryClientProvider>,
  );
  return done;
}
it("focuses the name and rejects invalid ports and users", () => {
  setup();
  expect(document.activeElement).toBe(screen.getByLabelText("Server name"));
  for (const [name, value] of [
    ["SSH port", "65536"],
    ["SSH user", "root=bad"],
    ["Server name", "x y"],
  ]) {
    const field = screen.getByLabelText(name) as HTMLInputElement;
    fireEvent.change(field, { target: { value } });
    expect(field.checkValidity()).toBe(false);
  }
});
it("clears the write-only key and never renders key contents", async () => {
  const done = setup();
  vi.mocked(api).mockResolvedValueOnce({ id: "node" });
  const key = "-----BEGIN OPENSSH PRIVATE KEY-----\nfixture-sensitive";
  const file = new File([key], "key");
  Object.defineProperty(file, "text", { value: async () => key });
  const input = screen.getByLabelText(/Automation key/) as HTMLInputElement;
  fireEvent.change(input, { target: { files: [file] } });
  fireEvent.submit(input.form!);
  await waitFor(() => expect(done).toHaveBeenCalledWith("node"));
  expect(api).toHaveBeenCalledWith(
    "/nodes/",
    "POST",
    expect.objectContaining({
      credential: expect.objectContaining({ private_key: key }),
    }),
  );
  expect(input.value).toBe("");
  expect(document.body.innerHTML).not.toContain("fixture-sensitive");
});
it("separates disabled health, measured zero, missing and stale", () => {
  render(
    <>
      <Health host={{ enabled: false, status: "unknown" }} />
      <Readings
        failed
        sample={{
          os: "Linux",
          uptime_seconds: 0,
          cpu_percent: 0,
          collected_at: new Date().toISOString(),
        }}
      />
    </>,
  );
  expect(screen.getByText("unknown · Disabled")).toBeTruthy();
  expect(screen.getByText("0%")).toBeTruthy();
  expect(screen.getAllByText("—")).toHaveLength(2);
  expect(screen.getByText(/Stale/)).toBeTruthy();
});
