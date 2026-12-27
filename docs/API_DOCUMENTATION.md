# API DOCUMENTATION — ALAM

> **Status:** **Planned API contract (design proposal). NOT IMPLEMENTED.**
> No URL routes, serializers, or views exist in the repository. Endpoints, payloads, response envelopes, and error codes below are a proposed contract for Milestones 1–6 and must be implemented and re-verified before any endpoint is labelled **Implemented**.
> Base path proposal: `/api/v1/`. Format: JSON. Auth: Bearer access token (see `AUTHENTICATION_AND_RBAC.md`).

---

## 1. Conventions

| Topic | Proposal |
|---|---|
| Versioning | Path prefix `/api/v1/`; breaking changes → `/api/v2/` |
| Content type | `application/json` (except log download if added later) |
| Timestamps | ISO 8601 UTC, e.g. `2026-12-27T10:00:00Z` |
| IDs | UUID strings (recommended) or integer PKs — decide at M1 and keep consistent |
| Pagination | `?page=1&page_size=25` with response `{count, next, previous, results}` (DRF style) |
| Filtering | Query params, e.g. `/nodes/?status=online&group=<id>` |
| Auth header | `Authorization: Bearer <access_token>` |
| Errors | Consistent envelope (below) |
| OpenAPI | Generated with `drf-spectacular` at `/api/schema/` and served at `/api/docs/` (proposed, M1) |
| Secret fields | Never returned in any response (`password`, private keys, tokens) |

### Error envelope (proposed)

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "details": { "ip_address": ["Enter a valid IPv4 or IPv6 address."] },
    "request_id": "c0ffee00-0000-4000-8000-000000000000"
  }
}
```

| HTTP | When |
|---|---|
| 400 | Validation error / malformed body |
| 401 | Missing/invalid/expired token |
| 403 | Authenticated but lacks permission (RBAC) |
| 404 | Resource not found (or hidden by ownership rules) |
| 409 | State conflict (e.g., deleting a node with running jobs, duplicate name) |
| 429 | Rate limited (login, job creation) |
| 500/503 | Server error / dependency unavailable (DB/Redis down) |

---

## 2. Health & metadata

| Method | Path | Auth | Description | Status |
|---|---|---|---|---|
| GET | `/api/v1/health/` | none | Liveness: returns `{"status":"ok"}`; used by Nginx/systemd checks | Planned (M1) |
| GET | `/api/v1/health/ready/` | none | Readiness: checks DB + Redis reachable; 503 if not | Planned (M1) |
| GET | `/api/v1/meta/` | required | Version, server time, feature flags | Planned (M1) |

Example:

```http
GET /api/v1/health/ HTTP/1.1
Host: alam.example.com
```

```json
{ "status": "ok" }
```

---

## 3. Authentication

See `AUTHENTICATION_AND_RBAC.md` for token policy.

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/auth/token/` | none | Obtain access + refresh tokens (username + password, optional TOTP) |
| POST | `/api/v1/auth/token/refresh/` | refresh token | Rotate refresh token, get new access token |
| POST | `/api/v1/auth/logout/` | access | Blacklist refresh token |
| GET | `/api/v1/auth/me/` | access | Current user profile + role + permissions |
| POST | `/api/v1/auth/mfa/setup/` | access | Begin TOTP enrollment (M2/M5) |
| POST | `/api/v1/auth/mfa/verify/` | access | Confirm TOTP enrollment |

### 3.1 Login request/response (proposed)

```http
POST /api/v1/auth/token/ HTTP/1.1
Content-Type: application/json

{ "username": "admin", "password": "••••••••", "otp": "123456" }
```

```json
{
  "access": "<jwt-access>",
  "refresh": "<jwt-refresh>",
  "user": { "id": "…", "username": "admin", "role": "admin" }
}
```

`otp` is required when the user has MFA enabled. Failure always returns the same generic 401 message with rate limiting (no username enumeration).

---

## 4. Users & roles (M2)

| Method | Path | Permission | Description |
|---|---|---|---|
| GET | `/api/v1/users/` | `user:read` | List users |
| POST | `/api/v1/users/` | `user:create` | Create user |
| GET | `/api/v1/users/{id}/` | `user:read` | Retrieve user |
| PATCH | `/api/v1/users/{id}/` | `user:update` | Update user (not password) |
| DELETE | `/api/v1/users/{id}/` | `user:delete` | Deactivate/delete user (self-delete blocked) |
| POST | `/api/v1/users/{id}/set-password/` | `user:update` | Admin password reset (forces change on next login) |
| GET | `/api/v1/roles/` | `user:read` | List roles and permissions |

Roles/permission matrix: `AUTHENTICATION_AND_RBAC.md`.

---

## 5. Nodes & groups (M3)

