import { useRef, useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Play, RefreshCw } from "lucide-react";
import { api, Failure, message, type Page } from "./api/session";

type Field = {
  type: "string" | "integer" | "boolean";
  title?: string;
  description?: string;
  enum?: (string | number)[];
  default?: string | number | boolean;
  minimum?: number;
  maximum?: number;
  maxLength?: number;
};
export type Playbook = {
  slug: string;
  name: string;
  description: string;
  enabled: boolean;
  risk_level: string;
  version: number;
  supports_os: string[];
  parameter_schema: {
    properties?: Record<string, Field>;
    required?: string[];
  };
};
type Target = {
  node_id: string;
  node_name: string;
  status: string;
  changed: number;
  failed: number;
  message?: string;
};
export type Job = {
  id: string;
  status: string;
  created_by: string;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  params: Record<string, unknown>;
  playbook: Pick<Playbook, "slug" | "name" | "version" | "risk_level">;
  targets: Target[];
};
type Line = {
  sequence: number;
  stream: string;
  content: string;
  truncated: boolean;
};
type Choice = {
  id: string;
  name: string;
  enabled?: boolean;
  host_key_status?: string;
  credential?: object | null;
};

const active = (status: string) =>
  ["queued", "running", "cancelling"].includes(status);
// Retrying cannot help once access is gone or the job no longer exists.
const lost = (e: unknown) =>
  e instanceof Failure && [401, 403, 404].includes(e.status);
const time = (value: string | null) =>
  value ? new Date(value).toLocaleString() : "—";

async function everything<T>(path: string) {
  const rows: T[] = [];
  for (let page = 1; ; page++) {
    const part = await api<Page<T>>(`${path}?page_size=100&page=${page}`);
    rows.push(...part.results);
    if (!part.next) return rows;
  }
}

export function JobStatus({ status }: { status: string }) {
  const color =
    status === "succeeded"
      ? "bg-teal-50 text-teal-800"
      : ["failed", "unreachable"].includes(status)
        ? "bg-red-50 text-red-800"
        : ["running", "cancelling"].includes(status)
          ? "bg-amber-50 text-amber-800"
          : "bg-slate-100 text-slate-600";
  return (
    <span
      className={
        "inline-flex rounded-full px-2.5 py-1 text-xs font-medium capitalize " +
        color
      }
    >
      {status}
    </span>
  );
}

