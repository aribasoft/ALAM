import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import type { ReactNode } from "react";
import {
  JobDetail,
  JobStatus,
  LaunchForm,
  Playbooks,
  type Playbook,
} from "./Jobs";
import { api, Failure } from "./api/session";
vi.mock("./api/session", async (importOriginal) => ({
  ...(await importOriginal<typeof import("./api/session")>()),
  api: vi.fn(),
}));
beforeEach(() => {
  vi.mocked(api).mockReset();
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});
const show = (ui: ReactNode) =>
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
const pageOf = (results: unknown[]) => ({
  count: results.length,
  results,
  next: null,
  previous: null,
});
const book: Playbook = {
  slug: "demo",
  name: "Demo",
  description: "Example",
  enabled: true,
  risk_level: "low",
  version: 2,
  supports_os: ["debian"],
  parameter_schema: {
    properties: {
      version: { type: "string", maxLength: 8 },
      port: { type: "integer", minimum: 1, maximum: 10 },
      force: { type: "boolean" },
      mode: { type: "string", enum: ["fast", "safe"] },
    },
    required: ["version"],
  },
};
const ready = {
  id: "n1",
  name: "web-1",
  enabled: true,
  host_key_status: "verified",
  credential: { fingerprint: "x" },
};
const job = (status: string) => ({
  id: "j1",
  status,
  created_by: "admin",
  created_at: "2026-12-28T10:00:00Z",
  started_at: null,
  finished_at: null,
  params: {},
  playbook: { slug: "demo", name: "Demo", version: 2, risk_level: "low" },
  targets: [
    { node_id: "n1", node_name: "web-1", status, changed: 0, failed: 0 },
  ],
});
const line = (sequence: number, content: string) => ({
  sequence,
  content,
  stream: "event",
  truncated: false,
});

function launchApi(post: () => Promise<unknown>) {
  vi.mocked(api).mockImplementation((path, method) =>
    method === "POST"
      ? post()
      : Promise.resolve(
          pageOf(
            path.startsWith("/nodes/")
              ? [ready, { ...ready, id: "n2", name: "db-1", enabled: false }]
              : [{ id: "g1", name: "web" }],
          ),
        ),
  );
}
const launches = () =>
  vi.mocked(api).mock.calls.filter(([, method]) => method === "POST");

it("builds the form from the schema and submits typed values", async () => {
  const done = vi.fn();
  launchApi(() => Promise.resolve(job("queued")));
  show(<LaunchForm book={book} done={done} close={vi.fn()} />);
  const run = screen.getByRole("button", { name: "Run playbook" });
  const server = await screen.findByLabelText("web-1");
  expect(run).toHaveProperty("disabled", true);
  expect(screen.getByLabelText(/db-1/)).toHaveProperty("disabled", true);
  fireEvent.click(server);
  const version = screen.getByLabelText("version") as HTMLInputElement;
  expect(version.checkValidity()).toBe(false);
  fireEvent.change(version, { target: { value: "1; id" } });
  expect(version.checkValidity()).toBe(false);
  fireEvent.change(version, { target: { value: "1.2" } });
  expect(version.checkValidity()).toBe(true);
  const port = screen.getByLabelText(/^port/) as HTMLInputElement;
  fireEvent.change(port, { target: { value: "11" } });
  expect(port.checkValidity()).toBe(false);
  fireEvent.change(port, { target: { value: "8" } });
  fireEvent.click(screen.getByLabelText("force"));
  fireEvent.click(run);
  await waitFor(() => expect(done).toHaveBeenCalledWith("j1"));
  expect(launches()[0][2]).toEqual({
    playbook: "demo",
    params: { version: "1.2", port: 8, force: true },
    targets: { node_ids: ["n1"] },
  });
});

it("reuses the idempotency key only for an identical retry", async () => {
  launchApi(() => Promise.reject(new TypeError("network")));
  show(<LaunchForm book={book} done={vi.fn()} close={vi.fn()} />);
  fireEvent.click(await screen.findByLabelText("web-1"));
  const version = screen.getByLabelText("version");
  fireEvent.change(version, { target: { value: "1" } });
  const run = screen.getByRole("button", { name: "Run playbook" });
  for (let n = 1; n <= 3; n++) {
    if (n === 3) fireEvent.change(version, { target: { value: "2" } });
    fireEvent.submit(run.closest("form")!);
    await waitFor(() => expect(launches()).toHaveLength(n));
    await waitFor(() => expect(run).toHaveProperty("disabled", false));
  }
  const keys = launches().map((call) => call[3]);
  expect(keys[0]).toBeTruthy();
  expect(keys[1]).toBe(keys[0]);
  expect(keys[2]).not.toBe(keys[0]);
});

