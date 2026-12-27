# MODULE ARCHITECTURE — ALAM

> **Status:** Planned design baseline (2026-12-27).
> **Implementation status:** none of the modules below exists in code. This document explains how the seven established ALAM modules communicate through the central backend and the Ansible execution engine. It extends [`SYSTEM_ARCHITECTURE.md`](SYSTEM_ARCHITECTURE.md) without changing that architecture.
> **Related:** feature/status reconciliation in [`FEATURE_MATRIX.md`](FEATURE_MATRIX.md); milestones and module mapping in [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md); data model in [`DATABASE_DESIGN.md`](DATABASE_DESIGN.md); API in [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md).

---

## 1. Architectural rules (unchanged from `SYSTEM_ARCHITECTURE.md`)

1. **Master → Client:** one Ubuntu Server 24.04 LTS Master Node hosts the dashboard, API, database, queue, and Ansible execution tier. Client nodes are managed over SSH with no agent in the initial implementation.
2. **Modular monolith, not microservices:** the seven modules are logical capability boundaries inside one Django project (`backend/`), one React SPA (`frontend/`), and one Ansible content tree (`ansible/`). No module gets its own service or database.
3. **Only registered playbooks run:** the API can only request execution of a registered, enabled playbook with schema-validated parameters. There is no arbitrary shell endpoint or raw playbook path.
4. **PostgreSQL is the source of truth** for nodes, playbooks, jobs, approvals, and audit events. Redis is the Celery broker/result transport only. Ansible inventory is generated per job from DB state.
5. **All state-changing actions are authenticated, authorized, and audited** by MOD-6. The SPA never makes security decisions.
6. **Jobs are asynchronous, cancellable, and reconcilable** through Celery + Ansible Runner (MOD-2).

---

## 2. Module catalog

| ID | Established module | Logical owner in planned code | Primary milestones | Status |
|---|---|---|---|---|
| MOD-1 | Centralized Linux Server Management (Node Manager) | `backend/nodes/`; `ansible/playbooks/system_info.yml`, `disk_report.yml` | M3 (prerequisite M2) | DOCUMENTED / NOT IMPLEMENTED |
| MOD-2 | Ansible Automation Engine | `backend/automation/` (registry, schemas) + `backend/execution/` (jobs, tasks, runner) | M1 skeleton, M4 | DOCUMENTED / NOT IMPLEMENTED |
| MOD-3 | Application Installation Manager | `ansible/playbooks/install_*.yml` content + catalog metadata (no separate Django app) | M4 (`install_git` E2E), M5 | DOCUMENTED / NOT IMPLEMENTED |
| MOD-4 | Server Monitoring | `backend/monitoring/`; dashboard views; optional `deployment/` Prometheus/Grafana config; Notification model (M6) | M3 (on-demand snapshot/summary), M6 | DOCUMENTED / NOT IMPLEMENTED |
| MOD-5 | Configuration Management | `ansible/playbooks/{update_system,security_update,create_user,disable_user,configure_ssh,server_backup}.yml`; `Schedule` model (M6+, planned) | M5; M6+ PLANNED schedules | DOCUMENTED / NOT IMPLEMENTED |
| MOD-6 | Security & Audit Management | `backend/authentication/` + `backend/audit/`; permission classes, approval policy, audit writer; cross-cutting hardening | M1–M4, M6, M7 | DOCUMENTED / NOT IMPLEMENTED |
| MOD-7 | Multi-Server Administration | Cross-cutting: target resolution in `nodes`; N-target job model in `execution`; target picker in SPA; scale validation; post-M7 AI target selection | M3, M4, M7; Post-M7 | DOCUMENTED / NOT IMPLEMENTED |

**Planned backend apps reference** (`SYSTEM_ARCHITECTURE.md` §5): `config/`, `api/`, `nodes/`, `automation/`, `execution/`, `authentication/`, `monitoring/`, `audit/`. Every module maps onto existing apps; no new app is introduced.

---

## 3. Module interaction diagram