function ParamField({
  name,
  field,
  required,
}: {
  name: string;
  field: Field;
  required: boolean;
}) {
  const label = field.title || name;
  const id = "param." + name;
  if (field.type === "boolean")
    return (
      <label className="flex items-center">
        <input
          className="w-auto"
          type="checkbox"
          name={id}
          defaultChecked={field.default === true}
        />
        {label}
      </label>
    );
  const initial = field.default === undefined ? "" : String(field.default);
  return (
    <label>
      {label}
      {!required && " (optional)"}
      {field.enum ? (
        <select name={id} required={required} defaultValue={initial}>
          <option value="">Choose…</option>
          {field.enum.map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      ) : field.type === "integer" ? (
        <input
          name={id}
          type="number"
          step={1}
          required={required}
          min={field.minimum}
          max={field.maximum}
          defaultValue={initial}
        />
      ) : (
        <input
          name={id}
          required={required}
          maxLength={field.maxLength ?? 128}
          pattern="[a-zA-Z0-9][a-zA-Z0-9_.\-]*"
          defaultValue={initial}
        />
      )}
      {field.description && (
        <span className="text-xs font-normal text-slate-500">
          {field.description}
        </span>
      )}
    </label>
  );
}

export function LaunchForm({
  book,
  done,
  close,
}: {
  book: Playbook;
  done: (id: string) => void;
  close: () => void;
}) {
  const cache = useQueryClient();
  const fields = Object.entries(book.parameter_schema.properties ?? {});
  const required = book.parameter_schema.required ?? [];
  const [nodes, setNodes] = useState<string[]>([]),
    [groups, setGroups] = useState<string[]>([]);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  // Reuse the key when an identical request is retried, so a lost response cannot launch twice.
  const attempt = useRef({ body: "", key: "" });
  const targets = useQuery({
    queryKey: ["fleet", "targets"],
    queryFn: async () => ({
      nodes: await everything<Choice>("/nodes/"),
      groups: await everything<Choice>("/node-groups/"),
    }),
  });
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const data = new FormData(e.currentTarget);
    const params: Record<string, unknown> = {};
    for (const [name, field] of fields) {
      const value = data.get("param." + name);
      if (field.type === "boolean") params[name] = value !== null;
      else if (value)
        params[name] = field.type === "integer" ? Number(value) : value;
    }
    const body = {
      playbook: book.slug,
      params,
      targets: {
        ...(nodes.length && { node_ids: nodes }),
        ...(groups.length && { group_ids: groups }),
      },
    };
    const text = JSON.stringify(body);
    if (attempt.current.body !== text)
      attempt.current = { body: text, key: crypto.randomUUID() };
    setBusy(true);
    setError("");
    try {
      const job = await api<Job>("/jobs/", "POST", body, attempt.current.key);
      await cache.invalidateQueries({ queryKey: ["jobs"] });
      done(job.id);
    } catch (e) {
      setError(message(e));
      setBusy(false);
    }
  }
  function picker(
    legend: string,
    items: Choice[],
    chosen: string[],
    choose: (ids: string[]) => void,
  ) {
    return (
      <fieldset className="min-w-0">
        <legend className="text-sm font-medium mb-2">{legend}</legend>
        <div className="grid gap-2 max-h-60 overflow-y-auto wrap-anywhere">
          {items.map((item) => {
            const blocked =
              item.enabled === undefined
                ? ""
                : !item.enabled
                  ? "Disabled"
                  : item.host_key_status !== "verified"
                    ? "Host key not verified"
                    : !item.credential
                      ? "No automation key"
                      : "";
            return (
              <label key={item.id} className="flex items-center font-normal">
                <input
                  type="checkbox"
                  className="w-auto"
                  disabled={!!blocked}
                  checked={chosen.includes(item.id)}
                  onChange={(e) =>
                    choose(
                      e.target.checked
                        ? [...chosen, item.id]
                        : chosen.filter((id) => id !== item.id),
                    )
                  }
                />
                {item.name}
                {blocked && <span className="text-slate-500">· {blocked}</span>}
              </label>
            );
          })}
          {!items.length && <p className="text-sm text-slate-500">None yet.</p>}
        </div>
      </fieldset>
    );
  }
  return (
    <form
      onSubmit={(e) => void submit(e)}
      className="panel mx-auto w-full max-w-2xl grid gap-5"
    >
      <h1>Run {book.name}</h1>
      <p>{book.description}</p>
      <p className="text-sm text-slate-600">
        Version {book.version} · Risk {book.risk_level} ·{" "}
        {book.supports_os.join(", ")}
      </p>
      {targets.isLoading && <p>Loading servers…</p>}
      {targets.isError && <p role="alert">{message(targets.error)}</p>}
      {targets.data && (
        <div className="grid sm:grid-cols-2 gap-5">
          {picker("Servers", targets.data.nodes, nodes, setNodes)}
          {picker("Groups", targets.data.groups, groups, setGroups)}
        </div>
      )}
      {!!groups.length && (
        <p className="text-sm text-slate-600">
          Groups include their enabled servers at the time you run the job.
        </p>
      )}
      {fields.map(([name, field]) => (
        <ParamField
          key={name}
          name={name}
          field={field}
          required={required.includes(name)}
        />
      ))}
      {error && <p role="alert">{error}</p>}
      <div className="flex gap-3">
        <button
          className="primary"
          disabled={busy || !(nodes.length + groups.length)}
        >
          <Play size={16} />
          {busy ? "Starting…" : "Run playbook"}
        </button>
        <button type="button" className="secondary" onClick={close}>
          Cancel
        </button>
      </div>
    </form>
  );
}

