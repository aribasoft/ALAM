# FEATURE MATRIX — ALAM

> **Status:** Feature reconciliation (factual status as of 2026-12-28).
> **Repository reality:** no backend, frontend, Ansible playbook, deployment file, CI workflow, or test exists yet (evidence: `PROJECT_AUDIT.md`). Therefore **no requirement is IMPLEMENTED or PARTIALLY IMPLEMENTED**; each is **DOCUMENTED / NOT IMPLEMENTED** (vision + design documented, no code) or **PLANNED** (future/deferred item). All verification statuses are **NOT VERIFIED** until code and lab runs exist.
> **Purpose:** reconcile the original product vision (`README.md`; historical archive `idea.md`), the existing design documents, and the seven established ALAM modules including the server operations priorities. Module boundaries and communication: `MODULE_ARCHITECTURE.md`. Milestones: `DEVELOPMENT_ROADMAP.md`.

---

## 1. Status labels

| Label | Meaning in this document |
|---|---|
| **IMPLEMENTED** | Code exists in this repository, works as described, and has passing tests |
| **PARTIALLY IMPLEMENTED** | Some code exists in this repository; gaps are stated |
| **DOCUMENTED / NOT IMPLEMENTED** | Requirement and design are documented in `README.md` / `docs/`; no code exists |
| **PLANNED** | Named in the vision/roadmap for a later milestone; detailed design/code not yet produced |
| **NOT VERIFIED** | Behavior, setting, or command not validated against a running system/lab |

> Canonical label definitions live in `docs/README.md` §Status legend. Older docs use the equivalents `Implemented`, `Partially Implemented`, `Planned`, `Not Yet Verified`.

---

## 2. How to read this matrix

- **Vision source** cites the current `README.md` section (authoritative). `docs/idea.md` is a byte-identical archive of the pre-rewrite README and is consulted only for historical intent; it is not authoritative where it conflicts with `README.md`.
- **Requirement** is an existing product/engineering requirement only. "Approval workflow", "audit history", "host-key verification", "one-click jobs", etc. are already established in `README.md` and `docs/`; nothing new is introduced here.
- **Design baseline** is the existing document that specifies the requirement; no new architecture is proposed.
- **Milestones** use `DEVELOPMENT_ROADMAP.md` (M1–M7, Post-M7).
- **Release scope:**
  - **MVP**: complete first-use flow: run `sudo ./run.sh`, create initial admin, register an Ubuntu server, inspect CPU/RAM/disk metrics, open an authorized browser terminal, and run an allow-listed playbook. `install_lamp.yml` is a M5 catalog feature, not required to prove the core pipeline.
  - **Release scope**: M5–M7 playbooks/governance/operations (P1/P2, after the core milestone pipeline).
  - **Future**: Post-M7 items explicitly deferred in the roadmap.
- **Verification** for every row below is **NOT VERIFIED** because no runnable system exists. A verification column is therefore not repeated per row.

---

## 1A. Revised MVP scope

The MVP is now defined as a complete first-use flow:

1. Run `sudo ./run.sh` on an Ubuntu 24.04 Master Node.
2. ALAM installs dependencies, generates secrets, creates the initial admin, and prints the dashboard URL.
3. Register and verify one Linux client through SSH.
4. View latest CPU, RAM, disk, uptime, OS, network, and service facts.
5. Open an MFA/RBAC-protected browser terminal to the client.
6. Run an allow-listed playbook and view the complete job lifecycle.

`install_lamp.yml` remains an M5 playbook and is not required to prove the core M1–M4 pipeline.

---

## Server operations priorities