| Method | Path | Permission | Description | Status |
|---|---|---|---|---|
| GET | `/api/v1/nodes/` | `node:read` | List nodes (filters: `status`, `group`, `tag`, `os_family`, `search`) | Planned M3 |
| POST | `/api/v1/nodes/` | `node:create` | Register node (+ encrypted credential) | Planned M3 |
| GET | `/api/v1/nodes/{id}/` | `node:read` | Node details (no key material) | Planned M3 |
| PATCH | `/api/v1/nodes/{id}/` | `node:update` | Update metadata | Planned M3 |
| DELETE | `/api/v1/nodes/{id}/` | `node:delete` | Delete (409 if active jobs) | Planned M3 |
| POST | `/api/v1/nodes/{id}/test-connection/` | `node:execute` | Enqueue/sync SSH probe; returns result | Planned M3 |
| POST | `/api/v1/nodes/{id}/credentials/` | `node:update` | Replace SSH credential (write-only) | Planned M3 |
| POST | `/api/v1/nodes/{id}/collect-info/` | `node:execute` | Enqueue `system_info` inventory job | Planned M3 |
| GET | `/api/v1/nodes/{id}/metrics/` | `node:read` | Latest inventory snapshot (OS, CPU, RAM, disk, uptime) | Planned M3/M6 |
| GET | `/api/v1/node-groups/` | `node:read` | List groups | Planned M3 |
| POST | `/api/v1/node-groups/` | `node:update` | Create group | Planned M3 |
| PATCH/DELETE | `/api/v1/node-groups/{id}/` | `node:update` / `node:delete` | Update/delete group | Planned M3 |

### 5.1 Create node (proposed)

```http
POST /api/v1/nodes/ HTTP/1.1
Authorization: Bearer <access>
Content-Type: application/json

{
  "name": "web-01",
  "hostname": "web-01.example.internal",
  "ip_address": "192.168.1.101",
  "ssh_port": 22,
  "ssh_user": "alam",
  "group_id": "…",
  "tags": ["web", "ubuntu"],
  "credential": {
    "type": "ssh_private_key",
    "private_key": "-----BEGIN OPENSSH PRIVATE KEY-----\n…\n-----END OPENSSH PRIVATE KEY-----"
  },
  "host_key_fingerprint": "SHA256:…"
}
```

```json
{
  "id": "…",
  "name": "web-01",
  "hostname": "web-01.example.internal",
  "ip_address": "192.168.1.101",
  "ssh_port": 22,
  "ssh_user": "alam",
  "os_family": "debian",
  "status": "unknown",
  "group_id": "…",
  "tags": ["web", "ubuntu"],
  "credential": { "type": "ssh_private_key", "fingerprint": "SHA256:…" },
  "host_key_fingerprint": "SHA256:…",
  "created_at": "2026-12-27T10:00:00Z",
  "updated_at": "2026-12-27T10:00:00Z"
}
```

The response **never** includes `private_key`.

### 5.2 Test connection response (proposed)

```json
{
  "node_id": "…",
  "status": "online",
  "latency_ms": 42,
  "host_key_fingerprint": "SHA256:…",
  "checks": { "tcp": "ok", "auth": "ok", "host_key": "ok", "python3": "ok", "sudo": "warn" },
  "error": null,
  "checked_at": "2026-12-27T10:01:00Z"
}
```

---

## 6. Playbooks (M4)

| Method | Path | Permission | Description |
|---|---|---|---|
| GET | `/api/v1/playbooks/` | `playbook:read` | List registered playbooks (filters: `enabled`, `risk_level`, `tag`) |
| POST | `/api/v1/playbooks/sync/` | `playbook:manage` | Trigger catalog sync from `ALAM_PLAYBOOK_DIR` |
| GET | `/api/v1/playbooks/{slug}/` | `playbook:read` | Details incl. parameter schema and risk level |
| PATCH | `/api/v1/playbooks/{slug}/` | `playbook:manage` | Enable/disable, update metadata/risk |

Example:

```json
{
  "slug": "install_nginx",
  "name": "Install Nginx",
  "description": "Install and configure Nginx.",
  "version": 1,
  "risk_level": "medium",
  "enabled": true,
  "supports_os": ["debian", "rhel"],
  "parameter_schema": {
    "type": "object",
    "properties": {
      "server_name": { "type": "string", "pattern": "^[a-zA-Z0-9.-]+$" }
    },
    "additionalProperties": false
  }
}
```

---

## 7. Jobs / execution (M4)

| Method | Path | Permission | Description |
|---|---|---|---|
| POST | `/api/v1/jobs/` | `job:create` | Create and enqueue an execution job |
| GET | `/api/v1/jobs/` | `job:read` | List jobs (filters: `status`, `playbook`, `node`, `created_by`, date range) |
| GET | `/api/v1/jobs/{id}/` | `job:read` | Job details + per-target results |
| POST | `/api/v1/jobs/{id}/cancel/` | `job:cancel` | Request cancellation |
| GET | `/api/v1/jobs/{id}/logs/` | `job:read` | Captured stdout/stderr (paginated/truncated marker) |
| POST | `/api/v1/jobs/{id}/approve/` | `job:approve` | Approve a `pending_approval` job (M6) |
| POST | `/api/v1/jobs/{id}/reject/` | `job:approve` | Reject (M6) |

