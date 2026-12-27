# SYSTEM ARCHITECTURE — ALAM

> **Status:** Planned design baseline.
> **Implementation status:** No architecture component is implemented in code. This document turns the conceptual diagram in `README.md:105-162` into a concrete, reviewable design for Milestones 1–7.
> **Notation:** Mermaid diagrams. Component responsibilities are targets, not claims.

---

## 1. Architectural style

ALAM is a **modular monolith backend + SPA frontend + asynchronous execution tier**:

- **One Django project** with domain apps (`nodes`, `automation`, `execution`, `authentication`, `monitoring`, `audit`) — a modular monolith, not microservices. This matches the layout proposed in `README.md:187-231` and keeps transactions, auth, and deployment simple.
- **Asynchronous job execution** through Celery workers so HTTP requests never block on Ansible.
- **Playbook-driven automation** through Ansible Runner as the only mechanism that touches client hosts.
- **SPA frontend** (React + TypeScript) served statically, talking to the versioned REST API.

**Design principles**

1. **The API can only request; the execution tier can only run registered playbooks.** No code path accepts an arbitrary shell command or playbook path from a client request.
2. **PostgreSQL is the source of truth** for nodes, playbooks, jobs, and audit events. Ansible inventory is generated from DB state, not hand-edited.
3. **SSH is the only channel to client nodes.** No agent is installed on clients (§ `README.md:162`).
4. **All state-changing actions are authenticated, authorized, and audited.**
5. **Jobs are idempotent and reconcilable.** A worker crash must not leave a job stuck in `running` forever (see §7).

---

## 1A. Browser terminal extension

ALAM also provides a policy-controlled browser terminal:

- Browser → Nginx: HTTPS REST and WebSocket traffic.
- Django ASGI: authenticate, authorize, create terminal session, and bridge events.
- Terminal worker: open SSH/PTY with an envelope-decrypted node credential in memory only.
- SSH: host-key-verified connection to the registered client host.
- PostgreSQL: persist session metadata and redacted audit events.
- Redis: coordinate session presence and terminal-worker messages.

The terminal is a separate PTY channel. It must not become an arbitrary shell command endpoint in the REST API or an extra Ansible execution mechanism.

Required controls:

- `node:terminal_open`/close/input permissions checked server-side.
- MFA for terminal session creation where policy requires it.
- Explicit host-key confirmation before the first terminal connection.
- Idle timeout and maximum session duration.
- Process isolation and session-owned SSH credential cleanup.
- Redacted terminal session summary and append-only audit events.

---

## 2. System context

```mermaid
flowchart LR
    admin([Administrator / Operator / Viewer])
    subgraph master["Master Node — Ubuntu Server 24.04 LTS"]
        ui["React SPA<br/>(ARIBA Control Center)"]
        nginx["Nginx<br/>reverse proxy + TLS"]
        api["Django REST API<br/>(DRF)"]
        worker["Celery worker(s)<br/>+ Celery beat (scheduled jobs)"]
        runner["Ansible Runner<br/>process (unprivileged user)"]
        db[("PostgreSQL")]
        redis[("Redis<br/>broker + cache")]
        ansible["ansible-core<br/>+ ansible-runner"]
        keys["Encrypted SSH credentials<br/>(DB, envelope-encrypted)"]
        audit["Audit log<br/>(DB)"]
    end
    subgraph clients["Client Nodes — managed over SSH"]
        c1["Ubuntu Server"]
        c2["Debian"]
        c3["Rocky Linux / AlmaLinux"]
    end
    obs["Prometheus + Grafana<br/>(planned, M6)"]

    admin -->|HTTPS| nginx
    nginx -->|static| ui
    nginx -->|"HTTPS /api/v1"| api
    api --> db
    api --> redis
    api --> audit
    api -->|"enqueue job"| redis
    worker -->|"consume task"| redis
    worker --> runner
    runner --> ansible
    ansible -->|SSH key auth| c1
    ansible -->|SSH key auth| c2
    ansible -->|SSH key auth| c3
    worker --> db
    worker --> keys
    api -->|"read results"| db
    obs -.->|scrape metrics M6| api
    obs -.->|scrape metrics M6| worker
```

**Legend for status:** every box inside Master/Client is **Planned**. Only the *concept* of the Master/Client split and the technologies listed exist in `README.md`.

---

## 3. Component responsibilities

