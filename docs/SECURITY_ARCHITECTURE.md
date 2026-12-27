# SECURITY ARCHITECTURE — ALAM

> **Status:** Planned security design. **No control in this document is implemented** because the repository contains no application code yet.
> Scope: the ALAM platform (Master Node backend, frontend, workers, Ansible execution, stored credentials, audit). See `SECURITY_CHECKLIST.md` for milestone-tagged implementation items and `PROJECT_AUDIT.md` §9 for the audit findings this design answers.

---

## 1. Security objectives

1. **Only authenticated, authorized users can observe or change managed infrastructure.**
2. **Execution is constrained**: the platform can only run server-registered, schema-validated playbooks against selected nodes — never arbitrary commands.
3. **Client host credentials are protected at rest and in transit**, and never exposed to API clients, logs, or unprivileged users.
4. **Every security-relevant action leaves an immutable audit trail.**
5. **The Master Node is not a root shell for the web tier**: worker compromise must have a bounded blast radius.

---

## 2. Threat model (STRIDE summary)

| Threat | Example | Primary control (Planned) |
|---|---|---|
| **Spoofing** | Stolen token used to call API; MITM to client SSH | Short-lived JWT, refresh rotation/blacklist, MFA for admins, host-key verification, HTTPS only |
| **Tampering** | Operator modifies playbook path/params to run unintended tasks; inventory injection | Playbook registry allow-list, path canonicalization, per-playbook JSON Schema params, strict input validation, inventory generation from validated fields only |
| **Repudiation** | Admin denies running a destructive playbook | Append-only `AuditEvent` with actor, target, timestamp, IP |
| **Information disclosure** | Private SSH key returned by API or written to logs; secrets in job output | Write-only credential endpoints, field-level serializer exclusion, log redaction, `no_log` in playbooks |
| **Denial of service** | Login brute force; job flood; runaway playbook; log flooding | Rate limits, RBAC on job creation, per-job timeout, log size cap, worker concurrency limits |
| **Elevation of privilege** | Viewer creates jobs; Operator manipulates users; command injection on Master; Ansible becomes root on client | Permission matrix enforced server-side; scoped sudo on clients; no shell-string interpolation; runner as unprivileged user |

**Assets:**

| Asset | Sensitivity | Where it lives |
|---|---|---|
| SSH private keys for client nodes | Critical | `SshCredential`, encrypted; decrypted only in worker memory/private temp |
| `ALAM_MASTER_KEY` | Critical | Environment / secret manager (separate from DB) |
| Django `SECRET_KEY`, DB password, Redis password (if enabled) | High | Environment / secret manager |
| User credentials (password hashes, MFA secrets) | High | DB (Argon2 hashes; MFA secret encrypted) |
| JWT signing key | High | Derived from `SECRET_KEY` or dedicated env var |
| Node inventory and metrics | Medium | DB |
| Job logs | Medium (may contain host details) | DB/artifacts, redacted |
| Audit log | High integrity | DB, append-only |

---

## 3. Authentication (summary)

Detailed in `AUTHENTICATION_AND_RBAC.md`.

- Password login (Django hashers, Argon2 preferred) → short-lived access JWT + rotating refresh token.
- Optional-then-mandatory TOTP MFA for privileged roles.
- Generic error messages, rate limiting on login, lockout/backoff policy.
- Tokens signed with server secret; refresh tokens blacklisted on logout/rotation (SimpleJWT `BLACKLIST_AFTER_ROTATION`).

---

## 4. Authorization (RBAC)

- Roles: **Admin**, **Operator**, **Viewer** (see matrix in `AUTHENTICATION_AND_RBAC.md`).
- Permissions checked in DRF views/permission classes on **every** endpoint; default deny.
- Frontend hides/disables UI only as a UX aid; **never** as the enforcement layer.
- Object-level rules where applicable (e.g., a user cannot approve their own high-risk job — dual control proposal for M6).

---

## 5. Secrets and credential management

### 5.1 SSH private keys (envelope encryption)

```text
private_key (plaintext, in memory only)
   │
   ▼ generate random data key (DEK)
encrypt private_key with DEK (AES-256-GCM / authenticated encryption)
   │
   ▼ wrap DEK with ALAM_MASTER_KEY (KEK)
store { ciphertext, nonce, wrapped_dek } in SshCredential
```

Rules:

