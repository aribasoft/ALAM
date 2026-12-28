# AUTHENTICATION AND RBAC — ALAM

> **M2 implemented locally.** [Session and permission checks](../backend/authentication/security.py), [MFA](../backend/authentication/factors.py) and [account tests](../backend/tests/test_auth.py) cover the current API. Only user management and audit grants apply at M2. Admin MFA enforcement is configurable.
> Referenced by `API_DOCUMENTATION.md`, `SECURITY_ARCHITECTURE.md`, `DATABASE_DESIGN.md`.

---

## First registration and password recovery

Run `uv run python manage.py registration_code` from backend on the server after migrations. A single installation-wide code is valid for 30 minutes. A replacement invalidates the previous code. Only its keyed digest is stored. Both issuance and registration lock the Admin role. A successful submission fixes the role to Admin, consumes the code and redirects to sign-in. No other user may self-register. Deactivation never reopens enrollment.

The Admin creates subsequent accounts with a role, recovery email and temporary password. Admin resets and new accounts require a password change. Usernames identify logins. Recovery emails are case-insensitively unique. Confirm the address with the intended owner before saving.

The recovery endpoint gives the same response for unknown and active addresses. Celery receives an opaque request ID. The worker creates a 30-minute Django reset token and sends the link using the configured dashboard origin. The browser reads the URL fragment and removes it from the address bar. New requests replace older links. Successful resets consume the request under a row lock, revoke every login and preserve MFA. See [setup and email delivery](DEVELOPMENT_SETUP.md#password-recovery).

## 1. Authentication model

### 1.1 Proposed flow (JWT, DRF SimpleJWT)

```mermaid
sequenceDiagram
    actor U as User
    participant S as SPA
    participant API as Django API
    participant DB as PostgreSQL
    U->>S: username + password (+ TOTP if enabled)
    S->>API: POST /api/v1/auth/token/
    API->>DB: load user, verify hash, check is_active & MFA
    alt valid
        API-->>S: access (short) + refresh (rotating)
        API->>DB: audit auth.login.success
    else invalid / locked / bad OTP
        API-->>S: 401 generic error (rate-limited)
        API->>API: increment rate-limit counter; audit auth.login.failure
    end
    S->>API: API call with Authorization: Bearer <access>
    API-->>S: 200 (or 401 on expiry)
    S->>API: POST /api/v1/auth/token/refresh/ (rotates refresh)
    API-->>S: new access + new refresh
```

### 1.2 Policy (proposed)

| Item | Proposal |
|---|---|
| Access token lifetime | 15 minutes (configurable) |
| Refresh token lifetime | 7 days; **rotated**; only the current refresh JTI is accepted per login. A reused signed token revokes the family |
| Logout | Blacklist current refresh token; audit |
| Token claims | `exp`, `iat`, `jti`, `user_id`, `role` (role re-checked against DB on authorization, not trusted from token forever — check per request or cache with short TTL) |
| Password hashing | Argon2 (Django `PASSWORD_HASHERS`, add `argon2-cffi`; do not use PBKDF2-only defaults if avoidable) |
| Password policy | Minimum length 12; checked against common-password list; no reuse of last N (optional) |
| Rate limiting | Per IP + per username; exponential backoff / temporary lock after repeated failures |
| Username enumeration | Uniform error message and comparable timing |
| Session invalidation | Deactivated user's tokens rejected immediately (is_active check); password change rotates secret/blacklists tokens (design: add `token_version` or use `last_login`/custom claim check) |
| MFA | TOTP (RFC 6238) via `pyotp`/`django-otp`; enrollment flow with QR + recovery codes (recovery codes are hashed); required for Admin role (target M2 basic, enforced M5/M6) |

### 1.3 Token storage in the SPA — ADR-001

Keep short-lived access tokens in memory. Set rotating refresh tokens only in a Secure, HttpOnly, SameSite=Strict cookie. Check CSRF tokens on login, refresh and logout. Rotate on refresh and blacklist on logout. Clear the cookie and close associated terminals on logout.

## 2. Role model

Three built-in roles, backed by the dedicated `Role` model resolved in D-10 (not Django `Group` as the public authorization model), each mapped to explicit permissions:

| Role | Intended user |
|---|---|
| **Admin** | Platform owner/administrator. Full control including users, playbook management, credentials, approvals, audit read |
| **Operator** | Day-to-day sysadmin. Manage nodes, run playbooks/jobs within approved catalog, view logs, cancel own/any jobs |
| **Viewer** | Read-only stakeholder (audit/monitoring). View dashboard, nodes, playbooks, jobs, logs; no changes |

---

## 3. Permission matrix (proposed)

See the [API permission matrix](API_PERMISSION_MATRIX.md) for per-operation restrictions and proposed post-M7 grants. Future grants stay disabled until the corresponding feature is implemented and enabled.

Permission strings are `resource:action` and are enforced server-side on the DRF view/permission class.

| Permission | Admin | Operator | Viewer |
|---|---|---|---|
| `dashboard:read` | ✓ | ✓ | ✓ |
| `node:read` | ✓ | ✓ | ✓ |
| `node:create`, `node:update`, `node:delete` | ✓ | ✓ (delete: own or all — default all) | — |
| `node:execute` (test connection, collect info) | ✓ | ✓ | — |
| `node:verify_host`, `credential:terminal_write`, `terminal:revoke` | ✓ | — | — |
| `credential:write` (automation credential only) | ✓ | ✓ | — |
| `playbook:read` | ✓ | ✓ | ✓ |
| `playbook:manage` (sync/enable/disable/risk) | ✓ | — | — |
| `job:read` | ✓ | ✓ | ✓ |
| `job:create` | ✓ | ✓ | — |
| `job:cancel` | ✓ | ✓ | — |
| `job:approve` (approval-gated jobs) | ✓ (a different Admin than the creator) | — | — |
| `node:terminal_open` | ✓ (recent MFA) | ✓ only when granted (recent MFA) | — |
| `node:terminal_resize`, `node:terminal_input`, `node:terminal_close` | ✓ (active session) | ✓ only when granted (active session) | — |
| `terminal:session_read` | ✓ (own sessions) | ✓ (own sessions, when granted terminal access) | — |
| `terminal:session_read_all` | ✓ | — | — |
| `user:read` | ✓ | — | — |
| `user:create`, `user:update`, `user:delete` | ✓ | — | — |
| `role:manage` | ✓ | — | — |
| `audit:read` | ✓ | — (optional: own actions only) | ✓ (read-only auditor variant) |
| `metrics:read` | ✓ | ✓ | ✓ |
| `settings:manage` (system settings) | ✓ | — | — |

**Notes**

- **Default deny:** any permission not listed resolves to denied.
- **No self-elevation:** a user cannot change their own role or permissions.
- **No self-approval (M6)** follows D-13. Return 409 when no eligible independent Admin exists.
- **Last-admin guard:** refuse to deactivate/demote the last active Admin.
- **Role in token not authoritative:** authorization checks DB role/permissions per request (with a short cache) so role changes take effect immediately.
- **Terminal controls:** Apply D-11 and D-12. Require a separate restricted account. Reading a session never grants control. Opening a terminal requires `node:terminal_open` plus a recent MFA step-up (TOTP within 5 minutes). Node/group/role policy may restrict or deny access but cannot grant permissions, lower MFA, skip host-key verification, or disable audit. Terminal access is independent of the M6 playbook approval workflow (`TerminalPolicy` has no approval field).
- **Session readers:** `terminal:session_read` exposes the caller's own redacted session summaries/events; `terminal:session_read_all` is required to read another user's or any live session and is Admin-only by default.
- **Job approvers:** `job:approve` is Admin-only; the creator cannot approve their own job and a different active Admin must approve it.

---

## 4. Where RBAC is enforced

```mermaid
flowchart LR
    UI["SPA hides/disables controls<br/>(UX only)"] --> REQ["API request"]
    REQ --> AUTH["Authentication (JWT) → user"]
    AUTH --> PERM["DRF permission class checks<br/>role → permission map"]
    PERM -- denied --> E403["403 + audit (optional)"]
    PERM -- allowed --> VIEW["View/service enforces<br/>object-level rules"]
    VIEW --> AUDIT["Write audit event"]
```

- Every non-health endpoint has `IsAuthenticated` + a permission requirement.
- Object-level checks: e.g., job approval self-check, node deletion blocked by active jobs.
- Management commands and Celery tasks that mutate state on behalf of a user receive the actor id explicitly and audit it; scheduled jobs audit as system actor.

---

## 5. MFA (planned, Milestone 2 basic / M5–M6 enforced)

1. User enables MFA: server generates TOTP secret, returns provisioning URI/QR once; secret stored encrypted (same envelope mechanism as SSH keys).
2. User confirms with a valid TOTP code; server stores `mfa_enabled=True` and generates hashed recovery codes shown once.
3. Login requires `otp` when MFA is enabled; TOTP replay protection (reject same value within window — store last used step).
4. When `ALAM_MFA_REQUIRED_FOR_ADMIN=true`, Admins must enroll before accessing privileged endpoints and cannot disable MFA.
5. Eight recovery codes are shown once, stored as keyed hashes and consumed under a database lock. Replacing codes or disabling MFA requires the current password plus a fresh authenticator or unused recovery code. Disabling signs out every session.
6. Sensitive actions, including opening a browser terminal, require a fresh TOTP step-up (validated within the last 5 minutes), not merely an old MFA-enabled session.

---

## 6. Audit events (auth-related)

| Event | When |
|---|---|
| `auth.login.success` | Successful credential (+MFA) login |
| `auth.login.failure` | Bad credential/MFA/inactive/locked |
| `auth.logout` | Logout / refresh blacklisted |
| `auth.token.refresh_failure` | Invalid/reused/blacklisted refresh token (reuse is a signal of token theft) |
| `mfa.enabled` / `mfa.disabled` / `mfa.recovery_used` | MFA lifecycle |
| `user.created` / `user.updated` / `user.deactivated` / `user.role_changed` | Admin actions |
| `password.changed` / `password.reset_by_admin` | Password lifecycle |

---

## 7. Acceptance criteria (Milestone 2)

Local tests cover the cases below for the implemented endpoints. Replay checks use the last accepted time step. Pending enrollment expires after ten minutes and is bound to the initiating session. The optional auditor variant is a Viewer with the auditor flag set through trusted provisioning. The API does not allow assigning this flag.

- [ ] Users can log in, refresh, and log out; logout invalidates refresh token.
- [ ] Access tokens expire; expired tokens return 401; refresh rotation works; rotated refresh token reuse fails.
- [ ] Login rate limiting and generic errors implemented; tests cover brute-force backoff.
- [ ] Viewer gets 403 on all mutating endpoints; Operator cannot manage users/playbooks; Admin can.
- [ ] Deactivating a user immediately blocks their tokens.
- [ ] Last active Admin cannot be deactivated/demoted.
- [ ] Audit events written for all auth and admin actions with actor/ip/timestamp.
- [ ] MFA enrollment and login verification work for at least one role (TOTP verified by automated test with a fixed secret).
- [ ] Passwords stored with Argon2; no plaintext secret appears in any log/response (tested).