| Component | Responsibility | Must NOT do | Status |
|---|---|---|---|
| **React SPA** | Render dashboard, node/playbook/job views; call API; handle auth token storage policy | Talk to Ansible, DB, or SSH directly; hold secrets | Planned |
| **Nginx** | TLS termination, serve SPA static files, proxy `/api/` to backend, upload size limits, security headers | Make authorization decisions | Planned |
| **Django REST API** | Validate requests, authenticate, authorize (RBAC), CRUD nodes/groups/playbooks, enqueue jobs, expose job status/logs, audit actions | Execute playbooks inline; spawn shell commands from user input | Planned |
| **Celery worker** | Consume job tasks, invoke Ansible Runner, persist per-host results/logs, update job state | Serve HTTP; accept unregistered playbooks | Planned |
| **Celery beat** | Schedule recurring jobs (e.g., periodic health collection) — M6 | Run ad-hoc jobs | Planned |
| **Ansible Runner** | Execute one playbook against one job's target list with a generated inventory and timeout | Run as root of the Master Node; receive arbitrary `extra_vars` | Planned |
| **PostgreSQL** | Store users/roles, nodes/groups, playbooks, jobs, logs, audit records | Store plaintext SSH private keys | Planned |
| **Redis** | Celery broker and result backend; optional cache; rate-limit counters | Be the source of truth for job state | Planned |
| **Secret/credential store** | Envelope-encrypt SSH private keys and secrets at rest | Return decrypted keys to API callers | Planned |
| **Audit log** | Append-only record of security-relevant actions | Be mutable by normal users | Planned |
| **Prometheus/Grafana** | Metrics scraping and dashboards | Be required for core functionality | Planned (M6) |

---

## 4. Trust boundaries

```mermaid
flowchart TB
    subgraph tb1["Trust Zone 1 — User browser (untrusted)"]
        browser["Browser"]
    end
    subgraph tb2["Trust Zone 2 — Master Node application tier"]
        nginx["Nginx"]
        api["Django API"]
        worker["Celery workers"]
        redis[("Redis")]
    end
    subgraph tb3["Trust Zone 3 — Master Node data & secrets"]
        pg[("PostgreSQL")]
        secretstore["Encryption key source<br/>(env / secret manager)"]
    end
    subgraph tb4["Trust Zone 4 — Managed client nodes"]
        cli["Linux client hosts"]
    end
    browser -->|"HTTPS: auth + API"| nginx
    nginx --> api
    api --> pg
    api --> redis
    worker --> redis
    worker --> pg
    worker -->|"decrypt key in memory"| secretstore
    worker -->|"SSH (key auth, host-key verified)"| cli
```

| Boundary | Threat | Control (design) |
|---|---|---|
| Browser → Nginx/API | Credential theft, CSRF, XSS, token replay | HTTPS only; short-lived JWT + refresh rotation; CSP; no token in localStorage if a safer cookie-based option is selected (decision at M2 — see `AUTHENTICATION_AND_RBAC.md`) |
| API → Redis/DB | Injection, unauthorized state change | ORM parameterized queries; server-side validation; RBAC on every view |
| Worker → SSH → Client | MITM, key theft, privilege escalation on client | Host-key pinning; encrypted key storage with decryption only in worker memory; dedicated automation account with scoped sudo |
| Playbook content → Client | Malicious playbook / extra_vars injection | Playbook registry allow-list; parameter schemas; no free-form command execution |
| Operator → API | Misuse, unauthorized execution | Role checks + approval flow (M5/M6) + audit log |

---

## 5. Backend module layout (target)

Matches `README.md:192-200`:

```text
backend/
├── manage.py
├── config/                  # Django project: settings (base/dev/prod), urls, celery app, wsgi/asgi
├── api/                     # Shared DRF plumbing: versioned router, auth, exception envelope, health
├── nodes/                   # Node + NodeGroup models, SSH connectivity service, serializers, views
├── automation/              # Playbook registry, parameter schemas, catalog sync
├── execution/               # Job model, Celery tasks, Ansible Runner wrapper, log capture
├── authentication/          # User model, roles/permissions, token endpoints, MFA (planned)
├── monitoring/              # Metric collection models/endpoints (M6)
└── audit/                   # AuditEvent model, middleware/signals, read API
```

**Dependency rule (planned):** `api` → domain apps → shared `core` utilities; domain apps must not import each other's views. `execution` may read `nodes` and `automation` through service functions. Details in `alam-software-architect` skill.

---

## 6. Frontend module layout (target)

Matches `README.md:202-208`:

```text
frontend/src/
├── components/   # Reusable UI (tables, status badges, dialogs, log viewer)
├── pages/        # Dashboard, Nodes, NodeDetail, Playbooks, Jobs, JobDetail, Login, Settings
├── layouts/      # AppShell (sidebar/topbar), AuthLayout
├── services/     # API client (fetch/axios), auth token handling, typed API functions
└── hooks/        # Data hooks (e.g., TanStack Query wrappers), auth context
```