- `ALAM_MASTER_KEY` comes from the environment/secret store; **never committed**; **backed up separately** from DB dumps (otherwise encrypted keys are lost on restore).
- API credential fields are **write-only**; responses include only `key_fingerprint`/`key_comment` and never the key.
- Plaintext key exists only in worker memory and a `0700` temp directory that is deleted after the job (try/finally).
- Rotation: submitting a new credential creates a new key version; audit the rotation. A documented re-encrypt management command is required for master-key rotation (M3 task).
- Key generation guidance for operators: ed25519 preferred; no passphrase-less root account keys; dedicated `alam` user per node.

### 5.2 Application secrets

| Secret | Source | Handling |
|---|---|---|
| `DJANGO_SECRET_KEY` | env / secret manager | No default in production; startup check fails if missing or weak |
| DB password | env | Same |
| `ALAM_MASTER_KEY` | env | Same; **never stored in DB** |
| JWT signing key | derived from Django secret or dedicated `JWT_SIGNING_KEY` | Decide M2; rotation invalidates tokens |
| MFA TOTP secrets | encrypted at rest like SSH keys | Never returned after setup |

- `.env` is git-ignored; `.env.example` contains placeholders only.
- CI runs a secret scanner (gitleaks/trufflehog) on every push (M1).
- Logging filters redact values of variables matching `KEY|SECRET|PASSWORD|TOKEN`.

---

## 6. SSH and Ansible execution security

| Control | Requirement |
|---|---|
| Host-key verification | `StrictHostKeyChecking=yes` with fingerprint recorded at registration/confirmation; mismatch blocks and audits (see `LINUX_SERVER_MANAGEMENT.md` §3.2) |
| Per-job known_hosts | Generated from DB fingerprints; no shared mutable `known_hosts` |
| Key-only SSH auth | Password auth to clients is not supported by the platform |
| Dedicated automation user | `alam` (or configured) with scoped sudo; no root SSH login |
| Runner isolation | Unprivileged OS user for workers/runners; separate working dirs per job (`0700`); process group termination on cancel/timeout |
| Allow-listed playbooks | Playbook registry + path canonicalization within `ALAM_PLAYBOOK_DIR`; reject `..`, symlink escapes, absolute paths |
| Parameter validation | JSON Schema per playbook; unknown keys rejected |
| Inventory generation | From validated DB fields into YAML/JSON; never string-concatenated INI with raw values |
| No `shell`/`command` with untrusted input | Playbook authoring rule, enforced in review and (where practical) lint/static checks |
| Timeout & cancellation | Hard timeout; cancel terminates process group |
| No arbitrary web shell | API never exposes a command/path endpoint |
| Dependency pinning | `ansible-core`, `ansible-runner`, collections pinned; review collections before adding |
| Redaction | Job logs redacted for known secret patterns before storage/display |

---

## 7. Input validation and injection prevention

| Input | Validation |
|---|---|
| Node name/hostname | Regex-validated; no newlines/spaces/`=`/`#` |
| IP address | `ipaddress` module / Django `GenericIPAddressField` |
| SSH port | Integer 1–65535 |
| SSH user | POSIX username regex |
| Tags / group names | Strict charset |
| Playbook slug | `^[a-z][a-z0-9_]*$` |
| Playbook params | JSON Schema per playbook |
| File paths (playbook, inventory) | Canonicalized and checked to be inside configured root |
| Search/filter params | ORM parameterized queries only (no raw SQL with interpolation) |
| File uploads (future) | Out of MVP scope; if added, type/size validation + separate storage |

**Injection focus areas:** Ansible inventory injection (CR/LF and `=`), variable injection via `extra_vars` keys/values, command injection in any subprocess usage (use argument lists, never `shell=True` with interpolated strings), log injection (escape/strip control characters in rendered log viewer).

---

## 8. Transport and network security

- **Browser ↔ Nginx:** HTTPS only in production; HTTP→HTTPS redirect; HSTS after TLS is stable; TLS 1.2+; security headers (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, CSP for SPA).
- **Nginx ↔ backend:** loopback/unix socket; backend not exposed on public interface.
- **PostgreSQL / Redis:** bound to loopback or private network; password auth enabled; no public exposure.
- **Master ↔ Client:** SSH port configurable per node; key auth; host-key verified.
- **Firewall:** Master allows only 443 (and 80) inbound plus admin SSH from trusted management network.

---

## 9. Web application hardening (frontend + API)

