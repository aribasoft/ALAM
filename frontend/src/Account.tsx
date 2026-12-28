import { useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { QRCodeSVG } from "qrcode.react";
import {
  api,
  changePassword,
  changeEmail,
  disableMfa,
  updateProfile,
  message,
  type Page,
  type User,
  type Audit,
  type Role,
} from "./api/session";

function Form({
  submit,
  children,
  label,
}: {
  submit: (fields: Record<string, string>) => Promise<void>;
  children: ReactNode;
  label: string;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  return (
    <form
      className="grid gap-4 my-4"
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        setBusy(true);
        setError("");
        try {
          await submit(
            Object.fromEntries(new FormData(form)) as Record<string, string>,
          );
          form.reset();
        } catch (e) {
          setError(message(e));
        } finally {
          setBusy(false);
        }
      }}
    >
      {children}
      {error && <p role="alert">{error}</p>}
      <button disabled={busy} className="primary">
        {busy ? "Saving…" : label}
      </button>
    </form>
  );
}
function NewPassword({ name = "password" }: { name?: string }) {
  return (
    <label>
      New password
      <input
        required
        name={name}
        type="password"
        autoComplete="new-password"
        minLength={12}
        placeholder="At least 12 characters"
      />
    </label>
  );
}
function MFA({ enabled }: { enabled: boolean }) {
  const [uri, setUri] = useState("");
  const [codes, setCodes] = useState<string[]>([]);
  const [verified, setVerified] = useState("");
  return (
    <div className="panel">
      <h2>Two-factor authentication</h2>
      {codes.length > 0 ? (
        <>
          <p className="my-4">
            Save these single-use recovery codes now. You won’t see them again.
          </p>
          {codes.map((code) => (
            <code key={code} className="block break-all text-xs py-1">
              {code}
            </code>
          ))}
          <button className="secondary mt-4" onClick={() => setCodes([])}>
            I saved my codes
          </button>
        </>
      ) : uri ? (
        <Form
          label="Enable two-factor authentication"
          submit={async (fields) => {
            const res = await api<{ recovery_codes: string[] }>(
              "/auth/mfa/verify/",
              "POST",
              fields,
            );
            setCodes(res.recovery_codes);
            setUri("");
            await updateProfile();
          }}
        >
          <p>Scan this QR code in your authenticator within ten minutes.</p>
          <QRCodeSVG value={uri} size={164} marginSize={4} />
          <label>
            Authenticator code
            <input
              name="otp"
              required
              inputMode="numeric"
              pattern="[0-9]{6}"
              autoComplete="one-time-code"
            />
          </label>
        </Form>
      ) : (
        <>
          {!enabled ? (
            <Form
              label="Set up authenticator"
              submit={async () => {
                const res = await api<{ provisioning_uri: string }>(
                  "/auth/mfa/setup/",
                  "POST",
                );
                setUri(res.provisioning_uri);
              }}
            >
              <p className="text-sm text-slate-500">
                Add an authenticator app to protect future sign-ins.
              </p>
            </Form>
          ) : (
            <>
              <p className="my-4 text-sm text-teal-800">
                Authenticator enabled
              </p>
              {["replace", "disable"].map((action) => (
                <details key={action} className="my-4">
                  <summary className="cursor-pointer text-sm">
                    {action === "disable"
                      ? "Disable two-factor authentication"
                      : "Replace recovery codes"}
                  </summary>
                  <Form
                    label={
                      action === "disable"
                        ? "Disable and sign out"
                        : "Generate new codes"
                    }
                    submit={async (fields) => {
                      const code = fields.factor.trim();
                      const data = {
                        password: fields.password,
                        [code.length === 6 ? "otp" : "recovery_code"]: code,
                      };
                      if (action === "disable") {
                        await disableMfa(data);
                        return;
                      }
                      const res = await api<{ recovery_codes: string[] }>(
                        "/auth/mfa/recovery-codes/",
                        "POST",
                        data,
                      );
                      setCodes(res.recovery_codes);
                    }}
                  >
                    <p className="text-sm text-slate-600">
                      {action === "disable"
                        ? "This removes the authenticator and signs you out everywhere."
                        : "Old recovery codes will stop working. Other sessions will be signed out."}
                    </p>
                    <label>
                      Current password
                      <input
                        required
                        name="password"
                        type="password"
                        autoComplete="current-password"
                      />
                    </label>
                    <label>
                      Fresh authenticator or recovery code
                      <input
                        name="factor"
                        required
                        autoComplete="one-time-code"
                        pattern="[0-9]{6}|[a-f0-9]{32}"
                      />
                    </label>
                  </Form>
                </details>
              ))}
              <details>
                <summary className="cursor-pointer text-sm">
                  Verify a fresh code
                </summary>
                <Form
                  label="Verify code"
                  submit={async (fields) => {
                    const res = await api<{ verified_until: string }>(
                      "/auth/mfa/step-up/",
                      "POST",
                      fields,
                    );
                    setVerified(res.verified_until);
                  }}
                >
                  <label>
                    Fresh authenticator code
                    <input
                      name="otp"
                      required
                      inputMode="numeric"
                      pattern="[0-9]{6}"
                    />
                  </label>
                </Form>
                {verified && (
                  <p>
                    Verified until {new Date(verified).toLocaleTimeString()}
                  </p>
                )}
              </details>
            </>
          )}
        </>
      )}
    </div>
  );
}
export function Security({ user }: { user: User }) {
  return (
    <>
      <h1 className="break-all">{user.username}</h1>
      <p className="text-slate-500 mt-2 mb-7">{user.role} account</p>
      {user.email && (
        <p className="mb-6 break-all text-sm text-slate-600">
          Recovery email · {user.email}
        </p>
      )}
      <div className="grid sm:grid-cols-2 gap-5 items-start">
        <section className="panel">
          <h2>Change password</h2>
          {user.must_change_password && (
            <p className="mt-4 text-amber-800">
              Set a new password before continuing.
            </p>
          )}
          <Form label="Change password and sign out" submit={changePassword}>
            <label>
              Current password
              <input
                name="current_password"
                type="password"
                autoComplete="current-password"
                required
              />
            </label>
            <NewPassword name="new_password" />
          </Form>
        </section>
        {!user.must_change_password && (
          <div className="grid gap-5">
            {user.mfa_required && (
              <p className="text-amber-800">
                Set up two-factor authentication to unlock administrator access.
              </p>
            )}
            <MFA enabled={user.mfa_enabled} />
            {!user.mfa_required && (
              <details className="panel">
                <summary className="font-semibold cursor-pointer">
                  Change recovery email
                </summary>
                <Form label="Update email and sign out" submit={changeEmail}>
                  {user.mfa_enabled && (
                    <p className="text-sm">
                      Verify a fresh authenticator code above within five
                      minutes before saving.
                    </p>
                  )}
                  <label>
                    New email address
                    <input
                      type="email"
                      name="email"
                      autoComplete="email"
                      required
                      maxLength={254}
                    />
                  </label>
                  <label>
                    Current password
                    <input
                      type="password"
                      name="password"
                      required
                      autoComplete="current-password"
                    />
                  </label>
                </Form>
              </details>
            )}
          </div>
        )}
      </div>
    </>
  );
}
function Pager({
  page,
  setPage,
  data,
}: {
  page: number;
  setPage: (p: number) => void;
  data: Page<unknown>;
}) {
  return (
    <div className="flex gap-3 mt-5 items-center justify-end text-sm">
      <span>{data.count} total</span>
      <button
        className="secondary"
        disabled={!data.previous}
        onClick={() => setPage(page - 1)}
      >
        Previous
      </button>
      <span>{page}</span>
      <button
        className="secondary"
        disabled={!data.next}
        onClick={() => setPage(page + 1)}
      >
        Next
      </button>
    </div>
  );
}
function list<T>(path: string, page: number) {
  return {
    queryKey: [path, page],
    queryFn: () => api<Page<T>>(path + "?page=" + page),
    retry: false,
  };
}
export function Users({ user }: { user: User }) {
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<User | "new" | null>(null);
  const [notice, setNotice] = useState("");
  const cache = useQueryClient();
  const users = useQuery(list<User>("/users/", page));
  const roles = useQuery(list<Role>("/roles/", 1));
  if (users.error || roles.error)
    return <p role="alert">{message(users.error || roles.error)}</p>;
  if (!users.data || !roles.data) return <p>Loading users…</p>;
  const target = editing === "new" ? null : editing;
  const finish = async () => {
    setEditing(null);
    setNotice("Changes saved.");
    await cache.invalidateQueries({ queryKey: ["/users/"] });
  };
  return (
    <section className="panel">
      <div className="flex flex-wrap items-center gap-4 justify-between mb-4">
        <h1>Users</h1>
        <button
          className="primary"
          onClick={() => {
            setNotice("");
            setEditing(editing ? null : "new");
          }}
        >
          {editing ? "Cancel" : "Add user"}
        </button>
      </div>
      {notice && <p role="status">{notice}</p>}
      {editing ? (
        <div key={target?.id || "new"} className="max-w-md">
          <h2 className="break-all">{target?.username || "New user"}</h2>
          <Form
            label={target ? "Save changes" : "Create user"}
            submit={async (data) => {
              if (target)
                await api("/users/" + target.id + "/", "PATCH", {
                  role_id: data.role_id,
                  email: data.email,
                  is_active: data.active === "yes",
                });
              else await api("/users/", "POST", data);
              await finish();
            }}
          >
            {!target && (
              <label>
                Username
                <input
                  name="username"
                  autoComplete="off"
                  required
                  maxLength={150}
                />
              </label>
            )}
            <label>
              Email address
              <input
                name="email"
                type="email"
                defaultValue={target?.email || ""}
                required
                maxLength={254}
                autoComplete="off"
              />
            </label>
            <label>
              Role
              <select
                name="role_id"
                required
                defaultValue={
                  roles.data.results.find(
                    (r) => r.name === (target?.role || "Viewer"),
                  )?.id || ""
                }
              >
                <option disabled value="">
                  Select role
                </option>
                {roles.data.results.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </label>
            {target ? (
              <label>
                Status
                <select
                  name="active"
                  defaultValue={target.is_active ? "yes" : "no"}
                >
                  <option value="yes">Active</option>
                  <option value="no">Inactive</option>
                </select>
              </label>
            ) : (
              <>
                <NewPassword />
                <p className="text-sm text-slate-600">
                  The user must change this temporary password at first sign-in.
                </p>
              </>
            )}
          </Form>
          {target && (
            <details>
              <summary>Reset password</summary>
              <Form
                label="Reset and revoke sessions"
                submit={async (data) => {
                  await api(
                    "/users/" + target.id + "/set-password/",
                    "POST",
                    data,
                  );
                  await finish();
                }}
              >
                <NewPassword />
              </Form>
            </details>
          )}
        </div>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th>Username</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {users.data.results.map((row) => (
                  <tr key={row.id}>
                    <td>{row.username}</td>
                    <td>{row.email || "—"}</td>
                    <td>{row.role}</td>
                    <td>{row.is_active ? "Active" : "Inactive"}</td>
                    <td>
                      {row.id === user.id ? (
                        "You"
                      ) : (
                        <button
                          className="secondary"
                          onClick={() => {
                            setNotice("");
                            setEditing(row);
                          }}
                        >
                          Edit
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager page={page} setPage={setPage} data={users.data} />
        </>
      )}
    </section>
  );
}
export function AuditLog() {
  const [page, setPage] = useState(1);
  const query = useQuery(list<Audit>("/audit-events/", page));
  if (query.error) return <p role="alert">{message(query.error)}</p>;
  if (!query.data) return <p>Loading events…</p>;
  return (
    <section className="panel">
      <h1>Audit log</h1>
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr>
              <th>Time</th>
              <th>Actor</th>
              <th>Action</th>
              <th>Target ID</th>
              <th>IP address</th>
            </tr>
          </thead>
          <tbody>
            {query.data.results.map((row) => (
              <tr key={row.id}>
                <td>{new Date(row.created_at).toLocaleString()}</td>
                <td>{row.actor}</td>
                <td>{row.action}</td>
                <td className="font-mono text-xs">{row.target_id}</td>
                <td>{row.ip_address}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!query.data.count && <p>No events yet.</p>}
      <Pager page={page} setPage={setPage} data={query.data} />
    </section>
  );
}
