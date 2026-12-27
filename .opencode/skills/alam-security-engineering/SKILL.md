---
name: alam-security-engineering
description: >
  Security engineering guidance for ALAM: threat modeling, authentication,
  RBAC enforcement, SSH credential encryption, host-key verification, Ansible
  execution safety, secrets handling, input validation, logging redaction,
  audit trail, and security review. Use whenever touching auth, permissions,
  credentials, job execution, secrets, user input handling, or reviewing a
  PR for security impact.
---

# ALAM Security Engineering

## Purpose
Protect the ALAM control plane and the servers it manages. ALAM stores SSH credentials and executes privileged automation on Linux hosts; a compromise is high impact. Security is a design invariant, not a review step.

## When to use this skill
- Implementing or modifying authentication, MFA, sessions/tokens, RBAC, or audit.
- Handling SSH credentials, host keys, or secrets of any kind.
- Adding endpoints that accept input, change state, or return sensitive data.
- Writing/reviewing playbooks or runner code that handles secrets or remote hosts.
- Threat-modeling a new feature or preparing a release security sign-off.

## Responsibilities
- Maintain the security invariants from `SECURITY_ARCHITECTURE.md`:
  1. Credentials encrypted at rest (AES-GCM envelope, `ALAM_MASTER_KEY`), write-only API, never in logs/audit/params.
  2. Host-key verification mandatory in every SSH path; mismatch blocks and audits.
  3. Allow-listed playbooks only; path canonicalization; no arbitrary code execution path.
  4. Default-deny RBAC server-side; last-admin guard; no self-elevation; no self-approval.
  5. All security-relevant actions audited (append-only).
  6. Untrusted output (Ansible logs, error strings, node data) is redacted before persistence and rendered as text.
  7. Secrets come from env/secret store; production fails fast on missing; never committed.
- Keep `SECURITY_CHECKLIST.md` actionable and update evidence per milestone; identify gaps as SEC-xx/TD-xx style items.
- Review inputs at boundaries (DB identifiers, SSH params, playbook params, filter/ordering params).

## Required knowledge
- Threat modeling (STRIDE-ish for control plane), trust boundaries (browser, API, worker, runner, SSH, managed node).
- OWASP Top 10/API Top 10 (auth, BOLA/BFLA, injection, SSRF, mass assignment, sensitive data exposure, logging).
- JWT best practices (short access TTL, rotation, blacklist, no localStorage unless ADR), refresh cookie flags, CSRF strategy per ADR-001, TOTP MFA, Argon2, rate limiting.
- AES-GCM/Fernet envelope encryption, key versioning, nonce handling, constant-time comparisons.
- SSH: key types, host-key verification, known_hosts per job, process isolation.
- Ansible risks: `shell`/`command` injection, `curl | bash`, `no_log`, `become`, secret vars.
- PostgreSQL injection via filters/ordering; path traversal; log injection/XSS (text rendering); SSRF on connection tests (arbitrary host/port scanning risk!).
- Docs: `SECURITY_ARCHITECTURE.md`, `SECURITY_CHECKLIST.md`, `AUTHENTICATION_AND_RBAC.md`, `PROJECT_AUDIT.md` (SEC-01..SEC-16), `TESTING_STRATEGY.md`.

## Development workflow
1. Before coding: identify assets touched (credentials? host access? user data?), trust boundaries crossed, and abuse cases (what can a Viewer/Operator do maliciously?).
2. Design controls: validation, permission, encryption, audit, rate limit; prefer existing services/utilities over new ones.
3. Add SEC-T regression tests (`TESTING_STRATEGY.md`): T01–T03 secrets, T04–T07 auth/RBAC/MFA, T08 path traversal, T09 injection, T10 params, T11 target limit, T12 host-key, T13 log XSS, T14 SQLi.
4. Verify with tests, then update `SECURITY_CHECKLIST.md` evidence; add residual risk note if not fully mitigated.
5. For vulnerabilities: report privately per `CONTRIBUTION_GUIDE.md` §5; avoid details in public PR titles.