```mermaid
flowchart LR
    subgraph browser["User browser"]
        spa["React SPA<br/>Dashboard + Nodes/Playbooks/Jobs UI"]
    end

    subgraph api["Master Node - Django REST API"]
        sec["MOD-6<br/>authentication + RBAC + audit"]
        nodes["MOD-1<br/>Node Manager"]
        auto["MOD-2<br/>Playbook registry + Jobs API"]
        mon["MOD-4<br/>Monitoring read API"]
        api_metrics["MOD-4<br/>/metrics endpoint M6"]
    end

    subgraph content["Playbook catalog - server-side files"]
        p3["MOD-3<br/>install_lamp / nginx / docker / git"]
        p5["MOD-5<br/>updates / users / SSH / backup"]
        p1["MOD-1<br/>system_info / disk_report"]
    end

    subgraph exec["Execution tier - Celery worker + Ansible Runner"]
        worker["MOD-2<br/>execute_job task"]
        probe["MOD-1<br/>SSH probe"]
        health["MOD-4<br/>health and refresh tasks"]
    end

    db[("PostgreSQL<br/>source of truth")]
    redis[("Redis<br/>Celery broker")]
    clients["Client nodes<br/>MOD-7 fleet over SSH"]
    obs["Prometheus + Grafana<br/>optional M6"]

    spa -->|"HTTPS /api/v1"| sec
    sec -->|"authorize every request + write audit"| nodes
    sec --> auto
    sec --> mon
    nodes --> db
    auto --> db
    mon --> db
    auto -->|"enqueue job"| redis
    redis --> worker
    worker -->|"targets + decrypted keys"| nodes
    worker -->|"execute registered playbook"| p3
    worker -->|"execute registered playbook"| p5
    worker -->|"execute registered playbook"| p1
    worker -->|"SSH key auth, host-key verified"| clients
    probe -->|"SSH probe"| clients
    health -->|"probe / enqueue job"| nodes
    health --> auto
    worker -->|"per-host results and logs"| db
    worker -->|"audit job transitions"| sec
    mon -->|"read node and job state"| db
    obs -.->|"scrape /metrics M6"| api_metrics
    obs -.->|"scrape M6"| worker
```

**Reading the diagram:** solid arrows are required runtime paths in the target design. Dotted arrows are the optional Prometheus/Grafana integration (M6). MOD-6 is drawn once for readability; every backend module uses its permission class and audit writer.

---

## 4. Communication contracts

