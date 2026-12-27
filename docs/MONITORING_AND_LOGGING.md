# MONITORING AND LOGGING — ALAM

> **Status:** Planned (Milestones 1, 4, 6). No logging config, metrics endpoint, or Prometheus/Grafana integration exists in the repository.
> Split into: (A) application logging, (B) execution/job logs, (C) audit trail, (D) infrastructure metrics (Prometheus/Grafana), (E) notifications & security monitoring.

---

## 1. Observability goals

1. Answer *"what happened to job X on node Y and why did it fail?"* within minutes.
2. Answer *"who did what and when?"* from an immutable audit trail.
3. Detect Master Node problems (DB down, Redis down, queue backlog, worker down) before users notice.
4. Keep logs free of secrets (SSH keys, passwords, tokens).

---

## 2. Application logging (M1+)

### 2.1 Format and levels

Proposal: structured JSON logs to stdout (captured by systemd/journald in production) with fields:

```json
{
  "ts": "2026-12-27T10:10:02.123Z",
  "level": "INFO",
  "logger": "alam.execution",
  "message": "job started",
  "request_id": "c0ffee00-...",
  "user_id": "…",
  "job_id": "…",
  "playbook": "install_nginx"
}
```

| Level | Use |
|---|---|
| ERROR | Unexpected failures, dependency outage, unhandled exceptions |
| WARNING | Recoverable issues, rate limit hits, validation rejections worth noting, host-key mismatch |
| INFO | Lifecycle events (job queued/started/finished, node status changes, login) |
| DEBUG | Development only; never enabled in production by default |

### 2.2 Rules

- `request_id` assigned per API request (middleware) and returned in error envelopes; logged with every line for correlation.
- Never log: passwords, tokens, `Authorization` headers, SSH private keys, `ALAM_MASTER_KEY`, DB passwords, full request bodies for credential endpoints.
- Add a logging filter that redacts keys matching `key|secret|password|token|authorization`.
- Access logs: Nginx logs API access (status, latency, bytes) separately from application logs.
- Log retention on disk: systemd-journald default + Nginx logrotate; production retention decision in M7.

---

## 3. Job logs (M4)

- Every `ExecutionJob` stores captured Ansible stdout/stderr and per-host results (`DATABASE_DESIGN.md` §3.4).
- Size cap per job (`ALAM_JOB_LOG_MAX_BYTES`), truncation marker, stream separation (`stdout`/`stderr`), ordered by sequence.
- **Redaction pass** before storage: known secret values for the job (if any params are secret) plus pattern-based redaction; playbook tasks with secrets use `no_log: true`.
- Viewing: `GET /api/v1/jobs/{id}/logs/` (RBAC `job:read`); dashboard log viewer renders as plain text (never HTML-interpreted) to prevent stored XSS via playbook output.
- Retention: pruning command (proposal: 30–90 days; decide in M4/M7).

---

## 4. Audit trail (M2)

| Aspect | Design |
|---|---|
| Storage | `AuditEvent` table (PostgreSQL), append-only (`DATABASE_DESIGN.md` §3.6) |
| Writer | API views/services, Celery tasks, management commands, auth layer |
| Actor | Authenticated user id/username, or `system`, or `anonymous` |
| Fields | `actor`, `action`, `target_type`, `target_id`, `metadata` (redacted JSON), `ip_address`, `created_at` |
| Read API | `GET /api/v1/audit-events/` (Admin/Auditor) |
| Export | Later: CSV/JSON export with the same redaction |
| Integrity | No update/delete API; DB permissions restrict application role from UPDATE/DELETE if feasible; consider hash-chaining in a future version (not MVP) |
| Retention | `ALAM_AUDIT_RETENTION_DAYS` (proposal 365) |

**Event catalog (minimum):**

| Category | Actions |
|---|---|
| Auth | `auth.login.success`, `auth.login.failure`, `auth.logout`, `auth.token.refresh_failure` |
| Users | `user.created`, `user.updated`, `user.deactivated`, `user.role_changed`, `password.changed`, `password.reset_by_admin` |
| MFA | `mfa.enabled`, `mfa.disabled`, `mfa.recovery_used` |
| Nodes | `node.created`, `node.updated`, `node.deleted`, `node.disabled`, `node.enabled`, `node.connection_tested`, `credential.rotated` |
| Playbooks | `playbook.synced`, `playbook.enabled`, `playbook.disabled`, `playbook.risk_changed` |
| Jobs | `job.created`, `job.approved`, `job.rejected`, `job.started`, `job.finished`, `job.failed`, `job.cancelled` |
| System | `settings.changed`, `backup.started`, `backup.completed` |