## Coding standards (security-specific)
- Explicit allow-lists for identifiers/hosts/ports; reject control chars/newlines; validate before use in inventory/commands.
- Never use `shell=True`/`os.system`; no `eval`/`exec`/`pickle`; subprocess with argv only.
- Use `secrets`/`os.urandom` for tokens, keys, nonces; compare secrets constant-time where relevant.
- Credentials: serializer field `write_only=True`; never in `__repr__`/`__str__`; custom error messages that don't echo values.
- Redaction filter as a logging `Filter` on handlers for keys matching authorization/cookie/password/secret/token/key/passphrase; redact Ansible output lines marked with `no_log` results and credential vars.
- Audit events written in the same transaction or via reliable outbox-ish service; never contain secret values.
- Generic auth errors and uniform-ish timing; rate limit login/refresh/connection-test; consider account lockout backoff.
- Connection test endpoint: restrict/rate-limit, timeouts, no response content exfil beyond status codes; SSRF risk: only operator-supplied host/port fields, allow-listed ports maybe, no URL fetching.
- Job launch: validate parameters against schema; reject unknown keys; canonicalize playbook path and ensure inside root; resolve targets server-side, exclude disabled.
- Log/API responses: rendered as plain text in frontend; no HTML.
- Web headers: CSP, HSTS, frame deny; cookie flags per ADR.
- No verbose production errors; debug only with `DJANGO_DEBUG=true` in dev; include request_id instead.

## Testing requirements
- Every security control has a failing-before/passing-after test where feasible.
- Parametrized RBAC tests over every endpoint × role; test deactivated user token invalidation; last-admin guard; self-approval block.
- Credential tests: encrypted at rest, never in API/serializer/logs/audit, wrong key fails closed, key rotation command re-encrypts and old ciphertext inaccessible.
- Host-key mismatch test: connection refused, audited, no fallback to strict=no.
- Runner tests: path traversal, target limit, timeout/cancel, temp dir perms/cleanup, redaction, log cap.
- Frontend: log viewer escaping test; no token in localStorage test (if unit-testable).
- Dependency/secret scan in CI; release sign-off checkbox on `SECURITY_CHECKLIST.md`.

## Common mistakes
- Storing JWT in localStorage; CSRF assumptions wrong for cookie refresh token.
- Returning encrypted credential blob or decrypted key in any API; logging request bodies.
- Setting `StrictHostKeyChecking=no` or accepting changed host keys silently.
- Passing job params/logs unredacted; storing full Ansible artifacts with secrets in DB.
- Letting Operator manage users/playbooks; relying on UI role checks.
- Missing audit on credential changes, user role changes, playbook enable, approvals.
- Unbounded input sizes (log pagination, params JSON, tags), DoS via huge connection-test lists.
- `shell` in playbooks with interpolated params; `curl | bash`.
- Trusting `X-Forwarded-*` headers without configured proxy trust.
- Treating threat model as documentation-only — controls must exist in code and tests.
- Assuming security controls exist: repo is docs-only until code lands; never mark items done in `SECURITY_CHECKLIST.md` without evidence.

## Project-specific instructions
- Roles: Admin / Operator / Viewer; permission strings `resource:action`; default deny (`AUTHENTICATION_AND_RBAC.md`).
- `ALAM_MASTER_KEY` is critical: losing it makes stored SSH credentials unreadable; keep backup; rotate with re-encryption command (planned M3-T03).
- `ALAM_ALLOW_HOST_KEY_MISMATCH` default `false`; only documented lab use.
- `ALAM_APPROVAL_REQUIRED_RISK_LEVELS` default `high,critical` (M6).
- Keep `docs/SECURITY_CHECKLIST.md` and `docs/SECURITY_ARCHITECTURE.md` authoritative; update on design changes.