it("limits playbook actions by grant, state and risk", async () => {
  vi.mocked(api).mockResolvedValue(
    pageOf([
      book,
      { ...book, slug: "off", name: "Off", enabled: false },
      { ...book, slug: "risky", name: "Risky", risk_level: "high" },
    ]),
  );
  show(<Playbooks permissions={["playbook:read"]} />);
  await screen.findByText("Demo");
  expect(screen.queryByRole("button")).toBeNull();
  cleanup();
  show(
    <Playbooks permissions={["playbook:read", "job:create", "node:execute"]} />,
  );
  const enabled = async (name: string) =>
    !((await screen.findByRole("button", { name })) as HTMLButtonElement)
      .disabled;
  expect(await enabled("Run Demo")).toBe(true);
  expect(await enabled("Run Off")).toBe(false);
  expect(await enabled("Run Risky")).toBe(false);
  expect(screen.queryByText("Sync catalog")).toBeNull();
});

it("colors each status", () => {
  for (const [status, color] of [
    ["succeeded", "teal"],
    ["failed", "red"],
    ["unreachable", "red"],
    ["running", "amber"],
    ["queued", "slate"],
    ["cancelled", "slate"],
  ]) {
    render(<JobStatus status={status} />);
    expect(screen.getByText(status).className).toContain("text-" + color);
  }
});

it("renders hostile log output as text", async () => {
  // SEC-T13
  const hostile = '<img src=x onerror="alert(1)"><script>alert(2)</script>';
  vi.mocked(api).mockImplementation((path) =>
    Promise.resolve(
      path.includes("/logs/") ? pageOf([line(1, hostile)]) : job("succeeded"),
    ),
  );
  const { container } = show(<JobDetail id="j1" canCancel back={vi.fn()} />);
  await screen.findByText(hostile);
  expect(container.querySelector("img, script")).toBeNull();
  expect(screen.queryByText("Cancel job")).toBeNull();
});

it("polls new lines and stops when the job finishes", async () => {
  vi.useFakeTimers();
  let status = "running";
  vi.mocked(api).mockImplementation((path) => {
    if (!path.includes("/logs/")) return Promise.resolve(job(status));
    const after = Number(path.split("after_sequence=")[1]);
    const rows = [line(1, "queued"), line(2, "running")];
    if (status === "succeeded") rows.push(line(3, "all done"));
    return Promise.resolve(pageOf(rows.filter((r) => r.sequence > after)));
  });
  const { container } = show(<JobDetail id="j1" canCancel back={vi.fn()} />);
  const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
  const log = () => container.querySelector("pre")?.textContent;
  await wait(100);
  expect(log()).toBe("queued\nrunning");
  expect(screen.getByText("Cancel job")).toBeTruthy();
  status = "succeeded";
  await wait(2100);
  expect(log()).toBe("queued\nrunning\nall done");
  const calls = vi.mocked(api).mock.calls.length;
  await wait(20000);
  expect(vi.mocked(api).mock.calls).toHaveLength(calls);
});

it("stops polling and hides the job when access is lost", async () => {
  vi.useFakeTimers();
  let allowed = true;
  vi.mocked(api).mockImplementation((path) =>
    !allowed
      ? Promise.reject(new Failure(403, "Access denied."))
      : Promise.resolve(
          path.includes("/logs/") ? pageOf([line(1, "a")]) : job("running"),
        ),
  );
  show(<JobDetail id="j1" canCancel back={vi.fn()} />);
  const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
  await wait(100);
  allowed = false;
  await wait(2100);
  expect(screen.getByRole("alert").textContent).toBe("Access denied.");
  expect(screen.queryByText("web-1")).toBeNull();
  const calls = vi.mocked(api).mock.calls.length;
  await wait(20000);
  expect(vi.mocked(api).mock.calls).toHaveLength(calls);
});
