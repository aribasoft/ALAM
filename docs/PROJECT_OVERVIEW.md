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

---

## 7. MVP definition

From `README.md:432-448`:

**First Milestone:** *"Successfully register a remote Ubuntu server, select the LAMP Stack Playbook from the ARIBA dashboard, click Execute, and install Apache, MariaDB, and PHP through the backend."*

MVP acceptance checklist (Planned):

- [ ] One Master Node (Ubuntu Server 24.04 LTS) running backend, worker, database, and dashboard.
- [ ] Administrator can log in with a role that permits execution.
- [ ] Administrator registers one Ubuntu client (hostname, IP, SSH user, SSH key) and passes a connectivity test.
- [ ] The `install_lamp.yml` playbook is registered in the playbook catalog and executes against the client.
- [ ] Job record shows queued → running → succeeded with logs.
- [ ] Audit log records login, node creation, and job execution.

---

## 8. Scope boundaries by capability area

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
| License | **Not yet determined** (`README.md:469`) |
| Current stage | Idea & Architecture Planning (`README.md:454`) |

---

## 11. Related documents

- [`PROJECT_AUDIT.md`](PROJECT_AUDIT.md) — what actually exists today
- [`SYSTEM_ARCHITECTURE.md`](SYSTEM_ARCHITECTURE.md) — how the components fit together
- [`TECHNOLOGY_STACK.md`](TECHNOLOGY_STACK.md) — planned stack and version policy
- [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) — milestone plan
