# ALAM — Decision Log

> **Status:** Planning decisions for implementation.
> **Repository reality:** No application code exists yet. These decisions are requirements for upcoming milestones and must be reflected in code and tests when implemented.

## D-01 — MVP definition

**Status:** Approved for planning.

The MVP is:

1. Run `./run.sh` on an Ubuntu 24.04 Master Node.
2. ALAM installs dependencies and starts the platform.
3. An administrator logs in with a generated first-run credential.
4. The administrator registers an Ubuntu client over SSH.
5. The client shows node identity, status, CPU, RAM, disk, uptime, and OS facts.
6. The administrator opens a policy-controlled browser terminal to the client.
7. The administrator launches an allow-listed playbook and sees job status/logs.

`install_lamp.yml` remains in M5. It is no longer the only MVP definition.

## D-02 — Browser terminal

**Status:** Approved for planning.

ALAM will provide a browser-based interactive terminal for authorized operators.

The terminal is:

- An SSH/PTY channel, not a shell command API.
- Restricted to registered nodes and host-key-verified credentials.
- Protected by RBAC and MFA.
- Audited through session records and redacted events.
- Subject to idle and maximum session limits.

Terminal access is not a free-form Ansible execution API. Playbooks remain the primary repeatable automation mechanism.

## D-03 — Terminal authorization

**Status:** Proposed.

Recommended permissions:

- `node:terminal_open`
- `node:terminal_resize`
- `node:terminal_input`
- `node:terminal_close`
- `terminal:session_read`
- `terminal:session_read_all`

Default policy:

- Viewer: denied.
- Operator: requires explicit permission and MFA.
- Admin: allowed unless a stricter node policy denies it.
- Idle timeout: 10 minutes.
- Maximum session: 2 hours.

MFA and approval requirements may be tightened by node policy.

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
- It must be idempotent and rerunnable.
- It must support install, upgrade, repair, status, and uninstall actions.
- It must use root only for package/system configuration steps.
- It must generate a strong initial admin password once.
- It must store runtime secrets outside Git.
- It must generate and print the final dashboard URL only after health checks pass.
- It must support Ubuntu Server 24.04 as the initial target.

Recommended modes:

```bash
sudo ./run.sh
sudo ./run.sh --domain alam.example.com --email admin@example.com
sudo ./run.sh --upgrade
sudo ./run.sh --repair
sudo ./run.sh --status
sudo ./run.sh --uninstall
```

## D-06 — Installer secret handling

**Status:** Required.

The installer generates:

- Django secret key
- JWT signing material if a separate key is used
- `ALAM_MASTER_KEY`
- PostgreSQL password
- Initial administrator password

Generated values must:

- Not be committed to Git.
- Be written to `/etc/alam/alam.env` with mode `0600`.
- Be readable only by the ALAM service account and root.
- Be displayed once at initial setup and not be placed in normal application logs.
- Be backed up separately according to `BACKUP_AND_RECOVERY.md`.

## D-07 — Interactive terminal transport

**Status:** Proposed; finalize before M5 implementation.

The browser will use HTTPS REST endpoints plus a WebSocket/SSE-compatible terminal transport.

Planned transport:

- Django ASGI for WebSocket support.
- Redis for session coordination.
- A PTY-capable SSH implementation such as `asyncssh`.
- Nginx WebSocket upgrades.
- Session state persisted in PostgreSQL.

The terminal worker must run unprivileged and must never receive plaintext SSH keys through the browser or API.

## D-08 — Terminal data retention

**Status:** Proposed.

Terminal transcripts are security-sensitive. The minimum policy is:

- Default transcript retention: 30 days.
- Store redacted command summaries, not unlimited raw output by default.
- Redact passwords, tokens, private keys, environment values, and API secrets.
- Downloadable transcripts require explicit permission.
- Raw output retention must be configurable and disabled in strict environments.

## D-09 — License and contributor agreement

**Status:** Approved (2026-12-27).

ALAM is released under the Apache License, Version 2.0 ([`LICENSE`](../LICENSE)). External contributions require acceptance of the Contributor License Agreement ([`CLA.md`](../CLA.md)):

- Individual contributors sign Part A.
- Corporate contributors sign Part B and identify their Covered Contributors.
- Contributors retain copyright and grant the Project Owner and recipients the copyright and patent licenses needed to distribute their Contributions.

The CLA is separate from `SECURITY.md`; private vulnerability reporting remains tracked under M1-T02 and M7-T09.

## D-10 — Pending implementation decisions

The following remain implementation decisions rather than future vision:

- Dedicated `Role` model versus Django `Group`/`Permission`.
- Integer versus UUID primary keys.
- Separate PostgreSQL environment variables versus `DATABASE_URL`.
- Django ASGI server and terminal worker topology.
- Certificate mode: domain/Let's Encrypt versus IP/self-signed.
- Terminal transcript retention and raw-output policy.

These decisions must be resolved in M1/M5 ADRs before the relevant implementation starts.
