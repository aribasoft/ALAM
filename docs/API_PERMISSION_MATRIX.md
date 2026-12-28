# REST permission matrix

M1–M3 implemented locally. Later stages planned. Roles are default eligibility. Require every grant joined by + and apply [resource restrictions](API_SECURITY.md) on every call. A granted Operator has an explicit terminal grant. An auditor Viewer needs the audit variant. An independent Admin cannot be the job creator. See [socket controls](WEBSOCKET_EVENTS.md).

| Method and path | Required grants or authentication | Eligible roles | Additional conditions |
|---|---|---|---|
| `GET /health/` | `Public` | All | — |
| `GET /health/ready/` | `Public` | All | — |
| `GET /meta/` | `Authenticated` | Admin, Operator, Viewer | — |
| `GET /auth/csrf/` | `Public` | All | — |
| `GET /auth/register/` | `Public` | All | — |
| `POST /auth/register/` | `CSRF` | All | — |
| `POST /auth/forgot-password/` | `CSRF` | All | — |
| `POST /auth/reset-password/` | `CSRF` | All | — |
| `POST /auth/mfa/recovery-codes/` | `Authenticated` | Admin, Operator, Viewer | — |
| `POST /auth/mfa/disable/` | `Authenticated` | Admin, Operator, Viewer | — |
| `POST /auth/token/` | `CSRF` | All | — |
| `POST /auth/token/refresh/` | `Refresh + CSRF` | Cookie holder | — |
| `POST /auth/logout/` | `Authenticated + CSRF` | Admin, Operator, Viewer | — |
| `GET /auth/me/` | `Authenticated` | Admin, Operator, Viewer | — |
| `POST /auth/mfa/setup/` | `Authenticated` | Admin, Operator, Viewer | — |
| `POST /auth/mfa/verify/` | `Authenticated` | Admin, Operator, Viewer | — |
| `POST /auth/mfa/step-up/` | `Authenticated` | Admin, Operator, Viewer | — |
| `GET /users/` | `user:read` | Admin | — |
| `POST /users/` | `user:create` | Admin | — |
| `GET /users/{id}/` | `user:read` | Admin | — |
| `PATCH /users/{id}/` | `user:update` | Admin | Block self-elevation and last Admin demotion. |
| `DELETE /users/{id}/` | `user:delete` | Admin | Block self-delete and last Admin removal. |
| `POST /users/{id}/set-password/` | `user:update` | Admin | — |
| `POST /auth/change-email/` | `Authenticated` | Admin, Operator, Viewer | — |
| `POST /auth/change-password/` | `Authenticated` | Admin, Operator, Viewer | — |
| `GET /roles/` | `user:read` | Admin | — |
| `GET /audit-events/` | `audit:read` | Admin, auditor Viewer | — |
| `GET /nodes/` | `node:read` | Admin, Operator, Viewer | — |
| `POST /nodes/` | `node:create` | Admin, Operator | Require credential:write when including a credential. |
| `GET /nodes/{id}/` | `node:read` | Admin, Operator, Viewer | — |
| `PATCH /nodes/{id}/` | `node:update` | Admin, Operator | — |
| `DELETE /nodes/{id}/` | `node:delete` | Admin, Operator | — |
| `POST /nodes/{id}/credentials/` | `credential:write` | Admin, Operator | — |
| `POST /nodes/{id}/host-key/discover/` | `node:verify_host` | Admin | — |
| `POST /nodes/{id}/host-key/confirm/` | `node:verify_host` | Admin | — |
| `POST /nodes/{id}/test-connection/` | `node:execute` | Admin, Operator | — |
| `GET /probes/{id}/` | `node:execute` | Admin, Operator | — |
| `POST /nodes/{id}/collect-info/` | `node:execute` | Admin, Operator | — |
| `GET /nodes/{id}/metrics/` | `metrics:read + node:read` | Admin, Operator, Viewer | — |
| `GET /node-groups/` | `node:read` | Admin, Operator, Viewer | — |
| `POST /node-groups/` | `node:update` | Admin, Operator | — |
| `PATCH /node-groups/{id}/` | `node:update` | Admin, Operator | — |
| `DELETE /node-groups/{id}/` | `node:delete` | Admin, Operator | — |
| `GET /dashboard/summary/` | `dashboard:read` | Admin, Operator, Viewer | — |
| `GET /playbooks/` | `playbook:read` | Admin, Operator, Viewer | — |
| `POST /playbooks/sync/` | `playbook:manage` | Admin | — |
| `GET /playbooks/{slug}/` | `playbook:read` | Admin, Operator, Viewer | — |
| `PATCH /playbooks/{slug}/` | `playbook:manage` | Admin | — |
| `GET /jobs/` | `job:read` | Admin, Operator, Viewer | — |
| `POST /jobs/` | `job:create` | Admin, Operator | D-13 applies. High and critical jobs stay blocked before M6. |
| `GET /jobs/{id}/` | `job:read` | Admin, Operator, Viewer | — |
| `POST /jobs/{id}/cancel/` | `job:cancel` | Admin, Operator | — |
| `GET /jobs/{id}/logs/` | `job:read` | Admin, Operator, Viewer | — |
| `POST /nodes/{id}/terminal-credentials/` | `credential:terminal_write` | Admin | — |
| `POST /nodes/{id}/terminal/sessions/` | `node:terminal_open` | Admin, granted Operator | D-11 and D-12. Trusted node, distinct identity and recent MFA required. |
| `GET /nodes/{id}/terminal/sessions/` | `terminal:session_read` | Admin, granted Operator | Own only. Other users or live sessions require terminal:session_read_all. |
| `GET /terminal/sessions/{id}/` | `terminal:session_read` | Admin, granted Operator | Own only. Other users or live sessions require terminal:session_read_all. |
| `POST /terminal/sessions/{id}/close/` | `node:terminal_close` | Admin, granted Operator | Owner only. |
| `POST /terminal/sessions/{id}/revoke/` | `terminal:revoke` | Admin | — |
| `POST /jobs/{id}/approve/` | `job:approve` | Independent Admin | Fresh matching revision, reason and separate active Admin required. |
| `POST /jobs/{id}/reject/` | `job:approve` | Independent Admin | Fresh matching revision, reason and separate active Admin required. |
| `GET /metrics/` | `metrics:read` | Admin, Operator, Viewer | — |
| `GET /notifications/` | `dashboard:read` | Admin, Operator, Viewer | — |
| `POST /nodes/import/` | `node:import` | Admin, Operator | — |
| `POST /nodes/import/confirm/` | `node:import + node:create` | Admin, Operator | Check each credential reference and row against the current principal. |
| `GET /nodes/{id}/services/` | `service:read + node:read` | Admin, Operator, Viewer | — |
| `POST /nodes/{id}/services/` | `service:manage + job:create` | Admin, Operator | — |
| `GET /nodes/{id}/packages/` | `package:read + node:read` | Admin, Operator, Viewer | — |
| `POST /nodes/{id}/packages/` | `package:update + job:create` | Admin, Operator | — |
| `GET /schedules/` | `schedule:read` | Admin, Operator | — |
| `POST /schedules/` | `schedule:manage + job:create` | Admin, Operator | — |
| `PATCH /schedules/{id}/` | `schedule:manage` | Admin, Operator | — |
| `DELETE /schedules/{id}/` | `schedule:manage` | Admin, Operator | — |
| `POST /jobs/{id}/retry/` | `job:retry + job:create + job:read` | Admin, Operator | — |
| `GET /maintenance-windows/` | `window:read` | Admin, Operator, Viewer | — |
| `POST /maintenance-windows/` | `window:manage` | Admin | — |
| `DELETE /maintenance-windows/{id}/` | `window:manage` | Admin | — |
| `GET /alert-rules/` | `alert:read` | Admin, Operator | — |
| `POST /alert-rules/` | `alert:manage` | Admin, Operator | — |
| `PATCH /alert-rules/{id}/` | `alert:manage` | Admin, Operator | — |
| `DELETE /alert-rules/{id}/` | `alert:manage` | Admin, Operator | — |
| `GET /nodes/{id}/logs/` | `server_log:read + node:read` | Admin, Operator | — |
| `GET /backups/` | `backup:read` | Admin, Operator | — |
| `POST /backups/` | `backup:create + job:create` | Admin, Operator | — |
| `POST /backups/{id}/restore/` | `backup:restore + job:create` | Admin | — |
| `POST /nodes/compare/` | `node:compare + node:read` | Admin, Operator, Viewer | — |
| `GET /drift/` | `drift:read + node:read` | Admin, Operator | — |
| `POST /drift/baselines/` | `drift:manage + node:read` | Admin | — |
| `GET /nodes/{id}/files/` | `file:read + node:read` | Admin | — |
| `POST /nodes/{id}/files/` | `file:write + job:create` | Admin | — |
| `GET /templates/` | `template:read` | Admin, Operator | — |
| `POST /templates/` | `template:manage + playbook:read` | Admin | — |
| `POST /templates/{id}/launch/` | `template:read + job:create` | Admin, Operator | — |
| `POST /ai/proposals/` | `ai:propose + node:read` | Admin, Operator | — |
| `POST /ai/proposals/{id}/submit/` | `ai:propose + job:create` | Admin, Operator | Require explicit human submission and independent review. |
| `POST /jobs/{id}/logs/ticket/` | `job:read` | Admin, Operator, Viewer | — |
| `GET /webhooks/` | `webhook:read` | Admin | — |
| `POST /webhooks/` | `webhook:manage` | Admin | — |
| `PATCH /webhooks/{id}/` | `webhook:manage` | Admin | — |
| `DELETE /webhooks/{id}/` | `webhook:manage` | Admin | — |
| `GET /access-tokens/` | `token:manage` | Admin | — |
| `POST /access-tokens/` | `token:manage` | Admin | Require fresh TOTP. Intersect requested read scopes with issuer grants. |
| `DELETE /access-tokens/{id}/` | `token:manage` | Admin | — |

Generated from [OPENAPI.yaml](OPENAPI.yaml) with `python docs/tools/render_api.py`.