| Caller → Callee | Mechanism | Contract / rule | Sync or async | Source |
|---|---|---|---|---|
| SPA → API (all modules) | HTTPS REST `/api/v1/` through Nginx | Versioned JSON API; RBAC enforced server-side; token policy from ADR-001 | Sync | `API_DOCUMENTATION.md`; `SYSTEM_ARCHITECTURE.md` §6 |
| API modules → MOD-6 | DRF permission class, MFA check; `audit_event(actor, action, target, metadata, ip)` | Default deny; every mutation and security event audited; never returns secrets | Sync | `AUTHENTICATION_AND_RBAC.md`; `MONITORING_AND_LOGGING.md` §4 |
| API (MOD-2) → MOD-1 | Service call `resolve_targets(node_ids, group_ids)` | Returns node IDs ∪ group nodes; disabled excluded; deduplicated; empty set rejected | Sync | `LINUX_SERVER_MANAGEMENT.md` §6; M3-T08 |
| API (MOD-2) → MOD-6 | Approval policy check at job creation (M6) | `high`/`critical` risk playbooks create `pending_approval` + `JobApproval`; creator cannot approve own job | Sync | `ANSIBLE_AUTOMATION.md` §3; M6-T04; ADR-005 |
| API (MOD-2) → PostgreSQL / Redis | Persist `ExecutionJob` + `JobTarget`; enqueue `execute_job(job_id)` | DB authoritative for status; Redis is transport only; job id only (no path/command in message) | Async | `SYSTEM_ARCHITECTURE.md` §§7.3, 10 |
| Worker (MOD-2) → MOD-1 | Service call to load targets and decrypt SSH credentials into a per-job private temp dir (`0700`) | Plaintext keys exist only in worker memory/temp, removed after run; never serialized to API/logs | Async (worker) | `LINUX_SERVER_MANAGEMENT.md` §3.1; M4-T05 |
| Worker (MOD-2) → MOD-3 / MOD-5 / MOD-1 playbooks | Ansible Runner with registered `Playbook.relative_path`, generated inventory, known_hosts, `limit` = resolved targets, timeout, validated `extravars` | Path canonicalized under `ALAM_PLAYBOOK_DIR`; no arbitrary path/YAML; no untrusted shell interpolation | Async (worker) | `ANSIBLE_AUTOMATION.md` §§2, 5.2; M4-T05 |
| Worker (MOD-2) → client nodes (MOD-7) | SSH key authentication with host-key verification (`StrictHostKeyChecking=yes`) | Playbook content determines action; runner is unprivileged; target scope fixed by `limit` | Async (worker) | `ANSIBLE_AUTOMATION.md` §5.2 |
| Worker (MOD-2) → MOD-6 / PostgreSQL | Persist `JobTarget` results, capped/redacted `JobLog`; write audit events for job transitions | Logs redacted before storage; text-only rendering in SPA; final state atomic | Async (worker) | `MONITORING_AND_LOGGING.md` §3; `ANSIBLE_AUTOMATION.md` §6 |
| MOD-4 (health/refresh tasks) → MOD-1 / MOD-2 | Reuse MOD-1 SSH probe service; enqueue MOD-2 jobs for inventory refresh | No parallel SSH/command path; transition audit once per `online`/`offline` change | Async (beat/worker) | `MONITORING_AND_LOGGING.md` §6; `LINUX_SERVER_MANAGEMENT.md` §4 |
| MOD-4 read API → MOD-1 / MOD-2 data | ORM/service read of `Node`, `NodeSnapshot`, `ExecutionJob` aggregates | Read-only aggregation; dashboard never mutates job/node state | Sync read | `LINUX_SERVER_MANAGEMENT.md` §7; `MONITORING_AND_LOGGING.md` §5 |
| MOD-5 scheduler (M6+, PLANNED) → MOD-2 | Celery beat enqueues a job for schedule's playbook/targets/params | Same allow-list, approval gate, audit, timeout, and `(schedule, target)` overlap lock | Async (beat) | `ANSIBLE_AUTOMATION.md` §8 |
| Prometheus (optional M6) → API / worker | Scrape `/metrics` | Restricted to Prometheus host/network; no write path; stack is optional | Pull | `MONITORING_AND_LOGGING.md` §5 |
| Future AI assistant (Post-M7) → MOD-1 / MOD-2 / MOD-6 | API-side service maps intent → registered playbook + validated params + target filter → approval → normal job pipeline | Never gets a shell, arbitrary playbook path, or approval bypass; read-only target matching | Sync (proposal) then async | `SYSTEM_ARCHITECTURE.md` §13; `README.md` → AI-Powered Automation |
| Future Wazuh (Post-M7) → MOD-6 logs/audit | Ship audit/auth logs for correlation | One-way monitoring integration; no control path into job execution | Async (future) | `MONITORING_AND_LOGGING.md` §8 |

---

## 5. End-to-end job flow across modules

```mermaid
sequenceDiagram
    actor O as Operator
    participant S as React SPA
    participant API as Django REST API
    participant SEC as MOD-6 Security and Audit
    participant NODES as MOD-1 Node Manager
    participant AUTO as MOD-2 Automation Engine
    participant DB as PostgreSQL
    participant R as Redis
    participant W as MOD-2 Worker
    participant PB as Playbooks MOD-3/MOD-5
    participant CLI as Client nodes MOD-7

    O->>S: Choose target(s), playbook, parameters
    S->>API: POST /api/v1/jobs/
    API->>SEC: Authorize job:create + audit context
    SEC-->>API: Allowed or 403
    API->>AUTO: Create job request
    AUTO->>AUTO: Playbook enabled and params schema valid
    AUTO->>NODES: resolve_targets(node IDs, group IDs)
    NODES-->>AUTO: Unique enabled target list
    AUTO->>SEC: Approval policy check M6 high or critical risk
    alt Approval required M6
        SEC->>DB: ExecutionJob pending_approval + JobApproval
        Note over SEC,DB: A different user approves or rejects, audited
    end
    AUTO->>DB: ExecutionJob queued + JobTarget rows
    AUTO->>R: Enqueue execute_job(job_id)
    AUTO-->>API: Job id
    API-->>S: 201 Created
    W->>R: Consume task
    W->>DB: Atomic claim queued to running
    W->>NODES: Load targets and decrypt SSH keys to private temp dir
    W->>PB: Ansible Runner with generated inventory and limit
    PB->>CLI: SSH key auth, host-key verified
    CLI-->>W: Per-host results
    W->>DB: JobTarget results + JobLog redacted and capped + final state
    W->>SEC: Write audit events for job transitions
    S->>API: GET /api/v1/jobs/{id}/
    API->>DB: Read job, targets, logs
    API-->>S: Status, per-host results, logs
```

