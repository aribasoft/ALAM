import { useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Plus, Server, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { JobStatus, type Job } from "./Jobs";
import { api, Failure, message, type Page } from "./api/session";

type Group = { id: string; name: string };
type Host = Group & {
  hostname: string;
  ip_address: string;
  ssh_port: number;
  ssh_user: string;
  group_id?: string;
  tags: string[];
  enabled: boolean;
  status: string;
  host_key_status: string;
  os_family: string;
  credential?: { fingerprint: string };
  collection_status?: string;
};
type Summary = {
  total_nodes: number;
  online: number;
  offline: number;
  unreachable: number;
  jobs_by_status: Record<string, number>;
  recent_jobs: Job[];
};
type Snapshot = {
  os: string;
  collected_at: string;
  uptime_seconds: number;
  cpu_percent?: number;
  memory_percent?: number;
  disk_percent?: number;
  services?: string[];
};
type Candidate = {
  candidate_id: string;
  fingerprint: string;
  algorithm: string;
};
type Probe = {
  status: string;
  error?: string;
  checks?: Record<string, boolean>;
};
type Can = (grant: string) => boolean;

function useAction() {
  const cache = useQueryClient();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  async function run(work: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await work();
      await cache.invalidateQueries({ queryKey: ["fleet"] });
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return { busy, run, alert: error && <p role="alert">{error}</p> };
}
function KeyFile({ required = false }) {
  return (
    <label>
      Automation key {required ? "" : "(optional)"}
      <input
        name="key"
        type="file"
        required={required}
        className="file:font-medium file:text-teal-700 file:mr-3"
      />
      <span className="text-xs font-normal text-slate-500">
        Unencrypted Ed25519 private key in OpenSSH format, up to 16 KB.
      </span>
    </label>
  );
}
async function readKey(form: HTMLFormElement) {
  const field = form.elements.namedItem("key") as HTMLInputElement | null;
  const file = field?.files?.[0];
  if (!field || !file) return;
  field.value = "";
  if (file.size > 16384) throw new Failure(400, "Key file exceeds 16 KB.");
  const private_key = await file.text();
  if (!private_key.startsWith("-----BEGIN OPENSSH PRIVATE KEY-----"))
    throw new Failure(400, "Choose an OpenSSH private key.");
  return { type: "ssh_private_key", private_key };
}
const labelPattern = "[A-Za-z0-9][A-Za-z0-9._\\-]{0,99}";
export function NodeForm({
  host,
  groups,
  can,
  done,
  close,
}: {
  host?: Host;
  groups: Group[];
  can: Can;
  done: (id: string) => void;
  close: () => void;
}) {
  const action = useAction();
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    void action.run(async () => {
      const group = data.get("group_id");
      const fields = {
        name: data.get("name"),
        hostname: data.get("hostname"),
        ip_address: data.get("ip_address"),
        ssh_port: Number(data.get("ssh_port")),
        tags: String(data.get("tags"))
          .split(",")
          .map((x) => x.trim())
          .filter(Boolean),
        group_id: group || (host ? null : undefined),
      };
      const saved = host
        ? await api<Host>("/nodes/" + host.id + "/", "PATCH", {
            ...fields,
            enabled: data.has("enabled"),
          })
        : await api<Host>("/nodes/", "POST", {
            ...fields,
            ssh_user: data.get("ssh_user"),
            credential: await readKey(form),
          });
      done(saved.id);
    });
  }
  return (
    <form onSubmit={submit} className="panel mx-auto max-w-2xl grid gap-5">
      <h1>{host ? "Edit server" : "Add server"}</h1>
      <div className="grid gap-4 sm:grid-cols-2">
        <label>
          Server name
          <input
            required
            autoFocus
            name="name"
            defaultValue={host?.name}
            pattern={labelPattern}
            placeholder="web-01"
          />
        </label>
        <label>
          Hostname
          <input
            required
            name="hostname"
            defaultValue={host?.hostname}
            pattern="[A-Za-z0-9][A-Za-z0-9.\-]*"
            placeholder="web-01.example.com"
          />
        </label>
        <label>
          IP address
          <input
            required
            name="ip_address"
            defaultValue={host?.ip_address}
            pattern="[a-fA-F0-9:.]+"
            placeholder="192.0.2.10"
          />
        </label>
        <label>
          SSH port
          <input
            required
            name="ssh_port"
            type="number"
            min={1}
            max={65535}
            defaultValue={host?.ssh_port ?? 22}
          />
        </label>
        <label>
          SSH user
          <input
            required
            name="ssh_user"
            disabled={!!host}
            defaultValue={host?.ssh_user ?? "alam"}
            pattern="[a-z_][a-z0-9_\-]{0,31}"
          />
        </label>
        <label>
          Group
          <select name="group_id" defaultValue={host?.group_id ?? ""}>
            <option value="">Ungrouped</option>
            {groups.map((g) => (
              <option value={g.id} key={g.id}>
                {g.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label>
        Tags
        <input
          name="tags"
          defaultValue={host?.tags.join(", ")}
          placeholder="web, production"
        />
      </label>
      {host ? (
        <>
          <label className="flex items-center">
            <input
              className="w-auto"
              name="enabled"
              type="checkbox"
              defaultChecked={host.enabled}
            />
            Enabled
          </label>
          <p>Changing the endpoint requires a new host key check.</p>
        </>
      ) : (
        can("credential:write") && <KeyFile />
      )}
      {action.alert}
      <div className="flex gap-3">
        <button disabled={action.busy} className="primary">
          {host ? "Save changes" : "Register server"}
        </button>
        <button type="button" className="secondary" onClick={close}>
          Cancel
        </button>
      </div>
    </form>
  );
}
export function Health({ host }: { host: Pick<Host, "enabled" | "status"> }) {
  return (
    <span
      className={
        "inline-flex rounded-full px-2.5 py-1 text-xs font-medium capitalize " +
        (host.status === "online"
          ? "bg-teal-50 text-teal-800"
          : host.status === "unknown"
            ? "bg-slate-100 text-slate-600"
            : "bg-red-50 text-red-800")
      }
    >
      {host.status}
      {!host.enabled && " · Disabled"}
    </span>
  );
}
function Groups({ groups, can }: { groups: Group[]; can: Can }) {
  const action = useAction();
  return (
    <details className="panel">
      <summary className="font-semibold cursor-pointer">
        Manage groups ({groups.length})
      </summary>
      {[...groups, { id: "", name: "" }].map((g) => (
        <form
          key={g.id + g.name}
          className="flex flex-wrap gap-2 mt-3"
          onSubmit={(e) => {
            e.preventDefault();
            const form = e.currentTarget;
            const name = new FormData(form).get("name");
            void action.run(async () => {
              await api(
                g.id ? "/node-groups/" + g.id + "/" : "/node-groups/",
                g.id ? "PATCH" : "POST",
                { name },
              );
              form.reset();
            });
          }}
        >
          <input
            className="flex-1 min-w-32"
            aria-label={g.name || "New group"}
            required
            pattern={labelPattern}
            placeholder="Group name"
            defaultValue={g.name}
            name="name"
          />
          <button disabled={action.busy} className="secondary">
            {g.id ? "Rename" : "Add group"}
          </button>
          {g.id && can("node:delete") && (
            <button
              type="button"
              className="auth-link"
              onClick={() => {
                if (
                  confirm(
                    "Remove group " + g.name + "? Servers will be ungrouped.",
                  )
                )
                  void action.run(() =>
                    api("/node-groups/" + g.id + "/", "DELETE"),
                  );
              }}
            >
              Remove
            </button>
          )}
        </form>
      ))}
      {action.alert}
    </details>
  );
}
export function Readings({
  sample,
  failed,
}: {
  sample?: Snapshot | null;
  failed: boolean;
}) {
  if (!sample) return <p>No information collected yet.</p>;
  const stale =
    failed || Date.now() - Date.parse(sample.collected_at) > 15 * 60000;
  return (
    <div className="grid gap-3">
      <p className="text-sm">
        {sample.os} · Uptime {sample.uptime_seconds.toLocaleString()} s
      </p>
      <dl className="grid grid-cols-3 gap-2">
        {[
          ["CPU", sample.cpu_percent],
          ["Memory", sample.memory_percent],
          ["Disk", sample.disk_percent],
        ].map(([label, v]) => (
          <div key={label} className="bg-slate-50 rounded-xl p-3">
            <dt className="text-sm text-slate-600">{label}</dt>
            <dd className="font-semibold">{v == null ? "—" : v + "%"}</dd>
          </div>
        ))}
      </dl>
      <p className="text-sm text-slate-600">
        {stale && <strong className="text-amber-800">Stale · </strong>}
        {new Date(sample.collected_at).toLocaleString(undefined, {
          timeZoneName: "short",
        })}
      </p>
      {sample.services && (
        <details>
          <summary className="cursor-pointer">
            Running services ({sample.services.length})
          </summary>
          {sample.services.join(", ")}
        </details>
      )}
    </div>
  );
}
function Details({
  host,
  can,
  back,
  edit,
}: {
  host: Host;
  can: Can;
  back: () => void;
  edit: () => void;
}) {
  const path = "/nodes/" + host.id + "/";
  const [candidate, setCandidate] = useState<Candidate>(),
    [probe, setProbe] = useState<Probe>();
  const action = useAction();
  const metrics = useQuery({
    queryKey: ["fleet", "metrics", host.id, host.collection_status],
    queryFn: async () => {
      try {
        return await api<Snapshot>(path + "metrics/");
      } catch (e) {
        if (e instanceof Failure && e.status === 404) return null;
        throw e;
      }
    },
    retry: false,
    enabled: can("metrics:read"),
  });
  const ready =
    host.enabled && host.host_key_status === "verified" && !!host.credential;
  const collecting = ["queued", "running"].includes(
    host.collection_status ?? "",
  );
  async function test() {
    setProbe({ status: "queued" });
    try {
      const { probe_id } = await api<{ probe_id: string }>(
        path + "test-connection/",
        "POST",
      );
      for (let n = 0; n < 90; n++) {
        const current = await api<Probe>("/probes/" + probe_id + "/");
        setProbe(current);
        if (current.checks) return;
        await new Promise((resolve) => setTimeout(resolve, 1500));
      }
      throw new Failure(
        408,
        "Still waiting for the worker. Check server status later.",
      );
    } catch (e) {
      setProbe(undefined);
      throw e;
    }
  }
  return (
    <div className="grid gap-5 wrap-anywhere">
      <button
        className="auth-link justify-self-start flex items-center gap-2"
        autoFocus
        onClick={back}
      >
        <ArrowLeft size={16} />
        All servers
      </button>
      <div className="flex flex-wrap gap-3 items-center">
        <h1>{host.name}</h1>
        <Health host={host} />
        {can("node:update") && (
          <button className="secondary ml-auto" onClick={edit}>
            Edit server
          </button>
        )}
      </div>
      <p>
        {host.ssh_user}@{host.hostname} · {host.ip_address} · Port{" "}
        {host.ssh_port} · {host.os_family} {host.tags.join(" · ")}
      </p>
      {action.alert}
      <div className="grid md:grid-cols-2 gap-5">
        <section className="panel min-w-0 space-y-4">
          <h2 className="flex items-center gap-2">
            <ShieldCheck size={20} />
            SSH access
          </h2>
          <p>
            Host key · <strong>{host.host_key_status}</strong>
          </p>
          {host.host_key_status === "mismatch" && (
            <p role="alert">
              Server identity changed. Investigate before trusting a new key.
            </p>
          )}
          {host.enabled &&
            can("node:verify_host") &&
            host.host_key_status !== "verified" && (
              <button
                disabled={action.busy}
                className="secondary"
                onClick={() =>
                  void action.run(async () =>
                    setCandidate(
                      await api<Candidate>(path + "host-key/discover/", "POST"),
                    ),
                  )
                }
              >
                Discover host key
              </button>
            )}
          {candidate && host.host_key_status !== "verified" && (
            <form
              className="grid gap-3 text-sm"
              onSubmit={(e) => {
                e.preventDefault();
                const fingerprint = new FormData(e.currentTarget).get(
                  "fingerprint",
                );
                void action.run(async () => {
                  await api(path + "host-key/confirm/", "POST", {
                    candidate_id: candidate.candidate_id,
                    fingerprint,
                  });
                  setCandidate(undefined);
                });
              }}
            >
              <code>
                {candidate.algorithm} · {candidate.fingerprint}
              </code>
              <p>
                Verify this key using the server console or provisioning
                records.
              </p>
              <label>
                Independent SHA256 fingerprint
                <input required name="fingerprint" autoComplete="off" />
              </label>
              <button className="primary" disabled={action.busy}>
                Confirm host key
              </button>
            </form>
          )}
          <div className="border-t border-slate-200 pt-4 text-sm">
            Automation key
            <p className="mt-1 text-slate-600 font-mono">
              {host.credential?.fingerprint ?? "No key configured"}
            </p>
          </div>
          {can("credential:write") && (
            <details>
              <summary className="auth-link cursor-pointer">
                {host.credential ? "Replace key" : "Add key"}
              </summary>
              <form
                className="grid gap-3 mt-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  const form = e.currentTarget;
                  void action.run(async () => {
                    const key = await readKey(form);
                    if (key) await api(path + "credentials/", "POST", key);
                  });
                }}
              >
                <KeyFile required />
                <button disabled={action.busy} className="secondary">
                  Save key
                </button>
              </form>
            </details>
          )}
          {can("node:execute") && (
            <button
              className="primary"
              disabled={!ready || collecting || action.busy}
              onClick={() => void action.run(test)}
            >
              Test connection
            </button>
          )}
          {probe && (
            <div role="status" className="text-sm">
              Connection · {probe.error || probe.status}
              {Object.entries(probe.checks ?? {}).map(([k, v]) => (
                <p key={k}>
                  {k} · {v ? "Passed" : "Unavailable"}
                </p>
              ))}
            </div>
          )}
        </section>
        <section className="panel min-w-0 space-y-4">
          <h2>System information</h2>
          {metrics.isError ? (
            <p role="alert">{message(metrics.error)}</p>
          ) : metrics.isLoading ? (
            "Loading…"
          ) : (
            <Readings
              sample={metrics.data}
              failed={
                host.collection_status === "failed" ||
                host.status === "unreachable"
              }
            />
          )}
          {host.collection_status === "failed" && (
            <p role="alert">
              Collection failed. Check SSH access and worker availability.
            </p>
          )}
          {can("node:execute") && (
            <button
              className="primary"
              disabled={!ready || action.busy || collecting}
              onClick={() =>
                void action.run(async () => {
                  await api(path + "collect-info/", "POST");
                })
              }
            >
              {collecting ? "Collecting…" : "Collect system info"}
            </button>
          )}
          {!ready && (
            <p className="text-sm text-slate-600">
              Enable the server, verify its host key and add an automation key
              to run checks.
            </p>
          )}
        </section>
      </div>
      {can("node:delete") && (
        <button
          className="text-red-700 justify-self-end text-sm"
          onClick={() => {
            if (confirm("Delete " + host.name + " and its saved snapshots?"))
              void action.run(async () => {
                await api(path, "DELETE");
                back();
              });
          }}
        >
          Delete server
        </button>
      )}
    </div>
  );
}

export function Nodes({ permissions }: { permissions: string[] }) {
  const can: Can = (grant) => permissions.includes(grant);
  const [selected, select] = useState(""),
    [editing, edit] = useState(false);
  const [search, setSearch] = useState(""),
    [status, setStatus] = useState(""),
    [page, setPage] = useState(1);
  const summary = useQuery({
    queryKey: ["fleet", "summary"],
    queryFn: () => api<Summary>("/dashboard/summary/"),
    enabled: can("dashboard:read"),
  });
  const groups = useQuery({
    queryKey: ["fleet", "groups"],
    queryFn: async () => {
      const result: Group[] = [];
      for (let i = 1; ; i++) {
        const part = await api<Page<Group>>(
          "/node-groups/?page_size=100&page=" + i,
        );
        result.push(...part.results);
        if (!part.next) return result;
      }
    },
  });
  const rows = useQuery({
    queryKey: ["fleet", "rows", search, status, page],
    queryFn: () =>
      api<Page<Host>>(
        "/nodes/?" +
          new URLSearchParams({ search, status, page: String(page) }),
      ),
    enabled: !selected && !editing,
  });
  const detail = useQuery({
    queryKey: ["fleet", "server", selected],
    queryFn: () => api<Host>("/nodes/" + selected + "/"),
    enabled: !!selected,
    refetchInterval: (q) =>
      ["queued", "running"].includes(q.state.data?.collection_status ?? "")
        ? 2000
        : false,
  });
  const all = groups.data ?? [];
  const s = summary.data;
  const back = () => {
    select("");
    edit(false);
    setPage(1);
  };
  if (selected && detail.isError)
    return (
      <button className="secondary" onClick={back}>
        {message(detail.error)} · Back to servers
      </button>
    );
  if (selected && !detail.data) return <p>Loading server…</p>;
  if (editing)
    return (
      <NodeForm
        groups={all}
        host={detail.data}
        can={can}
        done={(id) => {
          select(id);
          edit(false);
        }}
        close={() => edit(false)}
      />
    );
  if (selected && detail.data)
    return (
      <Details
        key={selected}
        host={detail.data}
        can={can}
        edit={() => edit(true)}
        back={back}
      />
    );
  const error = rows.error || groups.error || summary.error;
  return (
    <div className="grid gap-6">
      <div className="flex justify-between items-center gap-2 flex-wrap">
        <h1>Servers</h1>
        {can("node:create") && (
          <button className="primary" onClick={() => edit(true)}>
            <Plus size={16} />
            Add server
          </button>
        )}
      </div>
      {error && <p role="alert">{message(error)}</p>}
      {s && (
        <dl className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          {Object.entries({
            Total: s.total_nodes,
            Online: s.online,
            Offline: s.offline,
            Unreachable: s.unreachable,
            Unknown: s.total_nodes - s.online - s.offline - s.unreachable,
          }).map(([name, n]) => (
            <div
              key={name}
              className="rounded-xl border border-slate-200 p-4 bg-white max-sm:first:col-span-2 max-sm:flex max-sm:items-center max-sm:justify-between max-sm:p-3"
            >
              <dt className="text-sm text-slate-600">{name}</dt>
              <dd className="text-2xl font-semibold mt-1">{n < 0 ? "—" : n}</dd>
            </div>
          ))}
        </dl>
      )}
      <section className="panel min-w-0 space-y-5">
        <div className="flex gap-3 flex-wrap">
          <input
            type="search"
            aria-label="Search servers"
            placeholder="Search by name, host or IP"
            className="flex-1 min-w-40"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
          <select
            className="w-auto"
            aria-label="Health"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All states</option>
            {["online", "offline", "unreachable", "unknown"].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </div>
        {rows.isLoading && <p>Loading inventory…</p>}
        {rows.data?.count === 0 && (
          <p className="text-slate-500 py-6 text-center">
            {search || status
              ? "No matching servers."
              : "No servers registered yet."}
          </p>
        )}
        {rows.data?.results.map((h) => (
          <button
            key={h.id}
            className="w-full text-left flex items-center flex-wrap gap-3 border-t border-slate-200 pt-4 hover:text-teal-800"
            onClick={() => select(h.id)}
          >
            <Server size={20} />
            <span className="flex-1 min-w-36 wrap-anywhere font-medium">
              {h.name}
              <small className="block text-slate-500">
                {h.ip_address} ·{" "}
                {all.find((g) => g.id === h.group_id)?.name ?? "Ungrouped"}
              </small>
            </span>
            <span className="text-sm">Host key · {h.host_key_status}</span>
            <Health host={h} />
          </button>
        ))}
        {rows.data && rows.data.count > 25 && (
          <div className="flex items-center justify-between">
            <button
              className="secondary"
              disabled={!rows.data.previous}
              onClick={() => setPage(page - 1)}
            >
              Previous
            </button>
            {page}
            <button
              className="secondary"
              disabled={!rows.data.next}
              onClick={() => setPage(page + 1)}
            >
              Next
            </button>
          </div>
        )}
      </section>
      {can("node:update") && <Groups groups={all} can={can} />}
      {s && can("job:read") && (
        <section className="panel min-w-0 grid gap-3">
          <h2>Recent jobs</h2>
          <p className="text-sm text-slate-600">
            {s.jobs_by_status.succeeded ?? 0} succeeded ·{" "}
            {s.jobs_by_status.failed ?? 0} failed
          </p>
          {s.recent_jobs.map((job) => (
            <Link
              key={job.id}
              to={"/jobs?id=" + job.id}
              className="flex flex-wrap items-center gap-3 hover:text-teal-800"
            >
              <span className="flex-1 min-w-36 wrap-anywhere">
                {job.playbook.name}
                <small className="block text-slate-500">
                  {job.targets.map((t) => t.node_name).join(", ")}
                </small>
              </span>
              <JobStatus status={job.status} />
            </Link>
          ))}
          {!s.recent_jobs.length && (
            <p className="text-sm text-slate-500">No jobs have run yet.</p>
          )}
        </section>
      )}
    </div>
  );
}