export function Playbooks({ permissions }: { permissions: string[] }) {
  const can = (grant: string) => permissions.includes(grant);
  const cache = useQueryClient();
  const navigate = useNavigate();
  const [chosen, choose] = useState<Playbook>();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [notice, setNotice] = useState("");
  const books = useQuery({
    queryKey: ["playbooks"],
    queryFn: () => everything<Playbook>("/playbooks/"),
  });
  async function run(work: () => Promise<string>) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      setNotice(await work());
      await cache.invalidateQueries({ queryKey: ["playbooks"] });
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  if (chosen)
    return (
      <LaunchForm
        book={chosen}
        close={() => choose(undefined)}
        done={(id) => navigate("/jobs?id=" + id)}
      />
    );
  return (
    <div className="grid gap-6">
      <div className="flex justify-between items-center gap-2 flex-wrap">
        <h1>Playbooks</h1>
        {can("playbook:manage") && (
          <button
            className="secondary"
            disabled={busy}
            onClick={() =>
              void run(async () => {
                const n = await api<Record<string, number>>(
                  "/playbooks/sync/",
                  "POST",
                );
                return `${n.added} added, ${n.updated} updated, ${n.disabled} disabled.`;
              })
            }
          >
            <RefreshCw size={16} />
            Sync catalog
          </button>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      <p role="status" className="text-sm text-slate-600 empty:hidden">
        {notice}
      </p>
      {books.isLoading && <p>Loading playbooks…</p>}
      {books.isError && <p role="alert">{message(books.error)}</p>}
      {books.data?.length === 0 && (
        <p className="panel text-slate-500 text-center">
          {can("playbook:manage")
            ? "No playbooks yet. Sync the catalog to add them."
            : "No playbooks yet. An Admin needs to sync the catalog."}
        </p>
      )}
      {books.data?.map((book) => {
        const gated = ["high", "critical"].includes(book.risk_level);
        return (
          <section
            key={book.slug}
            aria-label={book.name}
            className="panel min-w-0 flex flex-wrap items-center gap-4"
          >
            <div className="flex-1 min-w-48 wrap-anywhere">
              <h2>{book.name}</h2>
              <p>{book.description}</p>
              <p className="text-sm text-slate-600 mt-1">
                Version {book.version} · Risk {book.risk_level} ·{" "}
                {book.enabled ? "Enabled" : "Disabled"}
                {gated && " · Needs approval, not available yet"}
              </p>
            </div>
            {can("playbook:manage") && (
              <button
                className="secondary"
                disabled={busy}
                aria-label={(book.enabled ? "Disable " : "Enable ") + book.name}
                onClick={() =>
                  void run(async () => {
                    await api(`/playbooks/${book.slug}/`, "PATCH", {
                      enabled: !book.enabled,
                    });
                    return `${book.name} ${book.enabled ? "disabled" : "enabled"}.`;
                  })
                }
              >
                {book.enabled ? "Disable" : "Enable"}
              </button>
            )}
            {can("job:create") && can("node:execute") && (
              <button
                className="primary"
                aria-label={"Run " + book.name}
                disabled={!book.enabled || gated}
                onClick={() => choose(book)}
              >
                <Play size={16} />
                Run
              </button>
            )}
          </section>
        );
      })}
    </div>
  );
}

export function JobDetail({
  id,
  canCancel,
  back,
}: {
  id: string;
  canCancel: boolean;
  back: () => void;
}) {
  const cache = useQueryClient();
  const queryKey = ["jobs", "detail", id];
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const query = useQuery({
    queryKey,
    // Read status first: a final status means every log line is already stored.
    queryFn: async () => {
      const job = await api<Job>(`/jobs/${id}/`);
      const lines = [
        ...(cache.getQueryData<{ lines: Line[] }>(queryKey)?.lines ?? []),
      ];
      for (;;) {
        // Re-read the last line because the size cap can mark it truncated later.
        const after = Math.max((lines.pop()?.sequence ?? 1) - 1, 0);
        const part = await api<Page<Line>>(
          `/jobs/${id}/logs/?page_size=100&after_sequence=${after}`,
        );
        lines.push(...part.results);
        if (!part.next) return { job, lines };
      }
    },
    retry: (n, e) => !lost(e) && n < 2,
    refetchInterval: (q) =>
      lost(q.state.error) || (q.state.data && !active(q.state.data.job.status))
        ? false
        : 2000,
  });
  async function cancel() {
    setBusy(true);
    setError("");
    try {
      await api(`/jobs/${id}/cancel/`, "POST");
    } catch (e) {
      setError(message(e));
    } finally {
      await cache.invalidateQueries({ queryKey: ["jobs"] });
      setBusy(false);
    }
  }
  const denied = lost(query.error);
  const job = denied ? undefined : query.data?.job;
  const lines = query.data?.lines ?? [];
  return (
    <div className="grid gap-5 wrap-anywhere">
      <button
        className="auth-link justify-self-start flex items-center gap-2"
        onClick={back}
      >
        <ArrowLeft size={16} />
        All jobs
      </button>
      {query.isError && <p role="alert">{message(query.error)}</p>}
      {error && <p role="alert">{error}</p>}
      {query.isLoading && <p>Loading job…</p>}
      {job && (
        <>
          <div className="flex flex-wrap gap-3 items-center">
            <h1>{job.playbook.name}</h1>
            <span role="status">
              <JobStatus status={job.status} />
            </span>
            {canCancel && ["queued", "running"].includes(job.status) && (
              <button
                className="secondary ml-auto"
                disabled={busy}
                onClick={() => void cancel()}
              >
                Cancel job
              </button>
            )}
          </div>
          <p className="text-sm text-slate-600">
            Version {job.playbook.version} · Started by {job.created_by} ·
            Queued {time(job.created_at)} · Started {time(job.started_at)} ·
            Finished {time(job.finished_at)}
          </p>
          {Object.keys(job.params).length > 0 && (
            <p className="text-sm">
              Parameters:{" "}
              {Object.entries(job.params)
                .map(([k, v]) => `${k} = ${String(v)}`)
                .join(", ")}
            </p>
          )}
          <section className="panel min-w-0 overflow-x-auto">
            <h2>Servers</h2>
            <table className="w-full wrap-normal">
              <thead>
                <tr>
                  <th>Server</th>
                  <th>Status</th>
                  <th>Changed</th>
                  <th>Failed</th>
                </tr>
              </thead>
              <tbody>
                {job.targets.map((t) => (
                  <tr key={t.node_id}>
                    <td>
                      {t.node_name}
                      {t.message && (
                        <small className="block text-slate-500">
                          {t.message.replaceAll("_", " ")}
                        </small>
                      )}
                    </td>
                    <td>
                      <JobStatus status={t.status} />
                    </td>
                    <td>{t.changed}</td>
                    <td>{t.failed}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <section className="panel min-w-0">
            <h2 id="job-log">Log</h2>
            <pre
              tabIndex={0}
              aria-labelledby="job-log"
              className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-900 text-slate-100 p-4 text-sm"
            >
              {lines.map((l) => l.content).join("\n") || "No output yet."}
            </pre>
            {lines.at(-1)?.truncated && (
              <p className="text-sm text-amber-800 mt-2">
                Log reached its size limit. Later output was not saved.
              </p>
            )}
          </section>
        </>
      )}
    </div>
  );
}

export function Jobs({ permissions }: { permissions: string[] }) {
  const [params, setParams] = useSearchParams();
  const id = params.get("id");
  const [status, setStatus] = useState(""),
    [page, setPage] = useState(1);
  const jobs = useQuery({
    queryKey: ["jobs", "list", status, page],
    queryFn: () =>
      api<Page<Job>>(
        "/jobs/?" + new URLSearchParams({ status, page: String(page) }),
      ),
    enabled: !id,
    refetchInterval: (q) =>
      !lost(q.state.error) &&
      q.state.data?.results.some((job) => active(job.status))
        ? 5000
        : false,
  });
  if (id)
    return (
      <JobDetail
        key={id}
        id={id}
        canCancel={permissions.includes("job:cancel")}
        back={() => setParams({})}
      />
    );
  return (
    <div className="grid gap-6">
      <div className="flex justify-between items-center gap-3 flex-wrap">
        <h1>Jobs</h1>
        <select
          className="w-auto"
          aria-label="Status"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All statuses</option>
          {[
            "queued",
            "running",
            "cancelling",
            "succeeded",
            "failed",
            "cancelled",
          ].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </div>
      {jobs.isError && <p role="alert">{message(jobs.error)}</p>}
      <section className="panel min-w-0 grid gap-4">
        {jobs.isLoading && <p>Loading jobs…</p>}
        {jobs.data?.count === 0 && (
          <p className="text-slate-500 py-6 text-center">
            {status ? "No matching jobs." : "No jobs have run yet."}
          </p>
        )}
        {jobs.data?.results.map((job) => (
          <button
            key={job.id}
            className="w-full text-left flex items-center flex-wrap gap-3 border-t first:border-0 border-slate-200 pt-4 first:pt-0 hover:text-teal-800"
            onClick={() => setParams({ id: job.id })}
          >
            <span className="flex-1 min-w-36 wrap-anywhere font-medium">
              {job.playbook.name}
              <small className="block text-slate-500">
                {job.targets.map((t) => t.node_name).join(", ")}
              </small>
            </span>
            <span className="text-sm">
              {job.created_by} · {time(job.created_at)}
            </span>
            <JobStatus status={job.status} />
          </button>
        ))}
        {jobs.data && (jobs.data.previous || jobs.data.next) && (
          <div className="flex items-center justify-between">
            <button
              className="secondary"
              disabled={!jobs.data.previous}
              onClick={() => setPage(page - 1)}
            >
              Previous
            </button>
            {page}
            <button
              className="secondary"
              disabled={!jobs.data.next}
              onClick={() => setPage(page + 1)}
            >
              Next
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