- CSP, XSS-safe rendering (React escaping; no `dangerouslySetInnerHTML` on untrusted log/output content — use text rendering).
- CSRF: if cookie-based refresh/session is chosen, CSRF protections required; with pure Authorization-header JWT, CSRF risk is limited but XSS becomes token-theft risk — see `AUTHENTICATION_AND_RBAC.md` for the token storage decision (ADR-001).
- CORS restricted to the SPA origin in dev; production same-origin via Nginx.
- No directory listing; no stack traces in production error responses (`DEBUG=false`); errors carry `request_id` and are logged server-side.
- Rate limiting on auth and job creation endpoints.
- Dependency vulnerability scanning (`pip-audit`, `npm audit`) + Dependabot alerts.
- Admin interface: if Django admin is enabled, restrict to superuser, optionally behind additional network restriction; prefer using the API-based UI.

---

## 10. Audit logging

See `MONITORING_AND_LOGGING.md` §4 for event list. Security requirements:

- Audit record written for: login success/failure, logout, token refresh failure, user create/update/deactivate, role change, node create/update/delete/credential rotation, connection tests, playbook enable/disable/risk change, job create/approve/reject/cancel/start/finish, audit export.
- Record: `actor` (or `anonymous`), `action`, `target`, `metadata` (redacted), `ip_address` (from trusted proxy config), `created_at` UTC.
- Append-only; UI exposes read-only listing for Admin/Auditor roles.
- Time source: Master Node clock with NTP enabled (documented prerequisite for correlation).

---

## 11. Vulnerability & incident response

- **Reporting:** a `SECURITY.md` security policy (planned, M1) with a private reporting channel (GitHub private vulnerability reporting) and response expectations. Until then, report privately to the maintainer listed in `README.md`.
- **Dependencies:** CI `pip-audit` + `npm audit`; Dependabot; periodic review.
- **Disclosure:** coordinated; no public issue for exploitable vulnerabilities before a fix or mitigation exists.

---

## 11A. Browser terminal security model

The terminal is a high-risk controlled channel, not an unrestricted REST shell endpoint.

Required controls:

| Threat | Control |
|---|---|
| Session hijacking | Authenticated WebSocket handshake, short-lived session token, origin validation, server-side session binding |
| Unauthorized terminal | `node:terminal_open` and related permissions; MFA policy; node/group policy; default-deny |
| Host MITM | Explicit host-key fingerprint confirmation and strict host-key verification |
| Credential exposure | Envelope-decrypted SSH key only in terminal worker memory; never serialized to browser/API/log |
| Privilege abuse | Dedicated automation account, scoped sudo, no passwordless ALL in production |
| Session persistence | Idle timeout, maximum duration, close-on-revocation/logout, reconnect session validation |
| Sensitive output | Redacted command summaries, configurable transcript retention, secret patterns, no private-key output |
| Resource abuse | Concurrent-session limit, bandwidth/line limits, process isolation, worker resource limits |
| Audit gaps | Actor/node/session start/end/timeout/close/revocation events in append-only audit log |

Terminal access must not grant a new Ansible execution path or bypass playbook approval rules.

---

## 12. Hardening roadmap by milestone

| Milestone | Security deliverables |
|---|---|
| M1 | `.gitignore` (secrets), `.env.example` placeholders, CSRF/CORS/security header baseline, secret scan in CI, dependency pinning + audit in CI |
| M2 | JWT auth + refresh rotation + rate limiting, RBAC matrix, audit log model + events, password policy, Argon2 hashing |
| M3 | Envelope-encrypted SSH credentials, host-key verification, input validation + inventory injection tests, worker unprivileged user, credential rotation |
| M4 | Playbook allow-list + path traversal tests, param schemas, runner isolation/timeout/cancel, log redaction, no-shell-rule enforcement |
| M5 | Playbook security review (sudo scoping, `no_log`, idempotency, no `curl | bash`) |
| M6 | Approval workflow for high/critical risk + dual-control option, notifications on security events, MFA mandatory for admins |
| M7 | TLS/HSTS, backup/restore drill, secret rotation runbooks, production checklist sign-off |

---

## 13. Residual risks (accepted/known)

- A compromised Master Node root account can read `ALAM_MASTER_KEY` and decrypt all stored SSH keys. Mitigation is host hardening and least privilege on the Master Node itself; HSM/KMS is future work.
- Ansible playbooks execute with the client `alam` user's sudo rights; a malicious playbook could abuse those rights. Mitigation is review/approval of registered playbooks and narrowed sudo.
- No per-node network isolation is enforced by ALAM; client firewall rules remain the operator's responsibility.
- Job logs may contain sensitive host details (not credentials, if `no_log` and redaction are followed); log retention is configurable.