The [product priorities](../README.md#7-server-operations-priorities) rank user needs independently of milestone delivery. The proposed [backlog](DEVELOPMENT_PLAN.md#server-operations-backlog) preserves D-01 and the seven module boundaries. Live Terminal maps to MOD-1-F8, Scheduled Automation to MOD-5-F5 and AI Assistant to MOD-7-F4. Backup Manager extends MOD-5-F4 for client servers. M7 retains responsibility for Master Node recovery.

| Feature | Priority | Owner | Work reference | Status |
|---|---|---|---|---|
| Server Bulk Import (CSV) | High | MOD-1 | OPS-01 | PLANNED |
| Live Terminal | High | MOD-1 | M5-T14–T20 | DOCUMENTED / NOT IMPLEMENTED |
| Service Manager | High | MOD-5 | OPS-03 | PLANNED |
| Package Manager | High | MOD-5 | OPS-04 | PLANNED |
| Scheduled Automation | High | MOD-5 | OPS-05 | PLANNED |
| Failed Job Retry | High | MOD-2 | OPS-06 | PLANNED |
| Maintenance Window | High | MOD-5 | OPS-07 | PLANNED |
| Alert Rules | High | MOD-4 | OPS-08 | PLANNED |
| Server Log Viewer | High | MOD-4 | OPS-09 | PLANNED |
| Backup Manager | High | MOD-5 | OPS-10 | PLANNED |
| Server Comparison | Medium | MOD-7 | OPS-11 | PLANNED |
| Configuration Drift Detection | Medium | MOD-5 | OPS-12 | PLANNED |
| File Manager | Medium | MOD-5 | OPS-13 | PLANNED |
| Software Template Builder | Medium | MOD-3 | OPS-14 | PLANNED |
| AI Assistant | Future | MOD-7 | OPS-15 | PLANNED |

## 3. Module summary

| ID | Established module | Vision anchor (`README.md`) | Primary milestones | Code today | Overall status |
|---|---|---|---|---|---|
| MOD-1 | Centralized Linux Server Management (Node Manager) | Key Features → 2. Linux Node Management; Architecture → Master/Client Nodes | M2 (prereq.), M3, M4 (delete guard/consumption) | None | DOCUMENTED / NOT IMPLEMENTED · NOT VERIFIED |
| MOD-2 | Ansible Automation Engine | Key Features → 3. Ansible Playbook Library, 4. One-Click Automation, 5. Execution History | M1 (skeleton), M4 | None | DOCUMENTED / NOT IMPLEMENTED · NOT VERIFIED |
| MOD-3 | Application Installation Manager | Key Features → 3. Playbook Library (install playbooks); Initial MVP | M4 (first E2E install `install_git`), M5 | None | DOCUMENTED / NOT IMPLEMENTED · NOT VERIFIED |
| MOD-4 | Server Monitoring | Key Features → 1. Centralized Dashboard, 6. Infrastructure Monitoring; Technology Stack (Prometheus + Grafana) | M3 (on-demand facts/summary), M6 | None | DOCUMENTED / NOT IMPLEMENTED · NOT VERIFIED |
| MOD-5 | Configuration Management | Key Features → 3. Playbook Library (updates, users, SSH, backup); Development Roadmap → Phase 6 (scheduled automation, automated backups) | M5; scheduled automation M6+ (PLANNED) | None | DOCUMENTED / NOT IMPLEMENTED · NOT VERIFIED |
| MOD-6 | Security & Audit Management | Security; Development Roadmap → Phase 5, Phase 6 (Wazuh) | M1–M4, M6, M7; Wazuh Post-M7 | None | DOCUMENTED / NOT IMPLEMENTED · NOT VERIFIED |
| MOD-7 | Multi-Server Administration | Tagline "One Master. Multiple Servers."; Architecture; Development Roadmap → Phase 6 / AI vision; Initial MVP (3 client nodes) | M3, M4, M7; AI fleet flow Post-M7 | None | DOCUMENTED / NOT IMPLEMENTED · NOT VERIFIED |

**Repository evidence for "None":** `backend/`, `frontend/`, `ansible/`, `deployment/`, `scripts/`, and `tests/` do not exist (see `PROJECT_AUDIT.md`).

---

## 4. Module detail

### MOD-1 — Centralized Linux Server Management (Node Manager)

**Purpose:** register, verify, organize, and inventory Linux servers over SSH so they can be targeted by automation and monitored centrally.

| ID | Requirement | Vision source | Design baseline | Milestone | Status | Release |
|---|---|---|---|---|---|---|
| MOD-1-F1 | Register, update, disable, and remove Linux servers (name, hostname, IP, SSH port/user, group, tags) | `README.md` → Key Features 2. Linux Node Management | `LINUX_SERVER_MANAGEMENT.md` §§2, 5; `DATABASE_DESIGN.md`; tasks M3-T01/T04/T05 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP (node registration) |
| MOD-1-F2 | Test SSH connectivity (TCP, key auth, host key, `python3`, sudo availability; timeout; latency/error) | `README.md` → Key Features 2 ("Test SSH connectivity") | `LINUX_SERVER_MANAGEMENT.md` §3.3; M3-T06 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-1-F3 | Host-key fingerprint confirmation and verification; mismatch blocks connection and is audited | `README.md` → Security ("Encrypted communication") | `LINUX_SERVER_MANAGEMENT.md` §3.2; `SECURITY_ARCHITECTURE.md`; M3-T07 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-1-F4 | SSH credentials: key-based auth, write-only API, envelope-encrypted at rest, rotation/re-encryption | `README.md` → Security ("SSH key-based authentication", "Secure credential storage") | `LINUX_SERVER_MANAGEMENT.md` §3.1; `CONFIGURATION.md`; M3-T02/T03 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-1-F5 | Node groups/tags and target resolution (node IDs ∪ group nodes, disabled excluded, deduplicated) | `README.md` → Key Features 2 ("Organize servers into groups") | `LINUX_SERVER_MANAGEMENT.md` §6; M3-T01/T08 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP (single-target flow uses it; groups release scope) |
| MOD-1-F6 | On-demand inventory collection via read-only playbooks `system_info.yml` / `disk_report.yml` → `NodeSnapshot` | `README.md` → Key Features 3 (playbook table), 6 (OS/CPU/RAM/disk/uptime/network/services info) | `LINUX_SERVER_MANAGEMENT.md` §4; M3-T09 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP (basic inventory; shared with MOD-4) |
| MOD-1-F7 | Dashboard node totals/status computed from stored node state | `README.md` → Key Features 1 ("Total registered… Online and offline server status") | `LINUX_SERVER_MANAGEMENT.md` §7; M3-T10 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP (presented by MOD-4) |
| MOD-1-F8 | Policy-controlled browser terminal: open/resize/input/close SSH/PTY session, host-key verify, timeout, reconnect, and audit | README browser-terminal plan | `SYSTEM_ARCHITECTURE.md`, `LINUX_SERVER_MANAGEMENT.md`, `SECURITY_ARCHITECTURE.md`, M5-T14..T20 | M5 | DOCUMENTED / NOT IMPLEMENTED | MVP (M5) |
| MOD-1-F9 | Latest node resource snapshot: CPU, load, RAM, disk, uptime, OS/kernel, network, process count, services | README live-node-information plan | `LINUX_SERVER_MANAGEMENT.md`, `MONITORING_AND_LOGGING.md`, M3-T09/M6-T01 | M3/M6 | DOCUMENTED / NOT IMPLEMENTED | MVP |

- **Actual source-code state:** none. No models, encryption service, probe backend, serializers/views, frontend pages, or playbook files exist.
- **Missing implementation:** `Node`, `NodeGroup`, `SshCredential`, `NodeSnapshot` models; AES-GCM envelope encryption + rotation command; validators; RBAC-scoped CRUD API with delete guard for active jobs; SSH probe + host-key flow; target resolution service; `system_info.yml`/`disk_report.yml`; dashboard summary endpoint; React node/group screens.
- **Dependencies:** M1 platform; MOD-6 (RBAC, audit, auth) from M2; client preparation (dedicated SSH account, sudo, Python) per `INSTALLATION_GUIDE.md`; `ALAM_MASTER_KEY`.
- **Acceptance criteria** (from `DEVELOPMENT_ROADMAP.md` M3 and `LINUX_SERVER_MANAGEMENT.md` §9):
  - [ ] Node/group CRUD via API and UI; invalid hostname/IP/port rejected with field errors.
  - [ ] Private key never returned/logged; stored ciphertext only; wrong master key fails closed.
  - [ ] Connection test returns success/failure, latency, checks, error within timeout; host-key mismatch blocks and audits.
  - [ ] Inventory stores OS, CPU, RAM, disk, uptime for Ubuntu 24.04 and one RHEL-family host.
  - [ ] Inventory injection (`\n`, `=`, `#`, spaces) rejected in identifiers.
  - [ ] Deleting a node with active jobs returns 409; disabled nodes excluded from targets.
  - [ ] Dashboard shows accurate node totals/status.

---

### MOD-2 — Ansible Automation Engine

**Purpose:** the single execution path for one-click automation — registered playbooks, validated parameters, asynchronous Celery + Ansible Runner execution, complete job history, timeout/cancellation.

| ID | Requirement | Vision source | Design baseline | Milestone | Status | Release |
|---|---|---|---|---|---|---|
| MOD-2-F1 | Centralized predefined playbook library as a server-side registry: catalog sync, hash versioning, admin enable only, path allow-list | `README.md` → Key Features 3. Ansible Playbook Library | `ANSIBLE_AUTOMATION.md` §4; M4-T01/T02 | M4 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-2-F2 | Typed playbook parameters and risk levels; disabled/unknown playbooks and invalid params rejected and audited | `README.md` → Key Features 3; Security ("Restricted automation operations") | `ANSIBLE_AUTOMATION.md` §§2–4; M4-T03, M5-T11 | M4/M5 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-2-F3 | One-click execution: select server → playbook → review → Execute → backend triggers Ansible Runner → SSH → results in dashboard | `README.md` → Key Features 4. One-Click Automation | `SYSTEM_ARCHITECTURE.md` §7.3; `ANSIBLE_AUTOMATION.md` §5; M4-T04/T05/T06 | M4 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-2-F4 | Job lifecycle/state machine (`queued`→`running`→`succeeded`/`failed`/`cancelled`; `pending_approval` and `rejected` added M6), atomic claim, stale-job reconciler, timeout | `README.md` → Security ("Execution timeout and cancellation") | `ANSIBLE_AUTOMATION.md` §5.1; `SYSTEM_ARCHITECTURE.md` §10; M4-T06/T08, M6-T04 | M4 (approval hook M6) | DOCUMENTED / NOT IMPLEMENTED | MVP (approval hook release scope) |
| MOD-2-F5 | Cancellation: cancel queued/running job; terminate runner process group | `README.md` → Security ("Execution timeout and cancellation") | `ANSIBLE_AUTOMATION.md` §5.2; M4-T07 | M4 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-2-F6 | Execution history and reports: job ID, playbook, target(s), status, start/completion time, stdout/stderr, per-host results; logs capped, redacted, text-only viewer | `README.md` → Key Features 5. Execution History | `ANSIBLE_AUTOMATION.md` §6; `MONITORING_AND_LOGGING.md` §3; M4-T06/T09/T12 | M4 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-2-F7 | Frontend Playbook Library, job launch dialog (target picker + parameter form), Jobs history, Job detail with polling/log viewer | `README.md` → Key Features 3–5 | `SYSTEM_ARCHITECTURE.md` §6; `ANSIBLE_AUTOMATION.md`; M4-T12/T13 | M4 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-2-F8 | Catalog content of all 12 playbooks (files supplied by MOD-1/MOD-3/MOD-5; engine owns metadata/registration only) | `README.md` → Key Features 3 (12 playbooks) | `ANSIBLE_AUTOMATION.md` §3; M4-T11, M5 | M4/M5 | DOCUMENTED / NOT IMPLEMENTED | MVP (`install_lamp`) to release scope (all 12) |
| — | Non-goal/constraint: no arbitrary web shell or free-form command execution; registered playbooks only | `README.md` → Security; `PROJECT_OVERVIEW.md` §5 | `ANSIBLE_AUTOMATION.md` §2; `SYSTEM_ARCHITECTURE.md` §8 | M4 | DOCUMENTED / NOT IMPLEMENTED | Invariant from MVP |

- **Actual source-code state:** none. No `ansible/` directory, `Playbook`/job models, Celery task, runner backend, or Playbook/Jobs UI exists.
- **Missing implementation:** `Playbook`, `ExecutionJob`, `JobTarget`, `JobLog` models; catalog sync command; JSON-schema parameter validation; `ExecutionBackend` + `AnsibleRunnerBackend`; generated inventory/known_hosts; Celery `execute_job`; cancellation; reconciler; jobs/logs API; audit events; frontend pages.
- **Dependencies:** M1 (Django, Celery, Redis, Ansible skeleton); MOD-1 (nodes, credentials, target resolution); MOD-6 (RBAC/audit, approval from M6); playbook content from MOD-1/MOD-3/MOD-5.
- **Acceptance criteria** (from `DEVELOPMENT_ROADMAP.md` M4 and `ANSIBLE_AUTOMATION.md` §10):
  - [ ] Catalog sync creates/updates records; new playbooks disabled until enabled; path traversal impossible.
  - [ ] Operator launches an enabled playbook on resolved target(s); job transitions and per-host results/logs are persisted.
  - [ ] Disabled/unknown playbook and invalid params rejected and audited.
  - [ ] Worker crash leaves recoverable state via reconciler; double-claim impossible.
  - [ ] Cancellation terminates runner process group and final state is `cancelled`; timeout enforced.
  - [ ] Per-host failure makes the job `failed`.
  - [ ] Secrets/keys never appear in logs, API responses, or DB plaintext.
  - [ ] `install_git.yml` verified idempotent (`changed=0` second run) on Ubuntu 24.04 lab VM.

---

### MOD-3 — Application Installation Manager

**Purpose:** predefined software installation playbooks (LAMP, Nginx, Docker, Git) exposed through the MOD-2 catalog and one-click workflow. There is no separate installer engine and no additional software catalog beyond the 12 documented playbooks.

| ID | Requirement | Vision source | Design baseline | Milestone | Status | Release |
|---|---|---|---|---|---|---|
| MOD-3-F1 | `install_lamp.yml` — install Apache, MariaDB, PHP (params incl. secret DB root password) | `README.md` → Key Features 3 (playbook table); M5 catalog | `ANSIBLE_AUTOMATION.md` §3; M5-T04 | M5 | DOCUMENTED / NOT IMPLEMENTED | M5 catalog (optional demo) |
| MOD-3-F2 | `install_nginx.yml` — install and configure Nginx | `README.md` → Key Features 3 | `ANSIBLE_AUTOMATION.md` §3; M5-T03 | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-3-F3 | `install_docker.yml` — install Docker Engine | `README.md` → Key Features 3 | `ANSIBLE_AUTOMATION.md` §3; M5-T05 | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-3-F4 | `install_git.yml` — install Git (first end-to-end installation playbook) | `README.md` → Key Features 3 | `ANSIBLE_AUTOMATION.md` §3; M4-T11, M5-T02 | M4 (E2E validation), M5 (finalize) | DOCUMENTED / NOT IMPLEMENTED | MVP pipeline validation |
| MOD-3-F5 | Shared installation rules: typed params, risk metadata, idempotency, Debian/RHEL family handling, no `curl \| bash`, lint/syntax CI, per-playbook docs | `README.md` → Key Features 3; Technology Stack | `ANSIBLE_AUTOMATION.md` §§2, 3.2; M5-T10/T12/T13 | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |

- **Actual source-code state:** none. No `ansible/playbooks/`, roles, parameter schemas, or lab verification records exist.
- **Missing implementation:** all four install playbooks; shared roles; risk/OS metadata registration; CI lint/syntax gates; Ubuntu 24.04 + Rocky/AlmaLinux 9 lab verification and idempotency evidence.
- **Dependencies:** MOD-2 execution pipeline (M4) and catalog schema; MOD-1 target nodes; MOD-6 RBAC (and approval for High-risk `install_lamp` once M6 lands).
- **MVP/future boundary:** `install_lamp.yml` is an optional demonstration; Nginx, Docker, and Git are in the catalog/release scope. Apache/MariaDB/PHP are inside LAMP; "databases/packages" in `PROJECT_OVERVIEW.md` refer to LAMP components and `install_git` — no generic package-manager playbook is defined, and none is invented here. Additional installers would be new registered playbooks, not a new module.
- **Acceptance criteria** (from `DEVELOPMENT_ROADMAP.md` M5 and `ANSIBLE_AUTOMATION.md` §10):
  - [ ] All playbooks exist, pass `ansible-lint`, `yamllint`, and `ansible-playbook --syntax-check`.
  - [ ] `install_lamp` verified in the isolated M5 lab and through ALAM with M6 approval. `install_nginx`, `install_docker`, `install_git` verified through the ALAM job pipeline on Ubuntu 24.04; Nginx/Docker/Git also on Rocky/AlmaLinux 9 (or explicit unsupported-distro failure).
  - [ ] Second run reports `changed=0` for each verified playbook.
  - [ ] Secret parameters (`mariadb_root_password`) marked `no_log` and absent from logs/API.
  - [ ] Risk levels and parameter schemas registered in the catalog.

---

### MOD-4 — Server Monitoring

**Purpose:** make node health and job activity visible in the centralized dashboard, with optional Prometheus/Grafana integration and notifications. It consumes node/job data owned by MOD-1/MOD-2; it does not invent a separate command channel.

| ID | Requirement | Vision source | Design baseline | Milestone | Status | Release |
|---|---|---|---|---|---|---|
| MOD-4-F1 | Centralized dashboard: total nodes, online/offline status, CPU/RAM/disk utilization, recent automation activities, success/fail job statistics | `README.md` → Key Features 1. Centralized Dashboard | `LINUX_SERVER_MANAGEMENT.md` §7; M3-T10 (summary), M4/M6 (recent jobs/stats) | M3 (minimal), M4/M6 | DOCUMENTED / NOT IMPLEMENTED | MVP (counts/status/snapshot); job stats release scope |
| MOD-4-F2 | Host facts on demand: availability, CPU, RAM, disk, uptime, network info, OS info, running services | `README.md` → Key Features 6. Infrastructure Monitoring | `LINUX_SERVER_MANAGEMENT.md` §4; M3-T09 (snapshot), M6 (periodic/services) | M3, M6 | DOCUMENTED / NOT IMPLEMENTED | MVP (on-demand snapshot); services/periodic release scope |
| MOD-4-F3 | Periodic node health checks and `online`/`offline` transitions; each transition audited once; dashboard reflects live status | `README.md` → Key Features 6 ("Server availability") | `MONITORING_AND_LOGGING.md` §6; M6-T01 | M6 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-4-F4 | Periodic inventory refresh (Celery beat, configurable interval) | `README.md` → Key Features 6 | `LINUX_SERVER_MANAGEMENT.md` §4; M6 | M6 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-4-F5 | Prometheus `/metrics` endpoint (restricted) + scrape config + Grafana dashboards + alert rules — optional stack, not required for core operation | `README.md` → Technology Stack ("Monitoring: Prometheus + Grafana"); Development Roadmap Phase 6 | `MONITORING_AND_LOGGING.md` §5; M6-T02/T03 | M6 | DOCUMENTED / NOT IMPLEMENTED | Release scope (optional) |
| MOD-4-F6 | Notifications: in-app (+ optional email) for job finished/failed, approval requested, node offline | `README.md` → Key Features 1/5/6 (activity/status visibility); roadmap M6 | `MONITORING_AND_LOGGING.md` §7; M6-T05/T06 | M6 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-4-F7 | Security dashboards: failed logins, job failure rate (security event monitoring overlaps MOD-6; Wazuh deferred there) | `README.md` → Security ("Complete audit logging"); Development Roadmap Phase 6 | `MONITORING_AND_LOGGING.md` §§5.3, 8; M6 | M6 | DOCUMENTED / NOT IMPLEMENTED | Release scope |

- **Actual source-code state:** none. No `monitoring` app, dashboard page, `/metrics`, Prometheus/Grafana config, notification model, or beat schedules exist.
- **Missing implementation:** dashboard summary + live health endpoints; periodic health/refresh tasks; `/metrics` + metric instrumentation; `deployment/` Grafana JSON/alert rules; notification model/UI/email adapter; security dashboard.
- **Dependencies:** MOD-1 (node state, SSH probe, snapshots); MOD-2 (jobs for activity/statistics, Celery beat); MOD-6 (audit events, RBAC); Prometheus/Grafana optional in M6.
- **MVP/future boundary:** on-demand facts + node/status counts at M3 are MVP scope; periodic monitoring, Prometheus/Grafana, notifications, and security dashboards are M6 release scope. **No custom historical time-series store is defined**; historical/trend dashboards rely on the optional Prometheus/Grafana stack. CPU/RAM/disk values in the core dashboard are the latest stored snapshot, not a time series.
- **Acceptance criteria** (from `DEVELOPMENT_ROADMAP.md` M3/M6):
  - [ ] Dashboard shows accurate total/online/offline counts and latest collected metrics from DB.
  - [ ] `offline`/`online` transitions detected once and audited once; dashboard updates.
  - [ ] `/metrics` requires auth or is network-restricted; Prometheus scrapes it; at least one Grafana dashboard imports cleanly.
  - [ ] Notifications appear for job failure and approval request (and node offline).
  - [ ] Security dashboards show failed logins and job failure rate.

---

### MOD-5 — Configuration Management

**Purpose:** maintain client server configuration through predefined, idempotent playbooks (system/security updates, users, SSH hardening, configuration backup), with scheduled automation deferred as a future capability. Configuration Drift Detection is planned under OPS-12.

| ID | Requirement | Vision source | Design baseline | Milestone | Status | Release |
|---|---|---|---|---|---|---|
| MOD-5-F1 | `update_system.yml` (package updates) and `security_update.yml` (security updates) | `README.md` → Key Features 3 (playbook table) | `ANSIBLE_AUTOMATION.md` §3; M5-T06 | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-5-F2 | User management: `create_user.yml` (username, groups, optional SSH key) and `disable_user.yml` | `README.md` → Key Features 3; Development Roadmap Phase 4 ("User Management") | `ANSIBLE_AUTOMATION.md` §3; M5-T07 | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-5-F3 | SSH security configuration: `configure_ssh.yml` (port, permit root login, password auth; critical lockout risk; fail-safe confirm parameter) | `README.md` → Key Features 3 ("Configure SSH security") | `ANSIBLE_AUTOMATION.md` §§3, 3.2; M5-T08 | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-5-F4 | Server configuration backup: `server_backup.yml` (backup dir, retention) — distinct from Master Node backup/restore (M7 platform operations) | `README.md` → Key Features 3 (playbook table) | `ANSIBLE_AUTOMATION.md` §3; M5-T09; `BACKUP_AND_RECOVERY.md` (Master Node scope) | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-5-F5 | Scheduled automation: `Schedule` model (cron-like schedule, playbook, targets, params, enabled, last/next run), Celery beat enqueue, one active job per `(schedule, target)`, same safety/audit rules | `README.md` → Development Roadmap Phase 6 ("Scheduled automation", "Automated backups") | `ANSIBLE_AUTOMATION.md` §8 ("M6+", model planned); roadmap Post-Milestone table | M6+ (timing open) | PLANNED | Future |
| MOD-5-F6 | Configuration playbook quality: typed params, risk levels, `no_log` for secrets, idempotency, lint/syntax CI, per-playbook security review | `README.md` → Key Features 3; Security | `ANSIBLE_AUTOMATION.md` §§2, 3.2; M5-T10/T12/T13 | M5 | DOCUMENTED / NOT IMPLEMENTED | Release scope |

- **Actual source-code state:** none. No configuration playbooks, `Schedule` model, beat schedule, or API/UI exist.
- **Missing implementation:** six configuration playbooks + params/risk metadata; fail-safe SSH playbook verification; CI lint; lab idempotency matrix; `Schedule` model/API/UI/beat integration (PLANNED).
- **Dependencies:** MOD-2 execution pipeline (all configuration changes go through it); MOD-1 nodes/targets; MOD-6 RBAC, approval workflow, audit (`configure_ssh`, `create_user`, `disable_user` are High/Critical and approval-gated once M6 lands).
- **MVP/future boundary:** M5 configuration playbooks are post-core release scope; scheduled automation and scheduled backups are future (PLANNED). "Maintain configurations" in the vision is delivered through these one-click playbooks; OPS-12 extends this scope with baseline comparisons.
- **Acceptance criteria** (from `DEVELOPMENT_ROADMAP.md` M5 and `ANSIBLE_AUTOMATION.md` §10):
  - [ ] All configuration playbooks pass lint/syntax checks and are registered via catalog sync.
  - [ ] Verified on Ubuntu 24.04 and Rocky/AlmaLinux 9 (or explicit unsupported-distro failure); idempotent (`changed=0`) on second run.
  - [ ] `configure_ssh.yml` is marked `critical` and fails safe (never disables current access without explicit confirm parameter).
  - [ ] `create_user`/`disable_user` reject invalid usernames.
  - [ ] Secret-handling tasks use `no_log`; no untrusted shell interpolation.
  - [ ] (Future) Scheduled runs reuse the same job pipeline, approval/RBAC, audit, and overlap lock.

---

### MOD-6 — Security & Audit Management

**Purpose:** protect the control plane and every state-changing action through authentication, RBAC, encrypted credentials, restricted execution, approval gating, complete audit logging, and hardening.

| ID | Requirement | Vision source | Design baseline | Milestone | Status | Release |
|---|---|---|---|---|---|---|
| MOD-6-F1 | Administrator authentication, JWT access/refresh rotation + blacklist, logout, `/auth/me/`, login rate limiting | `README.md` → Security ("Administrator authentication", "Encrypted communication") | `AUTHENTICATION_AND_RBAC.md`; M2-T03/T04/T05 | M2 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-6-F2 | RBAC roles Admin/Operator/Viewer with server-side default-deny permission matrix; user management with last-admin guard and self-elevation block | `README.md` → Security ("Role-Based Access Control (RBAC)") | `AUTHENTICATION_AND_RBAC.md`; M2-T03/T06 | M2 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-6-F3 | TOTP MFA enrollment/verify/recovery codes; replay protection; Admin enforcement in M6 | `README.md` → Security ("Multi-Factor Authentication (MFA)") | `AUTHENTICATION_AND_RBAC.md`; M2-T08, M6-T07 | M2 (enroll/verify), M6 (enforce) | DOCUMENTED / NOT IMPLEMENTED | MVP (basic MFA); enforcement release scope |
| MOD-6-F4 | Secure credentials/transport: envelope-encrypted SSH keys, write-only API, host-key verification, SSH key auth, dedicated automation accounts, least-privilege sudo, HTTPS/TLS | `README.md` → Security; Architecture → Client Nodes | `SECURITY_ARCHITECTURE.md`; `LINUX_SERVER_MANAGEMENT.md` §3; `INSTALLATION_GUIDE.md`; M1/M2/M3/M7 | M2–M4, M7 | DOCUMENTED / NOT IMPLEMENTED | MVP (control-plane controls); release scope (client hardening verification) |
| MOD-6-F5 | Restricted automation operations: allow-listed registered playbooks only, typed params, no arbitrary web shell, unprivileged runner, `--limit` to resolved targets, no untrusted shell interpolation | `README.md` → Security ("Restricted automation operations") | `ANSIBLE_AUTOMATION.md` §2; `SYSTEM_ARCHITECTURE.md` §8; M4 | M4 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-6-F6 | Playbook execution approval: `high`/`critical` risk playbooks require `pending_approval`; approve/reject API+UI; creator cannot approve own job; rejection terminal; audited | `README.md` → Security ("Playbook execution approval") | `ANSIBLE_AUTOMATION.md` §§3, 5.1; M6-T04; ADR-005 | M6 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-6-F7 | Execution timeout and cancellation | `README.md` → Security ("Execution timeout and cancellation") | `ANSIBLE_AUTOMATION.md` §5.2; M4-T06/T07 | M4 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-6-F8 | Complete audit logging: append-only `AuditEvent` for auth/user/node/playbook/job/approval/system events + filtered read API | `README.md` → Security ("Complete audit logging") | `MONITORING_AND_LOGGING.md` §4; `DATABASE_DESIGN.md`; M2-T07, M4-T09, M6-T04 | M2 (core), M4/M6 (all event categories) | DOCUMENTED / NOT IMPLEMENTED | MVP (core events); release scope (all events) |
| MOD-6-F9 | Security hardening & supply chain: CSP/HSTS/security headers, CI secret scan + dependency audit, security checklist sign-off, `SECURITY.md` disclosure channel | `README.md` → Security | `SECURITY_ARCHITECTURE.md`; `SECURITY_CHECKLIST.md`; M1, M6-T08, M7-T09/T10 | M1, M6, M7 | DOCUMENTED / NOT IMPLEMENTED | Release scope |
| MOD-6-F10 | Security event monitoring / Wazuh integration (audit/auth logs shipped for correlation; no control path from Wazuh into ALAM execution) | `README.md` → Development Roadmap Phase 6 ("Wazuh security integration") | `MONITORING_AND_LOGGING.md` §8 | Post-M7 | PLANNED | Future |

- **Actual source-code state:** none. No `authentication`/`audit` apps, permission classes, audit model, MFA, approval workflow, CI security gates, or `SECURITY.md` exist.
- **Missing implementation:** custom user/roles/permission classes; token endpoints + throttling; MFA; audit model/service/API; encrypted credential integration; approval model/API/UI; security headers; CI gates; hardening verification; approval self-check rules; Wazuh integration (future).
- **Dependencies:** all modules depend on MOD-6; approval workflow depends on MOD-2 job state machine (M4); audit read API depends on M2; MFA enforcement depends on M2-T08; Wazuh depends on post-M7 decision.
- **MVP/future boundary:** auth/RBAC/audit/encrypted credentials/restricted ops/timeout-cancel are MVP core (M1–M4). Approval workflow, Admin MFA enforcement, CSP/HSTS, and full security dashboards are M6 release scope. Wazuh is Post-M7 (PLANNED).
- **Reconciliation note:** `install_lamp.yml` (High risk) and `create_user`/`disable_user` (High), `configure_ssh` (Critical) fall under approval gating only when M6-T04 lands; before M6 demos use ungated playbooks only per D-13. This is an intentional milestone sequence, not a duplicate approval feature.
- **Acceptance criteria** (from `DEVELOPMENT_ROADMAP.md` M2/M4/M6/M7):
  - [ ] Token lifecycle, rotation, reuse rejection, logout blacklist, rate limit pass automated tests.
  - [ ] Role matrix enforced on every endpoint (Viewer 403 on mutations; Operator blocked from user/playbook management); deactivation revokes access; last-admin guard.
  - [ ] MFA enroll/login verify works; TOTP replay rejected; recovery code single-use; Admin enforcement policy active.
  - [ ] Audit rows for all catalogued events with actor/IP/timestamp; no update/delete path.
  - [ ] No password/hash/token/MFA secret/SSH key in logs or API responses.
  - [ ] Approval: high/critical jobs enter `pending_approval`; self-approval blocked; approval→queued; rejection terminal; audited.
  - [ ] CSP/HSTS/security headers verified; dependency audit clean or accepted; all `SECURITY_CHECKLIST.md` items resolved or accepted with rationale.

---

### MOD-7 — Multi-Server Administration

**Purpose:** the cross-cutting capability to administer a fleet from one Master Node — groups/target resolution, multi-target jobs with per-host results, and (post-M7) AI-proposed fleet actions. It is delivered through MOD-1/MOD-2/MOD-6, not a separate execution engine or Django app.

| ID | Requirement | Vision source | Design baseline | Milestone | Status | Release |
|---|---|---|---|---|---|---|
| MOD-7-F1 | One Master Node manages multiple Linux client nodes over SSH without a client agent; supported distros Ubuntu/Debian/Rocky/AlmaLinux/RHEL-compatible; MVP target 1 Master + 3 clients | `README.md` → Architecture (Master Node, Client Nodes), Initial MVP | `SYSTEM_ARCHITECTURE.md` §1–2; `INSTALLATION_GUIDE.md`; M3/M4 lab validation | M3–M4, M7 | DOCUMENTED / NOT IMPLEMENTED | MVP |
| MOD-7-F2 | Organize servers into groups/tags; resolve targets for a job as explicit node IDs ∪ selected groups (disabled excluded, deduplicated) | `README.md` → Key Features 2; Tagline "One Master. Multiple Servers." | `LINUX_SERVER_MANAGEMENT.md` §6; M3-T08 | M3 | DOCUMENTED / NOT IMPLEMENTED | MVP baseline; groups release scope |
| MOD-7-F3 | Multi-target execution: one `ExecutionJob` → 1..N `JobTarget` rows, Ansible executed once with `limit` = all resolved targets, per-host results preserved, any host failure → job `failed`, dangerous operations sequential by default | `README.md` → One Master. Multiple Servers.; Key Features 4 | `ANSIBLE_AUTOMATION.md` §7; ADR-006; M4 job model | M4 | DOCUMENTED / NOT IMPLEMENTED | Release scope (design baseline; MVP E2E uses one target) |
| MOD-7-F4 | Multi-server / fleet automation at scale (e.g., "Install Docker on all Ubuntu servers") — natural-language request mapped to an approved playbook, targets, and parameters, then human approval | `README.md` → AI-Powered Automation — Future Vision; Development Roadmap Phase 6 ("Multi-server automation") | `SYSTEM_ARCHITECTURE.md` §13; README AI steps; approval via MOD-6; target filter via MOD-1/MOD-7 | Post-M7 | PLANNED | Future |
| MOD-7-F5 | Scale validation: multi-user, multi-server load (20 nodes / 100 jobs seeded, 3 workers; list/dashboard performance; no N+1) | `README.md` → Initial MVP (3 clients); Development Roadmap; `PROJECT_OVERVIEW.md` §9 success criteria | `DEVELOPMENT_ROADMAP.md` M7; `DEVELOPMENT_PLAN.md` M7-T06 | M7 | DOCUMENTED / NOT IMPLEMENTED | Release scope |

- **Actual source-code state:** none. No node/group models, target resolution, multi-target job model, lab fleet, or AI assistant exist.
- **Missing implementation:** groups/tags + target resolution (MOD-1); N-target job model and per-host aggregation (MOD-2); fleet lab validation (1 Master + 3 clients; scale seed); future AI assistant service (Post-M7).
- **Dependencies:** MOD-1 (inventory/groups/SSH), MOD-2 (jobs/runner), MOD-6 (RBAC/approval/audit), M7 scale/perf pass; AI depends on M7 + approval workflow.
- **MVP/future boundary:** initial MVP flow describes selecting "a registered Linux server"; the data model already supports 1..N `JobTarget` rows, and group-based multi-target jobs are part of the M4 design baseline. Fleet-scale automation and AI-driven multi-server selection remain Post-M7 (PLANNED). Multi-Master/HA, SSO/SAML, multi-tenant SaaS are explicit non-goals (`PROJECT_OVERVIEW.md` §5; roadmap Post-Milestone table) and are not requirements here.
- **Acceptance criteria** (from `DEVELOPMENT_ROADMAP.md` M3/M4/M7):
  - [ ] Target resolution returns the deduplicated union of node IDs and group nodes, excluding disabled nodes.
  - [ ] A single job can execute across multiple targets and store per-host status/results; any failed host marks the job failed.
  - [ ] 1 Master + 3 client nodes (Ubuntu + Debian/RHEL-family) register, test, and execute a playbook in the lab.
  - [ ] Scale test: 20 nodes / 100 jobs seeded; list/dashboard endpoints have no N+1 and remain responsive.
  - [ ] (Future) AI-proposed fleet request selects matching registered nodes, an approved playbook, and parameters; it cannot bypass approval, allow-list, host-key verification, or RBAC.

---

## 5. Module ownership and overlap rules

Overlaps exist only as **shared consumption**; features are not duplicated across modules.

| Module | Owns (design) | Reads / consumes | Must not |
|---|---|---|---|
| MOD-1 Node Manager | `Node`, `NodeGroup`, `SshCredential`, `NodeSnapshot`; SSH probe; `system_info.yml`/`disk_report.yml` content | Auth/audit contract (MOD-6) | Execute state-changing playbooks or arbitrary commands |
| MOD-2 Ansible Automation Engine | `Playbook` metadata/catalog sync, parameter schemas; `ExecutionJob`, `JobTarget`, `JobLog`; runner backend; job API/UI | Node/credential services (MOD-1); RBAC/audit/approval policy (MOD-6); playbook files (MOD-1/3/5) | Own software catalog content or bypass MOD-6 gates |
| MOD-3 Application Installation Manager | `install_lamp`, `install_nginx`, `install_docker`, `install_git` playbook content + params | MOD-2 pipeline; MOD-1 targets; MOD-6 approval for High-risk installs | Implement its own executor or expose shell/raw playbook paths |
| MOD-4 Server Monitoring | Dashboard aggregation/read API, health schedules (M6), `/metrics` + optional Prometheus/Grafana config, Notification records (M6) | Node snapshots/status (MOD-1), job records (MOD-2), audit events (MOD-6) | SSH directly for ad-hoc commands or become source of truth for node/job state |
| MOD-5 Configuration Management | `update_system`, `security_update`, `create_user`, `disable_user`, `configure_ssh`, `server_backup` content + params; planned `Schedule` model (M6+) | MOD-2 pipeline; MOD-1 targets; MOD-6 approval/audit | Run outside the job pipeline or automatically remediate drift |
| MOD-6 Security & Audit Management | User/Role/MFA, token/auth APIs, permission matrix, `AuditEvent`, `JobApproval` policy, security headers, CI/hardening, `SECURITY.md` | Job/node/playbook events emitted by all modules | Execute playbooks or hold SSH credential plaintext beyond encrypted storage |
| MOD-7 Multi-Server Administration | Cross-cutting: target selection/group resolution (with MOD-1), N-target job model (with MOD-2), fleet lab/scale validation, future AI target selection | MOD-1, MOD-2, MOD-6 | Add a parallel job runner, separate target store, or autonomous action path |

---

## 6. Reconciliation notes and gaps

1. **MVP scope.** D-01 requires the M5 terminal and M7 installer. The first-use test can use a read-only playbook or install_git.yml. LAMP remains in the M5 catalog.
2. **Approval gate timing.** `install_lamp.yml`, `create_user.yml`, `disable_user.yml` (High) and `configure_ssh.yml` (Critical) require approval per `ANSIBLE_AUTOMATION.md` §3, implemented at M6. D-13 disables gated submissions before M6.
3. **Scheduled automation.** The M6+ model outline in ANSIBLE_AUTOMATION.md §8 informs OPS-05. The proposed delivery window is after M7.
4. **Multi-server scope.** Original Phase 6 listed "Multi-server automation"; the current design baseline already supports 1..N `JobTarget` rows (M4, ADR-006). Fleet-scale and AI-driven multi-server selection remain Post-M7. The MVP flow uses one target; group-targeted multi-target jobs belong to MOD-7 via MOD-2.
5. **Monitoring data model.** CPU/RAM/disk/uptime dashboard values come from stored snapshots (`NodeSnapshot`) collected by read-only playbooks. Prometheus/Grafana can provide historical trends and alerts in M6. OPS-08 adds configurable dashboard rules; no custom time-series schema is defined, and none is invented here.
6. **M5 naming.** The milestone name "Software Installation Automation" covers playbooks owned by two modules: MOD-3 (`install_*`) and MOD-5 (updates/users/SSH/backup); `system_info`/`disk_report` belong to MOD-1 inventory and are finalized in M5. The milestone is unchanged; `DEVELOPMENT_ROADMAP.md` now shows the module mapping.
7. **Historical archive.** `docs/idea.md` line references and Phase names are historical; this matrix uses current `README.md` section names and the canonical docs set.
8. **Repository-only blockers:** license resolved (Apache-2.0 with individual/corporate CLA); no `SECURITY.md` channel yet (tracked by M1-T02/M7-T09); no source code or tests.

---

## 7. Related documents

- [`MODULE_ARCHITECTURE.md`](MODULE_ARCHITECTURE.md) — how the seven modules communicate, own data, and enforce boundaries
- [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) — M1–M7 milestones and module mapping
- [`DEVELOPMENT_PLAN.md`](DEVELOPMENT_PLAN.md) — task IDs referenced above
- [`PROJECT_AUDIT.md`](PROJECT_AUDIT.md) — evidence that no code exists
- [`PROJECT_OVERVIEW.md`](PROJECT_OVERVIEW.md) — scope, MVP, non-goals
- [`SYSTEM_ARCHITECTURE.md`](SYSTEM_ARCHITECTURE.md) — target architecture, trust boundaries, flows
- [`ANSIBLE_AUTOMATION.md`](ANSIBLE_AUTOMATION.md), [`LINUX_SERVER_MANAGEMENT.md`](LINUX_SERVER_MANAGEMENT.md), [`MONITORING_AND_LOGGING.md`](MONITORING_AND_LOGGING.md), [`AUTHENTICATION_AND_RBAC.md`](AUTHENTICATION_AND_RBAC.md), [`DATABASE_DESIGN.md`](DATABASE_DESIGN.md), [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md), [`SECURITY_ARCHITECTURE.md`](SECURITY_ARCHITECTURE.md) — design baselines