**Failure semantics** are unchanged from `SYSTEM_ARCHITECTURE.md` §10: one atomic claim per job, reconciler marks stale `running` jobs `failed`, cancellation sets `cancel_requested` and terminates the runner process group, logs are size-capped and redacted, and any failed/unreachable target makes the job `failed`. Redis loss never loses job state; PostgreSQL is authoritative.

---

## 6. Data ownership

| Data / entity | Owning module | Readers | Write path |
|---|---|---|---|
| `User`, roles, permission map, MFA secrets/recovery codes | MOD-6 | All modules via auth service; SPA via `/auth/me/` | Authentication API/services; secrets never serialized |
| `AuditEvent` | MOD-6 | Admin/Auditor read API; future Wazuh export | Append-only audit service (API views/services, Celery tasks, management commands) |
| `JobApproval` (M6) | MOD-6 policy; persisted through MOD-2 execution state machine | MOD-2 worker/API, SPA | Approve/reject API calls MOD-6 policy + MOD-2 transition; audited |
| `Node`, `NodeGroup`, `SshCredential`, `NodeSnapshot` | MOD-1 | MOD-2 (targets/keys), MOD-4 (status/snapshot), SPA | `nodes` services/API; credential ciphertext only |
| `Playbook` metadata (slug, path, version, risk, schema, enabled) | MOD-2 | MOD-2 worker/API, SPA; MOD-4 dashboard reads | Catalog sync management command; admin enable/disable API |
| `ExecutionJob`, `JobTarget`, `JobLog` | MOD-2 | MOD-4 dashboard aggregates, SPA; MOD-6 audits transitions | MOD-2 API creates; worker updates; logs redacted/capped |
| Playbook content files (`ansible/playbooks/*.yml`) | MOD-3 (`install_*`), MOD-5 (config/user/update/SSH/backup), MOD-1 (`system_info`, `disk_report`) | MOD-2 runner | Repository changes + admin catalog sync only; never from API request body |
| Shared Ansible roles/config (`ansible/roles/`, `ansible.cfg`, `group_vars/`) | Shared automation content (M5-T01; conventions in `ANSIBLE_AUTOMATION.md`) | MOD-2 runner | Repository + lint/syntax CI only |
| `Notification` (M6, proposed) | MOD-4 | SPA notification bell/API | Notification service; events raised by MOD-2 (job finished/failed), MOD-6 (approval requested), MOD-4 (node offline) |
| `Schedule` (M6+, PLANNED) | MOD-5 | MOD-2 enqueues via beat; SPA future schedule UI | Not implemented; no migrations/API yet |
| Prometheus `/metrics`, dashboards, alert rules (M6 optional) | MOD-4 | Prometheus/Grafana/Alertmanager | Metric instrumentation in API/worker; config in `deployment/` |

**Rule of thumb:** a module reads another module's data through that module's service/query function, not by importing another app's views or mutating its tables directly. `execution` may read `nodes` and `automation` via service functions (`SYSTEM_ARCHITECTURE.md` §5).

---

## 7. Multi-server targeting flow (MOD-7)

```mermaid
flowchart LR
    sel["Operator selects nodes and/or groups"] --> res["MOD-1 resolve_targets()<br/>union, exclude disabled, dedupe"]
    res --> job["MOD-2 ExecutionJob + 1..N JobTarget"]
    job --> run["Runner: one playbook run<br/>limit equals resolved targets"]
    run --> host["Per-host status on JobTarget"]
    host --> agg["Final job status:<br/>failed if any host failed"]
```

- **Ownership:** MOD-7 does not add a second target store or executor. Group/target resolution lives in MOD-1 (`LINUX_SERVER_MANAGEMENT.md` §6); the N-target job model lives in MOD-2 (`ANSIBLE_AUTOMATION.md` §7, ADR-006); the SPA target picker calls the MOD-2 job API.
- **MVP vs release:** the README first-milestone flow uses one registered server; the design baseline already supports 1..N `JobTarget` rows. Dangerous operations (`configure_ssh.yml`, `disable_user.yml`) default to sequential execution once M4/M5 land.
- **Scale and AI:** 3-client MVP lab and M7 20-node/100-job scale validation exercise this flow. AI-driven fleet requests (Post-M7, PLANNED) reuse MOD-1 target matching → MOD-2 registered playbook/params → MOD-6 approval → this same pipeline.