**Rule:** no business logic that affects security decisions (role checks, job eligibility) is enforced only in the SPA. The SPA hides/disables UI; the API enforces. Details in `alam-react-frontend` skill.

---

## 7. Key runtime flows

### 7.1 Administrator login

```mermaid
sequenceDiagram
    actor A as Admin
    participant S as React SPA
    participant API as Django API
    participant DB as PostgreSQL
    A->>S: Enter credentials
    S->>API: POST /api/v1/auth/token/
    API->>DB: Verify user + password hash + active status
    alt valid
        API-->>S: access + refresh token (short-lived access)
        API->>DB: Write audit event (login success)
    else invalid
        API-->>S: 401 (generic message, rate-limited)
        API->>DB: Write audit event (login failure)
    end
```

**Status:** Planned. Endpoints belong to Milestone 2; see `API_DOCUMENTATION.md`.

### 7.2 Register a node and test SSH

```mermaid
sequenceDiagram
    actor O as Operator
    participant S as SPA
    participant API as Django API
    participant DB as PostgreSQL
    participant SEC as Secret store
    participant W as Worker / SSH probe
    participant C as Client node
    O->>S: Submit hostname, IP, SSH user, private key
    S->>API: POST /api/v1/nodes/
    API->>API: Validate IP/hostname/input; authorize node:create
    API->>SEC: Encrypt private key (envelope)
    API->>DB: Save Node + encrypted credential (never log key)
    API-->>S: 201 Created (credential fingerprint only)
    O->>S: Click "Test connection"
    S->>API: POST /api/v1/nodes/{id}/test-connection/
    API->>W: Enqueue connectivity probe
    W->>C: SSH (key auth, verify host key)
    C-->>W: OK / error
    W->>DB: Persist connection test result
    API-->>S: 202 Accepted (job/probe id)
```

**Status:** Planned (Milestone 3). Design rules: private key is write-only over the API; connection test never runs as a synchronous request against an unreachable host without a timeout.

### 7.3 Execute a playbook

```mermaid
sequenceDiagram
    actor O as Operator
    participant API as Django API
    participant DB as PostgreSQL
    participant R as Redis
    participant W as Celery worker
    participant AR as Ansible Runner
    participant C as Client node(s)
    O->>API: POST /api/v1/jobs/ {playbook, targets, params}
    API->>API: Authorize job:create; playbook must be registered + enabled
    API->>API: Validate params against playbook parameter schema
    API->>DB: Create ExecutionJob (status=queued) + targets
    API->>R: Enqueue execute_job(job_id)
    API-->>O: 201 Created job id
    W->>R: Consume task
    W->>DB: Transition queued → running (atomic, only one winner)
    W->>DB: Load targets + decrypt SSH keys into private temp dir (0700)
    W->>AR: Run registered playbook with generated inventory, timeout
    AR->>C: SSH + playbook tasks
    C-->>AR: Task results
    AR-->>W: Status + events/stdout/stderr
    W->>DB: Persist per-host results, logs, final status (succeeded/failed/cancelled)
    W->>DB: Write audit event (job executed)
    O->>API: GET /api/v1/jobs/{id}/ (poll or refresh)
    API-->>O: Job status + summary
```

**Status:** Planned (Milestone 4). Full lifecycle and state machine in `ANSIBLE_AUTOMATION.md`.

---

## 8. Job execution safety model

| Rule | Reason |
|---|---|
| Playbooks exist only as rows in `Playbook` (registered by an admin from a server-side directory) | Prevents arbitrary path execution |
| `extra_vars` accepted only as typed parameters declared in the playbook's schema | Prevents Ansible variable injection into unexpected tasks |
| Ansible runs with `--limit` matching only the job's resolved target hosts | Prevents scope escape to unselected hosts |
| Inventory is generated from DB into a per-job, per-run temp file with `0600` | Avoids shared mutable inventory and inventory injection |
| Per-job timeout and cancellation flag | Bounds runaway tasks |
| Runner executes as an unprivileged OS user (no shell access to Master as root) | Limits blast radius of a playbook bug |
| Host key verification enabled (`StrictHostKeyChecking=yes`) with fingerprint recorded at registration | MITM protection |
| No `shell`/`command` module calls with interpolated untrusted input | Command injection prevention |

---

## 9. Data architecture summary

See `DATABASE_DESIGN.md` for the ER diagram. High-level entities:

- **Users & roles** — `User`, `Role`/groups, permission checks.
- **Inventory** — `NodeGroup`, `Node`, `SshCredential` (encrypted).
- **Automation catalog** — `Playbook` (name, path key, version, parameter schema, enabled flag, risk level).
- **Execution** — `ExecutionJob`, `JobTarget`, `JobLog`/`JobEvent`.
- **Governance** — `AuditEvent`, `JobApproval` (planned for approval flow).

