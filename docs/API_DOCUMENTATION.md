# API DOCUMENTATION — ALAM

> **Partially implemented.** M1 through M3 routes are implemented locally. See [account routes](../backend/authentication/urls.py) and [tests](../backend/tests/test_auth.py).
> M4 and later operations remain planned. See the [runtime routes](../backend/config/urls.py).
> Base path `/api/v1/` uses JSON. Protected routes require a Bearer access token.

---

## Contract files

The [OpenAPI 3.1 draft](OPENAPI.yaml) defines planned REST wire formats. The [endpoint matrix](API_ENDPOINT_MATRIX.md) lists request and response model names by stage. Apply the [permission matrix](API_PERMISSION_MATRIX.md), [security rules](API_SECURITY.md), [error catalog](API_ERROR_CODES.md) and [WebSocket events](WEBSOCKET_EVENTS.md) alongside it. The [Postman collection](POSTMAN_COLLECTION.json) is generated from this draft. The release remains governed by [D-01 and D-11–D-13](DECISION_LOG.md).

## 1. Conventions

| Topic | Proposal |
|---|---|
| Versioning | Path prefix `/api/v1/`; breaking changes → `/api/v2/` |
| Content type | `application/json` (except log download if added later) |
| Timestamps | ISO 8601 UTC, e.g. `2026-12-27T10:00:00Z` |
| IDs | UUID for domain records, bigint for high-volume logs/events (D-10) |
| Pagination | `?page=1&page_size=25`, page ≥ 1, page size 1–100 with response `{count, next, previous, results}` (DRF style) |
| Filtering | Query params, e.g. `/nodes/?status=online&group=<id>` |
| Auth header | `Authorization: Bearer <access_token>` |
| Errors | Consistent envelope (below) |
| OpenAPI | Generated with `drf-spectacular` at `/api/schema/` and served at `/api/docs/` (proposed, M1) |
| Secret fields | Never return passwords or private keys. Issue tokens and tickets only via their dedicated flows. |

### Request rules

