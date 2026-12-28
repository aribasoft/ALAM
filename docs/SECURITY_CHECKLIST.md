# SECURITY CHECKLIST — ALAM

> **Status:** Baseline checklist for implementation and release. Items apply from Milestone 1 onward; at audit time (2026-12-27) **no code exists**, so every implementation item is unchecked by definition. Review per PR (relevant sections) and formally at every release (`RELEASE_AND_DEPLOYMENT.md` §3).
> Related: `SECURITY_ARCHITECTURE.md`, `AUTHENTICATION_AND_RBAC.md`, `TESTING_STRATEGY.md` (SEC-T01..T14), `PROJECT_AUDIT.md` (SEC-01..SEC-16).

**How to use:** Copy the relevant section into the PR description, tick items with evidence (test name, command output, screenshot reference). Do not check an item you have not verified.

---

## A. Secrets & credentials

- [ ] No real secrets, keys, tokens, passwords, or customer data in code, tests, fixtures, docs, commit history, or CI logs.
- [ ] `.env` ignored by git; `.env.example` contains only placeholders and is updated when new vars are added.
- [ ] `ALAM_MASTER_KEY` generated with sufficient entropy, stored outside the repo and in the backup secret store, never logged or returned by any API.
- [ ] Django `SECRET_KEY` and DB/Redis credentials generated per environment; production settings fail fast if missing (`DJANGO_DEBUG` false required).
- [ ] Redaction filter removes Authorization/Cookie/`password`/`token`/`private_key` values from logs; tested.
- [ ] CI secret scan enabled and required.
- [ ] Management commands that read secrets never echo them (`no_log`, no debug prints).

## B. Authentication & session

Local M2 evidence is in [test_auth.py](../backend/tests/test_auth.py) and [App.test.tsx](../frontend/src/App.test.tsx). These cover session rotation and reuse, CSRF, token expiry, concurrent Admin deactivation, MFA replay, one-use recovery, access denial, audit immutability and UI routing. Production policy and hosted checks remain open.

- [ ] Passwords hashed with Argon2; validators enforce length/weakness policy.
- [ ] JWT access tokens short-lived (default 15 min); refresh rotation + blacklist on logout; reuse rejected.
- [ ] ADR-001 implemented consistently (no tokens in `localStorage` unless ADR explicitly revised).
- [ ] Generic login errors; uniform timing; login rate limit with backoff; failed attempts audited.
- [ ] MFA (TOTP) available; replay rejected; recovery codes hashed and single-use; Admin MFA enforcement enabled when policy flag set (M6).
- [ ] Deactivated/role-changed user loses access immediately; no self-elevation; last-admin guard.
- [ ] Session/token secrets never in URLs or logs.

## C. Authorization (RBAC)

- [ ] Default-deny permission class on every endpoint; explicit permission per view.
- [ ] Role matrix from `AUTHENTICATION_AND_RBAC.md` covered by parametrized role tests.
- [ ] Object-level scoping where applicable (jobs, playbooks, nodes, audit).
- [ ] UI role gating is presentation only; server enforces every action.
- [ ] Self-approval prohibited for approval-gated jobs; last-admin protections tested.

## D. Input validation & injection

- [ ] All inputs validated by serializers/forms with strict types; identifiers (hostname, IP, port, username, tag, group) regex/allow-list validated.
- [ ] Inventory-injection characters (newline, `=`, `#`, spaces, quotes) rejected — SEC-T01/T09 tests.
- [ ] Playbook path canonicalized and bound to `ALAM_PLAYBOOK_DIR`; traversal/symlink rejected — SEC-T08.
- [ ] Parameter schemas reject unknown keys and wrong types — SEC-T10.
- [ ] No `eval`, `exec`, `pickle` of untrusted data, `shell=True`, or SQL string interpolation.
- [ ] File uploads (if ever added) validated by type/size/path and stored outside webroot.

## E. SSH & credential handling

- [ ] SSH private keys/passwords encrypted at rest (AES-GCM envelope, `ALAM_MASTER_KEY`); ciphertext only in DB.
- [ ] Credentials write-only through API; never returned in serializers, logs, errors, or audit metadata — SEC-T01/T02.
- [ ] Host-key verification enabled (`StrictHostKeyChecking=yes`) with per-node verified public host key per D-11; mismatch blocks and audits — SEC-T12.
- [ ] Playbook runner never disables host-key checking; `ALAM_ALLOW_HOST_KEY_MISMATCH` default false and documented as lab-only.
- [ ] Run as unprivileged OS user; no cluster-wide sudo beyond explicit per-playbook `become`.
- [ ] Credentials removed from temp dirs after job; temp dirs `0700`.

