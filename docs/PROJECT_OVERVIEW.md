# PROJECT OVERVIEW — ARIBA Linux Automation Manager (ALAM)

> **Status:** Product definition (matches the vision in `README.md`).
> **Implementation status of everything described:** Planned — no application code exists yet.

---

## 1. What ALAM is

**ALAM (Ariba Linux Automation Manager)** is a centralized Linux infrastructure management and automation platform. An administrator uses a web dashboard to register Linux servers, inspect their status, and run predefined Ansible playbooks against them with one click. A "Master Node" hosts the dashboard, API, database, job queue, and Ansible runner; remote "Client Nodes" are managed over SSH without installing an agent.

**Tagline:** *One Master. Multiple Servers. Centralized Automation.*

**Brand:** ARIBA — *Smarter Infrastructure. Simplified Operations.*

---

## 2. Problem statement

Managing fleets of Linux servers manually means:

- SSH-ing into each host, remembering hostnames/IPs and credentials.
- Repeating the same installation/configuration commands with inconsistent results.
- Having no central record of who changed what, when, and whether it succeeded.
- Losing time on routine operations (updates, package installs, user management, disk reports).

ALAM addresses this by making repeatable, reviewed automation the only path to change, with history and auditability.

---

## 3. Target users

| Persona | Needs |
|---|---|
| Linux/System Administrator | Register hosts, run install/update/user tasks, see results |
| Infrastructure/DevOps Engineer | Standardize host operations with version-controlled playbooks |
| IT Operations Lead / Security Auditor | Know who ran what on which host and whether it succeeded; enforce approval for risky changes |
| Platform Developer | Extend playbooks and integrate ALAM with monitoring tooling |

---

## 4. Goals

1. **Centralized inventory** — one source of truth for managed Linux servers and groups.
2. **Safe one-click automation** — execution limited to server-registered, allow-listed playbooks.
3. **Traceability** — every job and every administrative action is recorded.
4. **Least privilege** — SSH keys are managed securely; automation uses a dedicated account with scoped sudo.
5. **Extensibility** — new operations are added as Ansible playbooks, not ad-hoc shell commands.
6. **Operational visibility** — host health and execution status available in the dashboard.

## 5. Non-goals (initial releases)

- **No arbitrary web shell / free-form command execution.** Explicitly excluded by the project README (`README.md:351`). There is no "run any command" box.
- **No agent on client nodes.** SSH is the transport for the initial implementation.
- **No Windows or non-Linux target support.**
- **No autonomous AI actions.** The AI assistant is a future feature and may only propose allow-listed playbook executions that a human approves (`README.md:409-428`).
- **No multi-tenant SaaS model** in the initial scope (single organization / single Master Node).
- **No anonymous or unrestricted web shell.** ALAM may offer an SSH/PTY browser terminal only through authenticated RBAC/MFA-protected sessions with host-key verification, timeout, and audit controls. It is distinct from the Ansible playbook API.

---

## 6. Core capabilities (planned)

| Capability | Description | Milestone (see `DEVELOPMENT_ROADMAP.md`) |
|---|---|---|
| Authentication & RBAC | Login, roles (Admin/Operator/Viewer), audit log | M2 |
| Node management | Register hosts, groups, tags, SSH connectivity test | M3 |
| Node metrics | Collect OS/CPU/RAM/disk/service status | M3 |
| Playbook library | Server-registered playbooks with parameter schemas | M4 |
| Job execution | Run a playbook on selected nodes via Ansible Runner + Celery | M4 |
| Job history | Status, timestamps, stdout/stderr, per-host results | M4 |
| Software install catalog | LAMP, Nginx, Apache, Docker, databases, packages | M5 |
| Monitoring & alerts | Health checks, log views, notifications | M6 |
| Enterprise readiness | Multi-user, multi-server scale, backup, performance, release | M7 |
| AI assistant (future) | Natural-language → approved playbook selection | Post-M7 |
| Browser terminal | SSH/PTY terminal for authorized users with MFA, timeout, reconnect, and audit | M5 |
| Live node metrics | CPU/RAM/disk/uptime/OS/network/service facts on the node page | M3/M6 |
| Automated installation | Idempotent `run.sh` install/upgrade/repair/status/uninstall flow | M7 |

