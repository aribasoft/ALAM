# ALAM — Decision Log

> **Status:** Planning decisions for implementation.
> M1 implementation is underway. See the [tracker](../dev-task.md) for verification.

## D-01 — MVP definition

**Status:** Approved for planning.

The MVP acceptance flow is:

1. Run `sudo ./run.sh` on an Ubuntu 24.04 Master Node.
2. ALAM installs dependencies and starts the platform.
3. An administrator logs in with a generated first-run credential.
4. The administrator registers an Ubuntu client, independently verifies its host key and configures separate automation and terminal credentials per D-11.
5. The client shows node identity, status, CPU, RAM, disk, uptime, and OS facts.
6. The administrator opens a policy-controlled browser terminal to the client.
7. The administrator launches an allow-listed playbook and sees job status/logs.

The flow is not complete until M7 delivers the installer, HTTPS services, and release checks, and M5 delivers the browser terminal. M1–M4 are the core foundation, not a standalone MVP. `v0.1.0` is the first release after all M1–M7 milestones. `install_lamp.yml` remains an M5 catalog feature and is not required to prove the first-use flow; `install_git.yml` or a read-only playbook can exercise the pipeline earlier.

## D-02 — Browser terminal

**Status:** Approved for planning.

ALAM will provide a browser-based interactive terminal for authorized operators.

The terminal is:

- An SSH/PTY channel, not a shell command API.
- Restricted to registered nodes whose SSH host key has already been verified; there is no trust-on-first-use from the terminal.
- Protected by RBAC and a recent MFA step-up (TOTP verified within 5 minutes) when the session is opened.
- Audited through session records and redacted metadata/summaries by default.
- Subject to idle (10 minutes) and maximum (2 hours) session limits.

Terminal access is not a free-form Ansible execution API. Playbooks remain the primary repeatable automation mechanism. Opening a terminal is separate from and never requires a playbook job approval.

## D-03 — Terminal authorization

**Status:** Approved for planning.

Permissions:

- `node:terminal_open`
- `node:terminal_resize`
- `node:terminal_input`
- `node:terminal_close`
- `terminal:session_read`
- `terminal:session_read_all`

Default policy:

- Viewer: no terminal permissions.
- Operator: all four `node:terminal_*` permissions only when explicitly granted; recent MFA step-up required.
- Admin: the four `node:terminal_*` permissions by default, subject to node policy and recent MFA step-up.
- Session readers: `terminal:session_read` for own sessions; `terminal:session_read_all` is Admin-only by default.

Node policy may restrict or disable terminal access (shorter timeouts included), but cannot weaken host-key verification, MFA step-up, permission checks, or audit requirements. The M6 playbook approval workflow does not gate terminal sessions. `TerminalPolicy` has no `approval_required` field.

## D-04 — Live metrics

**Status:** Approved for planning.

M3 provides on-demand snapshots through SSH facts:

- CPU usage and cores
- Load average
- RAM total/used/available
- Disk total/used
- Uptime
- OS/kernel
- Network information
- Process count
- Running services where available

M6 provides periodic refresh and optional Prometheus/Grafana integration. PostgreSQL remains the source of truth for the latest snapshot; Prometheus/Grafana owns long-term historical graphs if enabled.

## D-05 — One-command Master Node installation

**Status:** Approved for planning.

A repository-level `run.sh` is the primary first-install experience:

- Interactive and unattended modes are required.
- It must be idempotent and rerunnable; reruns preserve generated secrets, the database, and the existing administrator.
- It must support install, upgrade, repair, status, and uninstall actions.
- `sudo ./run.sh` is required for install, upgrade, repair, and uninstall; only `./run.sh --status` runs without sudo. Root-only helper steps are invoked by the script, not expected as manual pre-steps.
- Default install configures HTTPS automatically: Let's Encrypt when both a domain and email are supplied; otherwise a local self-signed certificate for the configured hostname/IP.
- `--unattended` accepts all required values as flags and never prompts. A failure exits non-zero and leaves a safe, rerunnable state; rerunning resumes configuration.
- Upgrade backs up before migrating and supports rollback to the previous application release and database dump as described in `RELEASE_AND_DEPLOYMENT.md`.
- Uninstall stops/removes ALAM services and application files but preserves the database and `/etc/alam` keys unless `--purge-data` is passed explicitly.
- It must generate a strong initial admin password once, display it only on the terminal after health checks, and never persist it in plaintext in env files or the database.
- It must store runtime secrets outside Git.
- It must generate and print the final dashboard URL only after health checks pass.
- It must support Ubuntu Server 24.04 as the initial target.