- Use trailing slashes and UTC timestamps. Reject unsupported filters. Use case-insensitive substring search on name, hostname and IP for nodes. Apply exact matches for other filters and intersect them. Date ranges include the start and exclude the end. Use stable ID tie-breakers, newest first for jobs and audit, ascending sequence for logs.
- Success returns the resource or paginated results. HTTP 201 creates a resource. HTTP 202 acknowledges async work. HTTP 204 has no body. A created job can still require approval. Require `Idempotency-Key` wherever declared in OpenAPI.
- Additive optional fields may ship in v1. Keep clients tolerant of unknown response fields. Route breaking changes through v2, publish a migration guide and maintain a proposed 90-day overlap. Send [Deprecation](https://www.rfc-editor.org/rfc/rfc9745.html), Sunset and Link migration headers on retiring routes. Record exceptions for urgent security fixes in the changelog.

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
| 413 | Request too large |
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
| GET | `/api/v1/auth/csrf/` | public | Bootstrap CSRF cookie and header value |
| GET | `/api/v1/auth/register/` | public | Check first-run availability and whether an unexpired code exists |
| POST | `/api/v1/auth/register/` | CSRF | Consume the registration code, create the first Admin and return 201 without a login |
| POST | `/api/v1/auth/forgot-password/` | CSRF | Queue recovery email if eligible. Return 202 without disclosing membership |
| POST | `/api/v1/auth/reset-password/` | CSRF | Submit uid, token and password. Return 204 and revoke sessions |
| POST | `/api/v1/auth/change-email/` | access | Require current password and recent step-up if enrolled. Revoke sessions |
| POST | `/api/v1/auth/mfa/recovery-codes/` | access | Replace recovery codes with password and fresh factor |
| POST | `/api/v1/auth/mfa/disable/` | access | Require password and fresh factor. Sign out everywhere if policy allows |
| POST | `/api/v1/auth/token/` | CSRF | Obtain access + refresh tokens (username + password, optional TOTP) |
| POST | `/api/v1/auth/token/refresh/` | refresh cookie + CSRF | Rotate refresh token, get new access token |
| POST | `/api/v1/auth/logout/` | access + refresh cookie + CSRF | Blacklist refresh token |
| POST | `/api/v1/auth/change-password/` | access | Change own password and revoke sessions |
| GET | `/api/v1/auth/me/` | access | Current user profile + role + permissions |
| POST | `/api/v1/auth/mfa/setup/` | access | Begin TOTP enrollment (M2/M5) |
| POST | `/api/v1/auth/mfa/verify/` | access | Confirm TOTP enrollment |
| POST | `/api/v1/auth/mfa/step-up/` | access | Verify fresh TOTP for this login and return `verified_until` (300 seconds). Reject replay. |

### 3.1 Login request/response (proposed)

```http
POST /api/v1/auth/token/ HTTP/1.1
Cookie: csrftoken=<csrf-cookie>
X-CSRFToken: <csrf-header>
Content-Type: application/json

{ "username": "admin", "password": "••••••••", "otp": "123456" }
```

```json
{
  "access": "<jwt-access>",
  "user": { "id": "11111111-1111-4111-8111-111111111111", "username": "admin", "role": "admin" }
}
```

ADR-001 requires CSRF checks for login, refresh and logout. Send refresh tokens only via Secure, HttpOnly, SameSite=Strict cookies and clear on logout.

For MFA accounts, supply exactly one of `otp` (six digits) or `recovery_code` (32 lowercase hexadecimal characters). A successful recovery consumes the code. The user field `must_change_password` restricts a reset account to self-profile, password change and logout until the password is replaced. Failure always returns the same generic 401 message with rate limiting (no username enumeration).

---

## 4. Users & roles (M2)

| Method | Path | Permission | Description |
|---|---|---|---|
| GET | `/api/v1/users/` | `user:read` | List users |
| POST | `/api/v1/users/` | `user:create` | Create user with role and temporary password. Supply email for recovery |
| GET | `/api/v1/users/{id}/` | `user:read` | Retrieve user |
| PATCH | `/api/v1/users/{id}/` | `user:update` | Update user (not password) |
| DELETE | `/api/v1/users/{id}/` | `user:delete` | Deactivate user and revoke logins (self-delete blocked) |
| POST | `/api/v1/users/{id}/set-password/` | `user:update` | Admin password reset (forces change on next login) |
| GET | `/api/v1/roles/` | `user:read` | List roles and permissions |

Roles/permission matrix: `AUTHENTICATION_AND_RBAC.md`.

---

## 5. Nodes & groups (M3)

| Method | Path | Permission | Description | Status |
|---|---|---|---|---|
| GET | `/api/v1/nodes/` | `node:read` | List nodes (filters: `status`, `group`, `tag`, `os_family`, `search`) | Local M3 |
| POST | `/api/v1/nodes/` | `node:create` | Register node (+ encrypted credential) | Local M3 |
| GET | `/api/v1/nodes/{id}/` | `node:read` | Node details (no key material) | Local M3 |
| PATCH | `/api/v1/nodes/{id}/` | `node:update` | Update metadata | Local M3 |
| DELETE | `/api/v1/nodes/{id}/` | `node:delete` | Delete (409 if active jobs) | Local M3 |
| POST | `/api/v1/nodes/{id}/test-connection/` | `node:execute` | Queue probe, return 202 and probe_id | Local M3 |
| POST | `/api/v1/nodes/{id}/credentials/` | `credential:write` | Replace automation key (write-only) | Local M3 |
| POST | `/api/v1/nodes/{id}/collect-info/` | `node:execute` | Enqueue `system_info` inventory job | Local M3 |
| GET | `/api/v1/nodes/{id}/metrics/` | `metrics:read` + `node:read` | Latest inventory snapshot (OS, CPU, RAM, disk, uptime) | Local M3, periodic M6 planned |
| GET | `/api/v1/node-groups/` | `node:read` | List groups | Local M3 |
| POST | `/api/v1/node-groups/` | `node:update` | Create group | Local M3 |
| PATCH/DELETE | `/api/v1/node-groups/{id}/` | `node:update` / `node:delete` | Update/delete group | Local M3 |

#### Trust actions under `/api/v1/nodes/{id}/`

| POST suffix | Required permission | Result |
|---|---|---|
| `host-key/discover/` | `node:verify_host` | Collect candidate ID, algorithm and fingerprint without client authentication |
| `host-key/confirm/` | `node:verify_host` | Match candidate ID and independently supplied fingerprint against current endpoint. Reject stale or mismatched candidates with 409 |
| `terminal-credentials/` | `credential:terminal_write` | M5 planned. Set distinct restricted user and write-only key per D-11 |

Creation with a credential also requires `credential:write`. Reject unverified probes, jobs and terminals. Metadata edits cannot set trust or credentials.

### 5.1 Create node (proposed)

```http
POST /api/v1/nodes/ HTTP/1.1
Authorization: Bearer <access>
Idempotency-Key: 33333333-3333-4333-8333-333333333333
Content-Type: application/json

{
  "name": "web-01",
  "hostname": "web-01.example.internal",
  "ip_address": "192.168.1.101",
  "ssh_port": 22,
  "ssh_user": "alam",
  "group_id": "11111111-1111-4111-8111-111111111111",
  "tags": ["web", "ubuntu"],
  "credential": {
    "type": "ssh_private_key",
    "private_key": "-----BEGIN OPENSSH PRIVATE KEY-----\n…\n-----END OPENSSH PRIVATE KEY-----"
  }
}
```

```json
{
  "id": "11111111-1111-4111-8111-111111111111",
  "name": "web-01",
  "hostname": "web-01.example.internal",
  "ip_address": "192.168.1.101",
  "ssh_port": 22,
  "ssh_user": "alam",
  "os_family": "debian",
  "status": "unknown",
  "group_id": "11111111-1111-4111-8111-111111111111",
  "tags": ["web", "ubuntu"],
  "credential": { "type": "ssh_private_key", "fingerprint": "SHA256:…" },
  "host_key_status": "unverified",
  "created_at": "2026-12-27T10:00:00Z",
  "updated_at": "2026-12-27T10:00:00Z"
}
```

Poll server details for optional `collection_status` after a collection request and read the latest successful metrics. PATCH accepts a null group_id to ungroup a server. The response **never** includes `private_key`.

### 5.2 Probe result

Poll `GET /api/v1/probes/{id}/` with `node:execute` for the target. The pending response contains `status` queued or running. The final response includes checks.

```json
{
  "node_id": "11111111-1111-4111-8111-111111111111",
  "status": "online",
  "latency_ms": 42,
  "host_key_fingerprint": "SHA256:…",
  "checks": { "tcp": true, "auth": true, "host_key": true, "python3": true, "sudo": false },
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
| POST | `/api/v1/jobs/` | `job:create` | Create a pending or queued execution job |
| GET | `/api/v1/jobs/` | `job:read` | List jobs (filters: `status`, `playbook`, `node`, `created_by`, date range) |
| GET | `/api/v1/jobs/{id}/` | `job:read` | Job details + per-target results |
| POST | `/api/v1/jobs/{id}/cancel/` | `job:cancel` | Request cancellation |
| GET | `/api/v1/jobs/{id}/logs/` | `job:read` | Captured stdout/stderr (paginated/truncated marker) |
| POST | `/api/v1/jobs/{id}/approve/` | `job:approve` | Approve a `pending_approval` job (M6) |
| POST | `/api/v1/jobs/{id}/reject/` | `job:approve` | Reject (M6) |

### 7.1 Create job (M6 example)

D-13 applies. The example assumes an eligible second Admin and a configured versioned vault reference for the LAMP password. Return 409 `approver_unavailable` if no independent approver exists. Approve/reject requires a reason and matching `request_revision`. Return 403 for self-decision or insufficient grants and 409 for stale or decided requests. Only committed queued jobs reach Celery.

```http
POST /api/v1/jobs/ HTTP/1.1
Authorization: Bearer <access>
Idempotency-Key: 33333333-3333-4333-8333-333333333333
Content-Type: application/json

{
  "playbook": "install_lamp",
  "targets": {
    "node_ids": ["11111111-1111-4111-8111-111111111111"],
    "group_ids": ["22222222-2222-4222-8222-222222222222"]
  },
  "params": { "php_version": "8.3" }
}
```

```json
{
  "id": "11111111-1111-4111-8111-111111111111",
  "status": "pending_approval",
  "request_revision": "55555555-5555-4555-8555-555555555555",
  "review": {
    "playbook_version": 1,
    "digest": "sha256:example",
    "risk_level": "high",
    "target_revisions": [
      {"node_id": "11111111-1111-4111-8111-111111111111", "endpoint": "192.168.1.101:22", "host_key_revision": "66666666-6666-4666-8666-666666666666", "credential_version": 1}
    ]
  },
  "playbook": { "slug": "install_lamp", "name": "Install LAMP Stack", "risk_level": "high" },
  "params": { "php_version": "8.3" },
  "created_by": "admin",
  "created_at": "2026-12-27T10:10:00Z",
  "started_at": null,
  "finished_at": null,
  "targets": [
    { "node_id": "11111111-1111-4111-8111-111111111111", "node_name": "web-01", "status": "pending", "exit_code": null }
  ]
}
```

### 7.2 Job detail with results (separate completed job)

```json
{
  "id": "77777777-7777-4777-8777-777777777777",
  "status": "failed",
  "playbook": { "slug": "install_lamp", "name": "Install LAMP Stack" },
  "created_by": "admin",
  "created_at": "2026-12-27T10:10:00Z",
  "started_at": "2026-12-27T10:10:02Z",
  "finished_at": "2026-12-27T10:12:40Z",
  "request_revision": "88888888-8888-4888-8888-888888888888",
  "targets": [
    { "node_id": "11111111-1111-4111-8111-111111111111", "node_name": "web-01", "status": "succeeded", "changed": 7, "failed": 0, "unreachable": false },
    { "node_id": "22222222-2222-4222-8222-222222222222", "node_name": "db-01", "status": "failed", "changed": 2, "failed": 1, "unreachable": false, "message": "Package mariadb-server not found" }
  ]
}
```

### 7.3 Job status values

`pending_approval` (M6) · `rejected` · `queued` · `running` · `cancelling` · `succeeded` · `failed` · `cancelled`

---

## 8. Audit (M2)

| Method | Path | Permission | Description |
|---|---|---|---|
| GET | `/api/v1/audit-events/` | `audit:read` | List audit events (filters: `actor`, `action`, `target_type`, `date_from`, `date_to`) |

```json
{
  "id": 42,
  "actor": "admin",
  "action": "job.created",
  "target_type": "ExecutionJob",
  "target_id": "11111111-1111-4111-8111-111111111111",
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
| GET | `/api/v1/metrics/` | `metrics:read` | Host/job metric snapshots (M6) |
| GET | `/api/v1/notifications/` | `dashboard:read` | User notifications (M6) |

---

## 10. Rate limits and retries

Apply the [per-operation budgets](API_SECURITY.md#proposed-initial-limits) and [error handling rules](API_ERROR_CODES.md). A timeout does not establish whether work committed.

## 11. Using the contract

Import [POSTMAN_COLLECTION.json](POSTMAN_COLLECTION.json) into Postman. The default `baseUrl` deliberately uses an invalid hostname. Once a disposable HTTPS lab exists, set a local value ending in `/api/v1` without a trailing slash. Never run the full collection as a batch. It contains destructive actions.

1. Send `health`, then `csrf`. Keep the cookie jar enabled. Set `csrfToken` locally from the response and use test-only secrets. Replace example UUIDs and request values. JSON-escape multiline private keys when substituting into raw JSON. Never synchronize or export populated variables.
2. Send `login` and use the returned access token as local `accessToken`. Refresh relies on the cookie jar. Run `me` and `nodes`. Set `nodes_id` before node actions. Verification requires independent evidence.
3. For a trusted lab node use `collectInfo` and copy its ID into `jobs_id`. Inspect `job` and `jobLogs`. Each `{{$guid}}` generates a new idempotency key per send. For retry testing replace this with a fixed local UUID before the first attempt and reuse it only for that action.
4. Log out, clear local secrets and discard any saved sensitive responses. No collection scripts capture credentials.

Update the YAML first. With PyYAML installed run `python docs/tools/render_api.py` to rebuild indexes and collection, then `python docs/tools/render_api.py --check`. Validate against the [OpenAPI specification](https://spec.openapis.org/oas/v3.1.0.html) and [Postman 2.1 schema](https://schema.getpostman.com/json/collection/v2.1.0/collection.json). At M1 compare the implemented subset from drf-spectacular (`/api/schema/`, UI `/api/docs/`) with the draft in CI. Keep future routes out of runtime discovery until implemented.

---

## Terminal API (M5 design)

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

D-12 requires `POST /api/v1/auth/mfa/step-up/` with `{"otp":"11111111-1111-4111-8111-111111111111"}` before session creation. On success the session endpoint returns 201 with `session_id`, `ticket` and `expires_at` (30 seconds, no-store). Reject stale MFA with 403. Require an allowed Origin and first frame `{"type":"auth","ticket":"11111111-1111-4111-8111-111111111111"}`. Deny invalid, reused, wrong-session or expired tickets before opening a PTY. Reconnect needs a fresh session. Only owners may control it. Admins use `POST /api/v1/terminal/sessions/{id}/revoke/` with `terminal:revoke`. Audit revocation and disconnect immediately.

Events:

- `input`: terminal keystrokes
- `output`: terminal output
- `resize`: PTY columns/rows
- `ping`: connection keepalive
- `close`: server/client close reason
- `warning`: idle/expiry/policy warning

Every session open, close, timeout, revoke, host-key mismatch, and authorization failure is audited.

## Server operations and future integrations

Live Terminal remains in M5. The remaining [operations backlog](DEVELOPMENT_PLAN.md#server-operations-backlog) is proposed after M7. See the [operation index](API_ENDPOINT_MATRIX.md) for exact methods, response types and pagination. D-13 applies to every change, including shortcuts and scheduled launches.

| Work | Workflow and guardrails |
|---|---|
| OPS-01 CSV | Preview up to 1,000 UTF-8 rows at `/nodes/import/`. Use the schema header and 1-based data rows. Duplicate or invalid rows return row errors. Bind the preview to its owner for 15 minutes. Confirm selected valid rows once at `/nodes/import/confirm/`, rechecking uniqueness and authorized credential references. Store nodes as unverified. |
| OPS-03 Services | Read allowed services and submit start, stop or restart by exact service name. Recheck final state. |
| OPS-04 Packages | Filter the installed inventory with `update_available=true`, review names and submit only eligible packages. Verify versions per target. |
| OPS-05 Schedules | Validate five-field cron and IANA timezone. Recompute next run on enable. Skip nonexistent local times, run repeated times once and prevent overlapping jobs. Recheck the creator, policy and window at each occurrence. Each gated occurrence needs its own decision. |
| OPS-06 Retry | Select a nonempty subset of failed or unreachable targets from a finished job. Recheck original scope, create a linked job and preserve the prior outcome. |
| OPS-07 Windows | Enforce UTC start inclusive and end exclusive. Within a policy allow the union of intervals, intersect all applicable policies. No matching policy adds no restriction. Check at submission and dispatch. Block changes outside a window and leave reads available. |
| OPS-08 Alerts | Trigger once after sustained values above threshold. Resolve on recovery. Missing samples are unknown and break the duration streak. |
| OPS-09 Logs | Require an approved service and UTC time range up to 24 hours. Cap pages and redact data. Audit access. |
| OPS-10 Backups | Track client backup jobs separately from Master recovery. For periodic runs schedule the registered server_backup playbook. Restore requires the original node, a verified backup and independent approval. |
| OPS-11 Comparison | Compare distinct authorized nodes. Preserve both snapshot times and unknown fields. |
| OPS-12 Drift | An Admin pins a reviewed baseline. Report changes and stale samples without automatic remediation. |
| OPS-13 Files | Browse server-issued directory IDs under configured roots. Place only preapproved artifacts by ID and basename. Reject traversal, symlink escapes, private keys and uncontrolled paths. Require independent review. |
| OPS-14 Templates | Save a versioned configuration using a catalog entry and validated non-secret parameters. Each revision creates a new immutable record. Check both versions on launch. |
| OPS-15 AI | Only sanitized facts enter a proposal. Require explicit human submission and a separate approval for any executable proposal. An explanation alone cannot launch. |
| Future | Read-only job streams use [ticketed WSS](WEBSOCKET_EVENTS.md). [Webhooks and scoped API tokens](API_SECURITY.md#future-integrations-after-m7) require separate enablement. |

Example of a single-target low-risk `POST /api/v1/jobs/` body using an already trusted node and a fresh idempotency key

```json
{
  "playbook": "system_info",
  "targets": {"node_ids": ["11111111-1111-4111-8111-111111111111"]},
  "params": {}
}
```