### 7.1 Create job (proposed)

```http
POST /api/v1/jobs/ HTTP/1.1
Authorization: Bearer <access>
Content-Type: application/json

{
  "playbook": "install_lamp",
  "targets": {
    "node_ids": ["…"],
    "group_ids": ["…"]
  },
  "params": { "php_version": "8.3" }
}
```

```json
{
  "id": "…",
  "status": "queued",
  "playbook": { "slug": "install_lamp", "name": "Install LAMP Stack", "risk_level": "high" },
  "params": { "php_version": "8.3" },
  "created_by": "admin",
  "created_at": "2026-12-27T10:10:00Z",
  "started_at": null,
  "finished_at": null,
  "targets": [
    { "node_id": "…", "node_name": "web-01", "status": "pending", "exit_code": null }
  ]
}
```

### 7.2 Job detail with results (proposed)

```json
{
  "id": "…",
  "status": "failed",
  "playbook": { "slug": "install_lamp", "name": "Install LAMP Stack" },
  "created_by": "admin",
  "created_at": "2026-12-27T10:10:00Z",
  "started_at": "2026-12-27T10:10:02Z",
  "finished_at": "2026-12-27T10:12:40Z",
  "target_results": [
    { "node_id": "…", "node_name": "web-01", "status": "succeeded", "changed": 7, "failed": 0, "unreachable": false },
    { "node_id": "…", "node_name": "db-01", "status": "failed", "changed": 2, "failed": 1, "unreachable": false, "message": "Package mariadb-server not found" }
  ]
}
```

### 7.3 Job status values

`pending_approval` (M6) · `queued` · `running` · `cancelling` · `succeeded` · `failed` · `cancelled`

---

## 8. Audit (M2)

| Method | Path | Permission | Description |
|---|---|---|---|
| GET | `/api/v1/audit-events/` | `audit:read` | List audit events (filters: `actor`, `action`, `target_type`, `date_from`, `date_to`) |

```json
{
  "id": "…",
  "actor": "admin",
  "action": "job.created",
  "target_type": "ExecutionJob",
  "target_id": "…",
  "metadata": { "playbook": "install_nginx", "node_count": 2 },
  "ip_address": "10.0.0.5",
  "created_at": "2026-12-27T10:10:00Z"
}
```

---

## 9. Dashboard & monitoring (M3/M6)

| Method | Path | Permission | Description |
|---|---|---|---|
| GET | `/api/v1/dashboard/summary/` | `dashboard:read` | Totals: nodes, online/offline, jobs by status, recent jobs |
| GET | `/api/v1/metrics/` | `metrics:read` (or Prometheus scrape) | Host/job metric snapshots (M6) |
| GET | `/api/v1/notifications/` | `dashboard:read` | User notifications (M6) |

---

## 10. Rate limiting (proposed)

| Endpoint class | Limit |
|---|---|
| `/auth/token/` | strict per-IP + per-username (e.g., 5/min, exponential backoff) |
| `/auth/token/refresh/` | moderate |
| `POST /jobs/` | moderate per user (e.g., 10/min) |
| `POST /nodes/*/test-connection/` | moderate (SSH probe cost) |
| Read endpoints | generous |

---

## 11. OpenAPI

- Schema endpoint: `/api/schema/`; Swagger UI: `/api/docs/` (proposed, `drf-spectacular`).
- CI check (proposed at M1): schema generation must succeed and be committed or published as an artifact.
- Until code exists, **this document is the contract**; after M1, OpenAPI becomes the machine-readable source of truth and this file summarizes it.

---

## Terminal API (Proposed M5)

The terminal API controls SSH/PTY sessions only. It must never expose arbitrary shell command execution as a REST payload or accept a raw playbook path.

| Method | Path | Permission | Purpose |
|---|---|---|---|
| POST | `/api/v1/nodes/{id}/terminal/sessions/` | `node:terminal_open` | Verify policy/MFA/host key and open a session |
| GET | `/api/v1/nodes/{id}/terminal/sessions/` | `terminal:session_read` | List accessible sessions |
| GET | `/api/v1/terminal/sessions/{id}/` | `terminal:session_read` | Read session metadata |
| POST | `/api/v1/terminal/sessions/{id}/close/` | `node:terminal_close` | Close a session |

WebSocket:

```text
wss://<host>/ws/v1/terminal/sessions/{session_id}/
```

Events:

- `input`: terminal keystrokes
- `output`: terminal output
- `resize`: PTY columns/rows
- `ping`: connection keepalive
- `close`: server/client close reason
- `warning`: idle/expiry/policy warning

Every session open, close, timeout, revoke, host-key mismatch, and authorization failure is audited.