Command contract:

```bash
sudo ./run.sh
sudo ./run.sh --domain alam.example.com --email admin@example.com
sudo ./run.sh --unattended --domain alam.example.com --email admin@example.com
sudo ./run.sh --upgrade
sudo ./run.sh --repair
./run.sh --status
sudo ./run.sh --uninstall
sudo ./run.sh --uninstall --purge-data
```

## D-06 — Installer secret handling

**Status:** Approved for planning.

The installer generates:

- Django secret key
- JWT signing material if a separate key is used
- `ALAM_MASTER_KEY`
- PostgreSQL password
- Initial administrator password (transient; see below)

Generated values must:

- Not be committed to Git.
- Persist in `/etc/alam/alam.env`, owned `root:alam` with mode `0640`; `/etc/alam` is `0750`. Only root and the `alam` service group can read the file. Service units use `User=alam` and `EnvironmentFile=/etc/alam/alam.env`.
- The initial administrator password is generated once, written only as an Argon2 hash to the database, printed once to the installing terminal, and never stored in `/etc/alam/alam.env`, logs, or plaintext database fields. It is a one-time credential; the administrator changes it after first login.
- Be displayed once at initial setup and not be placed in normal application logs.
- Be backed up according to `BACKUP_AND_RECOVERY.md` (the env file and database are security-sensitive and encrypted/protected in backup storage).

## D-07 — Interactive terminal transport

**Status:** Approved for planning.

Terminal sessions use a dedicated ASGI service so WebSocket handling cannot block the WSGI API:

- `alam-api`: Django WSGI under gunicorn, unchanged for REST.
- `alam-terminal`: Django Channels + Daphne ASGI service, running on an internal socket/port only.
- `asyncssh` runs in-process in `alam-terminal`; no separate terminal Celery worker is introduced. This is not a new bounded-context service and does not change module ownership.
- Redis provides channel-layer/session coordination; Nginx proxies the authenticated WebSocket upgrade.
- PostgreSQL stores terminal sessions, policies, and events.
- `POST /api/v1/nodes/{node_id}/terminal/sessions/` (REST, JWT + recent MFA) creates a session and returns a short-lived, single-use ticket. The browser opens the WebSocket and sends the ticket in the first auth frame; tickets are never placed in URLs or logs.
- No credentials or plaintext SSH keys ever reach the browser. The server retrieves the encrypted node key through the existing credential boundary.
- The service runs as `alam`, unprivileged, with systemd sandboxing; it may connect only to PostgreSQL, Redis, and port 22 on registered nodes.

## D-08 — Terminal data retention

**Status:** Approved for planning.

Terminal transcripts are security-sensitive. The minimum policy is:

- Default transcript retention: 30 days, then purge.
- Store metadata and redacted command summaries/events by default; unlimited raw output is not stored.
- Redact passwords, tokens, private keys, environment values, API secrets, and known secret patterns.
- Downloadable transcripts require `terminal:session_read` (own) or `terminal:session_read_all` (Admin) and are themselves audited.
- Raw output capture is disabled by default. It may be enabled only by an explicit admin setting for a bounded retention window; strict environments keep it disabled.

## D-09 — License and contributor agreement

**Status:** Approved (2026-12-27).

ALAM is released under the Apache License, Version 2.0 ([`LICENSE`](../LICENSE)). External contributions require acceptance of the Contributor License Agreement ([`CLA.md`](../CLA.md)):

- Individual contributors sign Part A.
- Corporate contributors sign Part B and identify their Covered Contributors.
- Contributors retain copyright and grant the Project Owner and recipients the copyright and patent licenses needed to distribute their Contributions.

The CLA is separate from `SECURITY.md`; private vulnerability reporting remains tracked under M1-T02 and M7-T09.

## D-10 — Implementation baseline decisions

**Status:** Approved for planning (2026-12-27).

These formerly pending choices are resolved as the planning baseline:

- **Role model:** dedicated `Role` model for built-in and custom roles; do not depend on Django `Group` as the public authorization model.
- **Primary keys:** UUID primary keys for domain entities and `bigint` identity keys for high-volume append-only logs/events.
- **Database configuration:** separate `POSTGRES_*` environment variables; no composite `DATABASE_URL`.
- **Terminal topology:** `alam-api` remains gunicorn WSGI; `alam-terminal` runs Django Channels + Daphne ASGI with in-process `asyncssh`. No separate terminal worker.
- **Certificates:** `run.sh` auto-selects Let's Encrypt when domain and email are supplied, otherwise a self-signed certificate; HTTPS is always enabled.
- **Transcript policy:** D-08 metadata/redacted summaries by default, raw capture disabled, 30-day retention.

D-07, D-08, and D-10 together supersede the earlier open ADR requirement for terminal transport. Implementation must record pinned dependency versions and any deviation as a new decision.

## D-11 — SSH identities and server trust

Design baseline for M3 probes, M4 jobs and M5 terminals, 2026-12-28.

- Register the node as unverified. Collect its public host key without authenticating. An Admin with `node:verify_host` compares its SHA256 fingerprint against an independent console or provisioning record. Bind confirmation to the candidate, node, endpoint and port. Reject stale candidates.
- Keep algorithm, full public key, fingerprint, verifier, time and revision history. Generate per-run known_hosts from verified public keys. Check the server key before authentication. Endpoint changes and mismatches block all SSH activity, close sessions and require fresh verification. Audit the change.
- Use a scoped automation account for probes and jobs. Require a separate restricted Unix user and key with no automation sudo rights for terminal access. Admins provision terminal identities. Reject automation user or key reuse. Never fall back to automation credentials. Check OS grants in the lab. D-07 initially limits terminals to port 22.
- Encrypt private keys at ingestion using the envelope service. Expose only metadata. Pass IDs to workers, isolate job key files (0600 inside 0700), remove them on every exit and keep terminal keys in service memory only. Rotate by replacing the active version, closing affected sessions and invalidating stale requests. Audit actor, purpose and version without key material.

See the [OpenSSH host key format](https://man.openbsd.org/sshd.8#SSH_KNOWN_HOSTS_FILE_FORMAT) and [key collection guidance](https://man.openbsd.org/ssh-keyscan.1).

## D-12 — Terminal access lifecycle

Apply D-03 to each action and intersect role, group and node restrictions. Deny opening if the terminal identity is absent, the node is disabled or trust fails. Only the owner may input or resize with the corresponding grant. Read rights never grant control. Admin revocation is a separate audited action.

Require a server-recorded TOTP step-up within 300 seconds for the same login at ticket issue and redemption. Bind a single-use 30-second ticket to that login, user, terminal session and node. Check the exact HTTPS Origin on WSS upgrade. Consume the ticket atomically on the first frame before opening SSH. Reconnect closes the old session and requires a new ticket and session. Recheck grants during use and close on revocation, logout, disablement, coordination loss or expiry. Only input resets the 10-minute idle timer. Keep the 2-hour absolute limit and D-08 retention.

See [WebSocket security guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html).

## D-13 — Job approvals and immutable requests

High and critical jobs require approval. Policy may add risk levels. Until M6 provides the gate, disable gated submissions in ALAM. Validate those playbooks in the isolated authoring lab. Authorized users can run low-risk system_info.

1. Resolve groups once. Freeze sorted target IDs, endpoint and trust revisions, credential versions, playbook version and content digest, risk, validated non-secret parameters and versioned secret references. Show this redacted request to the reviewer.
2. Return 409 `approver_unavailable` if no different active Admin can approve. Guide the creator to provision another Admin. A sole Admin may approve an Operator's request. Never waive self-approval restrictions.
3. Persist gated jobs as `pending_approval`. Only a different active Admin with `job:approve` can decide once. Lock the row, require a reason, record actor and request revision and transition atomically. Rejection is final. Enqueue only after committing `queued`.
4. Recheck authorization, approver eligibility, policy, exact artifacts and target revisions at decision and worker claim. Execute only reviewed content. Changed inputs or revoked grants fail the request with an audited reason. Require fresh submission and review. Group additions never expand an existing request. Audit denied, cancelled and competing decisions.
