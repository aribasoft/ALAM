# AUTHENTICATION AND RBAC — ALAM

> **Status:** Planned (Milestone 2 design). No user model, token endpoint, or permission code exists in the repository.
> Referenced by `API_DOCUMENTATION.md`, `SECURITY_ARCHITECTURE.md`, `DATABASE_DESIGN.md`.

---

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
| Refresh token lifetime | 7 days; **rotated**; old token blacklisted (SimpleJWT blacklist app) |
| Logout | Blacklist current refresh token; audit |
| Token claims | `exp`, `iat`, `jti`, `user_id`, `role` (role re-checked against DB on authorization, not trusted from token forever — check per request or cache with short TTL) |
| Password hashing | Argon2 (Django `PASSWORD_HASHERS`, add `argon2-cffi`; do not use PBKDF2-only defaults if avoidable) |
| Password policy | Minimum length 12; checked against common-password list; no reuse of last N (optional) |
| Rate limiting | Per IP + per username; exponential backoff / temporary lock after repeated failures |
| Username enumeration | Uniform error message and comparable timing |
| Session invalidation | Deactivated user's tokens rejected immediately (is_active check); password change rotates secret/blacklists tokens (design: add `token_version` or use `last_login`/custom claim check) |
| MFA | TOTP (RFC 6238) via `pyotp`/`django-otp`; enrollment flow with QR + recovery codes (recovery codes are hashed); required for Admin role (target M2 basic, enforced M5/M6) |

### 1.3 Token storage in the SPA — ADR-001 (decision required at M2)

| Option | Pros | Cons |
|---|---|---|
| **In-memory access token + refresh in HttpOnly, Secure, SameSite=Strict cookie** *(recommended)* | Refresh token not readable by JS; XSS cannot exfiltrate refresh cookie (CSRF protections apply) | Requires CSRF handling for refresh endpoint; page reload needs silent refresh call |
| `localStorage` access + refresh | Simple | Any XSS steals long-lived refresh token |
| Session cookie (Django session auth) | No JWT handling in SPA; logout server-side | Needs CSRF token handling on all mutating requests; DRF session auth + CSRF setup |

**Recommended:** in-memory access token + HttpOnly refresh cookie, with CSRF token on the refresh endpoint. This **must** be recorded as an ADR in `docs/adr/` when M2 begins and reflected in `API_DOCUMENTATION.md` (cookie vs body for refresh).

---

## 2. Role model

Three built-in roles for MVP, mapped to Django Groups with explicit permissions (or a `Role` model — `DATABASE_DESIGN.md` shows the dedicated-model option):

| Role | Intended user |
|---|---|
| **Admin** | Platform owner/administrator. Full control including users, playbook management, credentials, approvals, audit read |
| **Operator** | Day-to-day sysadmin. Manage nodes, run playbooks/jobs within approved catalog, view logs, cancel own/any jobs |
| **Viewer** | Read-only stakeholder (audit/monitoring). View dashboard, nodes, playbooks, jobs, logs; no changes |

---

## 3. Permission matrix (proposed)

Permission strings are `resource:action` and are enforced server-side on the DRF view/permission class.

| Permission | Admin | Operator | Viewer |
|---|---|---|---|
| `dashboard:read` | ✓ | ✓ | ✓ |
| `node:read` | ✓ | ✓ | ✓ |
| `node:create`, `node:update`, `node:delete` | ✓ | ✓ (delete: own or all — default all) | — |
| `node:execute` (test connection, collect info) | ✓ | ✓ | — |
| `credential:write` (replace SSH key) | ✓ | ✓ | — |
| `playbook:read` | ✓ | ✓ | ✓ |
| `playbook:manage` (sync/enable/disable/risk) | ✓ | — | — |
| `job:read` | ✓ | ✓ | ✓ |
| `job:create` | ✓ | ✓ | — |
| `job:cancel` | ✓ | ✓ | — |
| `job:approve` (approval-gated jobs) | ✓ | ✓? (policy decision — recommended: Admin only, or Operator with dual control) | — |
| `user:read` | ✓ | — | — |
| `user:create`, `user:update`, `user:delete` | ✓ | — | — |
| `role:manage` | ✓ | — | — |
| `audit:read` | ✓ | — (optional: own actions only) | ✓ (read-only auditor variant) |
| `metrics:read` | ✓ | ✓ | ✓ |
| `settings:manage` (system settings) | ✓ | — | — |

**Notes**

- **Default deny:** any permission not listed resolves to denied.
- **No self-elevation:** a user cannot change their own role or permissions.
- **No self-approval (proposal, M6):** the creator of an approval-gated job cannot approve it; a second Admin/approver must. If only one Admin exists, document the exception behavior in M6.
- **Last-admin guard:** refuse to deactivate/demote the last active Admin.
- **Role in token not authoritative:** authorization checks DB role/permissions per request (with a short cache) so role changes take effect immediately.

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
4. Admin accounts: `ALAM_MFA_REQUIRED_FOR_ADMIN=true` blocks login-without-MFA-complete or forces enrollment at next login (policy decided at M2).
5. Recovery codes are single-use, hashed, and regenerate-able by the user after re-auth.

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

- [ ] Users can log in, refresh, and log out; logout invalidates refresh token.
- [ ] Access tokens expire; expired tokens return 401; refresh rotation works; rotated refresh token reuse fails.
- [ ] Login rate limiting and generic errors implemented; tests cover brute-force backoff.
- [ ] Viewer gets 403 on all mutating endpoints; Operator cannot manage users/playbooks; Admin can.
- [ ] Deactivating a user immediately blocks their tokens.
- [ ] Last active Admin cannot be deactivated/demoted.
- [ ] Audit events written for all auth and admin actions with actor/ip/timestamp.
- [ ] MFA enrollment and login verification work for at least one role (TOTP verified by automated test with a fixed secret).
- [ ] Passwords stored with Argon2; no plaintext secret appears in any log/response (tested).