---

## 7. MVP definition

See [D-01](DECISION_LOG.md) for release acceptance and the [prototype](PROTOTYPE.md) for the smaller lab goal.

LAMP is an optional catalog demonstration.

**MVP:**

A working first-use flow on an Ubuntu 24.04 Master and at least one managed Linux client:

- `run.sh` installs the platform and prints the dashboard URL and initial administrator credential.
- The administrator registers the client, confirms its host key independently and provisions distinct automation and restricted terminal credentials.
- The node detail page shows latest CPU, RAM, disk, uptime, OS, network, and service facts.
- An authorized administrator/operator opens a browser terminal to the verified client.
- The administrator runs an allow-listed playbook and sees queued/running/succeeded or failed status with logs.
- Authentication, terminal, node, and job actions are audited.

MVP acceptance checklist (Planned):

- [ ] One Master Node (Ubuntu Server 24.04 LTS) running WSGI API, ASGI terminal service, worker, database, Redis, and dashboard.
- [ ] `sudo ./run.sh` completes on a fresh lab VM and prints a usable HTTPS URL.
- [ ] Administrator can log in with MFA where required and a role that permits execution.
- [ ] Administrator registers one Ubuntu client and passes host-key/SSH/Python/sudo checks.
- [ ] Node detail refresh returns latest CPU, RAM, disk, uptime, OS, and network facts.
- [ ] Browser terminal opens only for an authorized role, enforces timeout, and writes session audit events.
- [ ] One registered playbook executes against the client and persists per-host status/logs.
- [ ] Audit log records login, node creation, terminal session, and job execution.

`install_lamp.yml` is a planned M5 demonstration and may be used once the core pipeline is stable; it is not required to prove the M1–M4 pipeline.

---

## 8. Scope boundaries by capability area

The table covers initial delivery. The [server operations priorities](FEATURE_MATRIX.md#server-operations-priorities) include the M5 Live Terminal and proposed extensions after M7. These include CSV onboarding, client log viewing, controlled file management and reusable installation templates based on registered playbooks.

| Area | In scope (planned) | Out of scope |
|---|---|---|
| Server onboarding | Manual registration with SSH key; connectivity test | Auto-discovery / network scanning |
| Automation | Predefined playbooks from a registry | User-uploaded playbooks, free-form scripts |
| Monitoring | Basic metrics + service status + job status | Full APM, log shipping pipeline |
| Security | RBAC, audit, encrypted secrets, host-key verification | SSO/SAML, HSM, SOC integration (possible later) |
| AI | Proposal-only assistant via approved playbooks (future) | Autonomous remediation, unrestricted tool access |

---

## 9. Success criteria

| Dimension | Target |
|---|---|
| **Functional** | MVP checklist above fully passes in a lab with 1 Master + 3 clients (Ubuntu/Debian/Rocky) |
| **Correctness** | Failed playbooks report failure accurately; no silent partial success at the job level |
| **Security** | No credential or private key is ever returned by an API or written to logs; RBAC enforced server-side; execution allow-listed |
| **Operability** | Master Node can be backed up and restored; jobs survive worker restarts with correct state reconciliation |
| **Maintainability** | Backend and frontend pass lint, typecheck, and tests in CI; docs status labels match code |

---

## 10. Project metadata

| Field | Value |
|---|---|
| Project | ARIBA Linux Automation Manager (ALAM) |
| Repository | https://github.com/aribasoft/ALAM.git |
| Organization | AribaSoft |
| Brand | ARIBA |
| Author | Boni Yeamin |
| License | [Apache License 2.0](../LICENSE); contributions under [CLA.md](../CLA.md) |
| Current stage | Idea & Architecture Planning (`README.md:454`) |

---

## 11. Related documents

- [`PROJECT_AUDIT.md`](PROJECT_AUDIT.md) — what actually exists today
- [`SYSTEM_ARCHITECTURE.md`](SYSTEM_ARCHITECTURE.md) — how the components fit together
- [`TECHNOLOGY_STACK.md`](TECHNOLOGY_STACK.md) — planned stack and version policy
- [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) — milestone plan