## F. Ansible & job execution

- [ ] Playbooks reviewed for `shell`/`command` misuse, `curl | bash`, secret exposure; `no_log` on secret tasks.
- [ ] `configure_ssh.yml` fails safe and requires explicit confirmation param; risk level `critical`.
- [ ] New playbooks disabled by default until Admin enables after review.
- [ ] Job limit=targets → only approved targets touched — SEC-T11.
- [ ] Job timeout, cancellation, and stale-job reconciler tested; double-claim impossible.
- [ ] Per-job isolated temp directories; no shared temp filenames.
- [ ] Job list/detail paginated and filterable.

## G. Web & API security (once frontend exists)

- [ ] HTTPS enforced (HSTS), secure cookies (`Secure`, `HttpOnly`, `SameSite`), CSRF strategy per ADR-001.
- [ ] CORS allow-list from `CORS_ALLOWED_ORIGINS` only; no wildcard with credentials.
- [ ] Security headers + CSP for SPA (M6); tested by header check.
- [ ] Job logs / user-controlled strings rendered as text only; no `dangerouslySetInnerHTML` — SEC-T13.
- [ ] Error responses use envelope and never expose stack traces/secrets in production.
- [ ] Rate limiting on auth and resource-heavy endpoints; payload size limits.
- [ ] OpenAPI docs access appropriate for environment (disable/restrict schema in prod if required by policy).

## H. Audit logging

- [ ] Models are append-only (block update/delete in API and ORM paths where feasible).
- [ ] Audit events emitted for listed auth/admin/job/playbook/credential/approval events.
- [ ] Audit metadata excludes secrets and private keys.
- [ ] Audit retention respects `ALAM_AUDIT_RETENTION_DAYS`; purge documented.
- [ ] High-risk actions (credential view/rotate, playbook enable, approval, user role change) audited.

## I. Data & database

- [ ] PostgreSQL not exposed publicly; least-privilege DB role; strong generated password.
- [ ] Redis bound to loopback/internal only; no exposed broker.
- [ ] Backups encrypted, access-controlled, tested by restore drill (M7); master key backed up separately.
- [ ] No sensitive data in plaintext logs/analytics; job logs redacted.
- [ ] Migrations reviewed for safe expand/contract; backup before migrate (release checklist).

## J. Infrastructure & deployment

- [ ] OS hardened: non-root sudo user, SSH keys only, password auth disabled, firewall default deny, unattended upgrades, time sync.
- [ ] Services run as dedicated unprivileged user with systemd sandboxing flags where compatible.
- [ ] `/etc/alam/alam.env` is `0640`, owned `root:alam`; `/etc/alam` is `0750`; secrets not in unit files or repo; the initial admin password is not persisted there.
- [ ] Nginx terminates TLS with valid cert, redirects HTTP→HTTPS, sets security headers, limits body size.
- [ ] Metrics endpoint restricted (auth or network allow-list).
- [ ] Prometheus/Grafana optional components secured and not publicly exposed.

## K. Dependencies & supply chain

- [ ] Exact/pinned versions with lockfiles committed (`package-lock.json`, `requirements.txt`/`uv.lock`).
- [ ] Dependency audit run in CI; no unmitigated high/critical CVEs at release.
- [ ] `npm ci` / `pip install --require-hashes`(or equivalent) in CI/deploy.
- [ ] Third-party GitHub Actions pinned by commit SHA where practical (M1+).
- [ ] No unvetted pip/npm packages added without justification in PR.

## L. Backup & recovery

- [ ] Daily PostgreSQL dump + config/playbook backup; restore drill executed and documented (M7-T04).
- [ ] Backup retention and access control documented; offsite copy instructions provided.
- [ ] Master key recovery procedure tested (restore DB + key → credentials decrypt).
- [ ] RTO/RPO recorded in `BACKUP_AND_RECOVERY.md`.

## M. Release & incident readiness

- [ ] `SECURITY_CHECKLIST.md` relevant items verified for the release; accepted risks documented with owner/date.
- [ ] Rollback procedure tested (`RELEASE_AND_DEPLOYMENT.md` §5).
- [ ] `SECURITY.md` private reporting channel published before public release (maintainer action).
- [ ] No `TODO`/debug endpoints/`print` of secrets left in release tag.
- [ ] Incident contacts and runbook pointers (`TROUBLESHOOTING.md`) current.

---

## Review log

| Date | Scope | Reviewer | Result / evidence |
|---|---|---|---|
| 2026-12-27 | Baseline created (docs only) | — | No code exists; checklist initialized |

Add a row each time the checklist is formally reviewed (per milestone exit / release).