---

## 5. Infrastructure metrics (M6, Prometheus + Grafana)

### 5.1 Target architecture

```mermaid
flowchart LR
    api["Django API<br/>/metrics (django-prometheus)"] --> prom["Prometheus<br/>(scrape)"]
    worker["Celery worker<br/>task metrics exporter or push"] --> prom
    beat["Celery beat"] --> prom
    pg["PostgreSQL exporter<br/>(optional)"] --> prom
    redis["Redis exporter<br/>(optional)"] --> prom
    prom --> graf["Grafana dashboards"]
    prom --> alert["Alert rules<br/>(optional Alertmanager)"]
```

- Prometheus and Grafana run on the Master Node (or an internal monitoring host). For MVP they are **optional** components and must not be required for ALAM to function.
- `/metrics` endpoint restricted to the Prometheus host/network (Nginx rule or bind on loopback).

### 5.2 Proposed application metrics

| Metric | Type | Labels |
|---|---|---|
| `alam_jobs_total` | Counter | `status`, `playbook` |
| `alam_job_duration_seconds` | Histogram | `playbook`, `status` |
| `alam_job_queue_depth` | Gauge | — |
| `alam_nodes_total` | Gauge | `status` |
| `alam_connection_tests_total` | Counter | `result` |
| `alam_http_requests_total` | Counter | `method`, `route`, `status` |
| `alam_http_request_duration_seconds` | Histogram | `method`, `route` |
| `alam_celery_task_duration_seconds` | Histogram | `task`, `status` |

### 5.3 Proposed dashboards

1. **ALAM Overview** — nodes online/offline, jobs per hour by status, queue depth, job duration p50/p95.
2. **Master Node Health** — CPU, RAM, disk, load, PostgreSQL/Redis availability, Celery workers online.
3. **Automation Quality** — failed-job rate per playbook, top failure reasons (from `JobTarget.message` aggregated later).

### 5.4 Alerts (proposal)

| Alert | Condition |
|---|---|
| Queue backlog | `alam_job_queue_depth > 20` for 10 min |
| Worker offline | zero Celery workers for 2 min |
| High job failure rate | > 25% failed jobs in 15 min |
| Master disk | > 85% |
| DB/Redis down | scrape target down > 1 min |

Alert delivery routing is decided in M6 (email via SMTP or webhook).

---

## 6. Node health monitoring (M6)

Beyond job-based facts collection:
- Periodic health probe (Celery beat, configurable interval, e.g., 5 min) using the SSH connectivity probe path.
- Node status transitions (`online`/`offline`) written to DB, logged, and audited once per transition (not per probe).
- Dashboard reflects status; notifications on transitions of enabled nodes.

---

## 7. Notifications (M6)

| Channel | Proposal |
|---|---|
| In-app | `Notification` records per user/role for job finished/failed, approvals requested, node went offline |
| Email | Optional SMTP config (env vars, planned) |
| Webhook/Slack | Optional later |

Notifications must never include secrets or raw SSH output; link to the job/node instead.

---

## 8. Security event monitoring & Wazuh (future)

- `README.md:405` lists Wazuh integration as a future item. It is **post-MVP**.
- Security-relevant ALAM events are already in `AuditEvent`; future Wazuh integration can ship audit/auth logs to Wazuh for correlation and host-based intrusion detection on the Master Node.
- No Wazuh config exists in the repo; do not assume integration.

---

## 9. Acceptance criteria

**M1:** structured logging configured with redaction filter; `request_id` middleware; `/health/` and `/ready/` endpoints.
**M2:** audit events written for all auth/admin actions; read API with RBAC; append-only enforced.
**M4:** job stdout/stderr captured, capped, redacted; log viewer renders as text; retention configurable.
**M6:** `/metrics` exported; Prometheus scrape + at least one Grafana dashboard JSON in `deployment/` (planned path); periodic node health probes; notifications for job completion/failure and approval requests.