---

## 10. State, concurrency, and failure semantics

| Concern | Design decision (Planned) |
|---|---|
| Job state ownership | PostgreSQL is authoritative. Redis holds the queue only. |
| Duplicate delivery | Worker claims a job with an atomic conditional update (`queued` → `running`); if already claimed, task exits. |
| Stuck jobs | Beat task reconciles jobs `running` longer than `timeout + grace` to `failed` with reason `timeout` (M4). |
| Overlapping runs on same node | Reject or queue when a node already has a `running` job (policy configurable; default: allow with warning only for read-only playbooks — decision in M4). |
| Cancellation | API sets `cancel_requested`; worker terminates runner process group; final state `cancelled`. |
| Partial failure | Job aggregates per-host results; any failed host → `failed` (or `partial` if the model adopts three-state; default two-state for MVP). |
| Log size | Cap stored stdout/stderr per job; stream/truncate with explicit marker. |
| Worker crash | Reconciler in beat (see above). |

---

## 11. Deployment topology (target)

```mermaid
flowchart LR
    user([Browser]) -->|443/tcp| nginx["Nginx<br/>(TLS)"]
    nginx -->|unix socket / 127.0.0.1| gunicorn["gunicorn (Django)<br/>systemd service"]
    gunicorn --> pg[("PostgreSQL<br/>127.0.0.1:5432")]
    gunicorn --> redis[("Redis<br/>127.0.0.1:6379")]
    celery["celery worker<br/>systemd service (unprivileged user)"] --> redis
    beat["celery beat<br/>systemd service"] --> redis
    celery -->|22/tcp SSH| clients["Client nodes"]
```

- **M7 baseline:** Nginx + gunicorn + Celery worker + Celery beat + PostgreSQL + Redis as systemd services on the Master Node. Docker Compose remains an alternative in `deployment/docker/` (not present yet).
- **Network exposure:** only 443/tcp (and 80/tcp redirect) on the Master Node; PostgreSQL/Redis bound to loopback or a private interface.
- **Process isolation:** worker runs as a dedicated user; SSH private keys are decrypted only in worker memory/private temp dir.
- Full details in `RELEASE_AND_DEPLOYMENT.md`.

---

## 12. Failure modes and resilience

| Failure | Expected behavior (Planned) |
|---|---|
| Redis down | API can still read state; job creation returns 503 and is audited; queued jobs wait once Redis returns |
| Worker down | Jobs remain `queued`; reconciler marks stale `running` jobs after grace period |
| PostgreSQL down | API returns 503; no partial writes |
| Client unreachable | Job reports per-host unreachable error; other hosts still run (Ansible default behavior) |
| Playbook fails mid-run | Job recorded `failed` with captured stdout/stderr; no automatic retry on state-changing playbooks |
| Master Node reboot | systemd restarts services; reconciler recovers stale jobs |

---

## 13. Extensibility

- **New automation:** add an Ansible playbook + register it in the catalog with a parameter schema (M4/M5).
- **New module:** a Django app following the `api` → domain → services boundary.
- **Monitoring:** Prometheus scrapes `/metrics` (backend) — M6; Grafana dashboards from those metrics.
- **AI assistant (future):** an API-side service that only maps intent → registered playbook + params, then uses the normal approval + job pipeline. It never gets a shell or arbitrary playbook path.

---

## 14. Open architecture decisions (to record as ADRs)

| ID | Decision needed | Recommended default |
|---|---|---|
| ADR-001 | Token storage in SPA: memory + refresh cookie vs localStorage | Choose one at M2 and document in `AUTHENTICATION_AND_RBAC.md` |
| ADR-002 | Celery result backend usage: DB-authoritative vs Redis results | DB authoritative; Redis for transport only |
| ADR-003 | Runner isolation: dedicated OS user on host vs container | Dedicated unprivileged OS user for MVP; container as hardening option |
| ADR-004 | Playbook source of truth: git repo directory vs DB content | Repo directory on Master (checked-in `ansible/playbooks/`), DB stores metadata |
| ADR-005 | Approval workflow scope (which playbooks need approval) | High-risk playbooks (e.g., SSH config, user disable) require approval starting M6 |
| ADR-006 | Multi-node job model | `ExecutionJob` → N `JobTarget` rows |
| ADR-007 | Ansible inventory format | Generated YAML per run from DB; never hand-edited on the server |

Each accepted decision should be recorded in `docs/adr/` (planned) using the `alam-software-architect` skill.