---

## 8. Security and audit cross-cutting rules (MOD-6)

1. **No bypass:** every API view uses the central default-deny permission class; every mutation and job transition invokes the audit writer. There is no unauthenticated mutation endpoint and no un-audited execution path.
2. **Secrets boundary:** SSH private keys are encrypted at rest; decryption happens only inside the MOD-2 worker for the duration of a job. They never cross into SPA responses, job logs, extra vars, or audit metadata.
3. **Allow-list boundary:** MOD-3 and MOD-5 content reaches clients only through MOD-2's catalog/runner. Adding or editing a playbook requires a repository change and an admin catalog sync; new entries stay disabled until enabled.
4. **Approval boundary (M6):** high/critical risk playbooks are gated before `queued`; an approval decision is a MOD-6 policy check persisted through the MOD-2 state machine; self-approval is rejected; the decision is audited.
5. **Agent boundary:** no module installs an agent on clients (initial implementation); all remote work travels over host-key-verified SSH.
6. **Non-goals preserved:** no arbitrary web shell, no autonomous AI actions, no multi-tenant SaaS model, no Windows targets (`PROJECT_OVERVIEW.md` §5).

---

## 9. Extensibility without new modules

- **New playbook:** add a file under `ansible/playbooks/` with parameter schema and risk metadata, register it through MOD-2 catalog sync, and assign it to MOD-3 (installation), MOD-5 (configuration), or MOD-1 (read-only inventory) by its purpose. No new Django app or endpoint is required.
- **New monitoring signal:** collect it through a read-only playbook (MOD-1/MOD-4 snapshot) or a planned `/metrics` metric (MOD-4); no ad-hoc SSH command path.
- **Deferred integrations:** AI assistant attaches at the MOD-2/MOD-6/MOD-7 boundary (proposal only); Wazuh attaches at the MOD-6 audit/log boundary (read-only export). Neither gets a direct execution path.
- **Schedule model (M6+, PLANNED):** when designed, it belongs to MOD-5 and enqueues through MOD-2; it must reuse the job pipeline's safety, approval, audit, and overlap rules (`ANSIBLE_AUTOMATION.md` §8).

---

## 10. Milestone traceability

| Module | Milestones delivering it | Key task anchors |
|---|---|---|
| MOD-1 Centralized Linux Server Management | M2 prereq.; M3; consumed by M4 | M2-T03/T06/T07; M3-T01..T12 |
| MOD-2 Ansible Automation Engine | M1 skeleton; M4; approval hook M6 | M1-T10; M4-T01..T14; M6-T04 |
| MOD-3 Application Installation Manager | M4 (`install_git`); M5 | M4-T11; M5-T02..T05, T10..T13 |
| MOD-4 Server Monitoring | M3 (facts/summary); M6 | M3-T09/T10; M6-T01..T03, T05/T06 |
| MOD-5 Configuration Management | M5; schedules M6+ (PLANNED) | M5-T06..T13; `ANSIBLE_AUTOMATION.md` §8 |
| MOD-6 Security & Audit Management | M1 gates; M2; M3/M4 enforcement; M6; M7 sign-off | M1-T12/T13; M2-T01..T13; M4-T07..T10; M6-T04, T07..T10; M7-T09/T10 |
| MOD-7 Multi-Server Administration | M3 groups/targets; M4 multi-target; M7 scale; Post-M7 AI | M3-T08; M4-T05/T06/T09; M7-T06; README AI vision |

---

## 11. Reconciliation notes

- **Module names are fixed:** the seven names in `FEATURE_MATRIX.md` are the established product modules; this document defines boundaries for them and does not rename, split, or add modules.
- **No new architecture:** the Django app layout, trust boundaries, job state machine, and data entities are those already defined in `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `ANSIBLE_AUTOMATION.md`, and `LINUX_SERVER_MANAGEMENT.md`.
- **Open items** (see `FEATURE_MATRIX.md` §6): LAMP MVP vs M5 placement, approval timing (M6), Schedule model timing (M6+/PLANNED), optional Prometheus/Grafana, and Post-M7 AI/Wazuh boundaries.
- **Status:** all seven modules are **DOCUMENTED / NOT IMPLEMENTED**; future items are **PLANNED**; all behaviors are **NOT VERIFIED**.
