# DEVELOPMENT PLAN — ALAM

> **M4 in review.** See the [tracker](../dev-task.md) for current status. M5–M7 are planned.
> Use this to open issues per task. Task IDs: `M<milestone>-T<number>`. Every task should list its ID in the PR/commit body for traceability.

---

## Conventions

- Each task should fit in one pull request where practical; larger tasks are split by checkbox.
- A task is **done** only when: code + tests + docs status label update + CI green are in one merged PR.
- **Priority:** P0 = MVP critical path, P1 = important, P2 = needed for release quality.

---

See the [working prototype scope](PROTOTYPE.md) for the first lab demonstration across M1–M4.

## M1 — Project Foundation

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M1-T01 | Add `.gitignore` (Python, Node, `.env*` except `.env.example`, Ansible artifacts, IDE/OS) | P0 | 0.5h | — |
| M1-T02 | Maintainer: add `SECURITY.md` stub and root `CONTRIBUTING.md` pointer (Apache-2.0 `LICENSE` and `CLA.md` are present) | P0 | 1h | — |
| M1-T03 | Scaffold `backend/` Django project with `config/settings/{base,dev,prod}.py`, env parsing, prod fail-fast validation | P0 | 4h | — |
| M1-T04 | Custom `User` model (`AUTH_USER_MODEL`) with role field placeholder; first migration | P0 | 3h | M1-T03 |
| M1-T05 | Structured logging config with secret-redaction filter; `request_id` middleware; error envelope exception handler | P0 | 4h | M1-T03 |
| M1-T06 | `api` app: `/api/v1/health/`, `/api/v1/health/ready/`, `/api/v1/meta/`; OpenAPI via drf-spectacular | P0 | 4h | M1-T03 |
| M1-T07 | Celery app + Redis config; eager-mode smoke test | P0 | 3h | M1-T03 |
| M1-T08 | Backend tooling: `pyproject.toml` (ruff, pytest, coverage, mypy/pyright); tests for T03/T05/T06 | P0 | 3h | M1-T03..T07 |
| M1-T09 | `frontend/` Vite + React + TS + Tailwind scaffold; router; API client; auth context stub | P0 | 5h | — |
| M1-T10 | Frontend tooling: ESLint, Prettier, Vitest, Testing Library; baseline tests | P0 | 3h | M1-T09 |
| M1-T11 | `.env.example` matching `CONFIGURATION.md` + test asserting all settings vars appear | P0 | 2h | M1-T03 |
| M1-T12 | `ansible/` skeleton: `ansible.cfg`, `inventory/`, `playbooks/`, `roles/`, `group_vars/`, README | P1 | 2h | — |
| M1-T13 | `deployment/nginx/alam.conf` template; `deployment/docker/` decision doc/placeholder | P1 | 2h | M1-T09 |
| M1-T14 | GitHub Actions CI: backend lint/typecheck/tests, frontend lint/typecheck/tests, migration check, secret scan, dependency audit | P0 | 4h | M1-T08, T10 |
| M1-T15 | Enable branch protection (required checks) + PR template + issue templates | P0 | 1h | M1-T14 |
| M1-T16 | Update docs status labels (M1 items → Implemented) and `DEVELOPMENT_SETUP.md` commands verified | P0 | 1h | all M1 |

**M1 exit gate:** see `DEVELOPMENT_ROADMAP.md` M1 acceptance criteria.

---

## M2 — Authentication and Administration

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M2-T01 | Verify ADR-001 token storage, cookie and CSRF contracts | P0 | 1h | — |
| M2-T02 | User model finalization: dedicated Role FK per D-10, Argon2 hashers, password validators | P0 | 4h | M1-T04 |
| M2-T03 | Role/permission map + central DRF permission class; default deny | P0 | 5h | M2-T02 |
| M2-T04 | Token endpoints: `/auth/token/`, `/refresh/`, `/logout/` with rotation + blacklist + generic errors | P0 | 5h | M2-T02 |
| M2-T05 | Login rate limiting/backoff; timing-uniform failure path | P0 | 3h | M2-T04 |
| M2-T06 | `/auth/me/`; user CRUD API with last-admin guard, self-elevation block, deactivate | P0 | 5h | M2-T03 |
| M2-T07 | Audit model + service + read API + wiring for auth/user events | P0 | 6h | M2-T03 |
| M2-T08 | TOTP MFA: enroll/verify/recovery codes (hashed, single-use), replay protection | P0 | 6h | M2-T04 |
| M2-T09 | Backend tests: token lifecycle, RBAC matrix parametrized, audit, rate limit, MFA (SEC-T04..T07) | P0 | 6h | M2-T04..T08 |
| M2-T10 | Frontend: login page, silent refresh, protected routes, role-aware nav, logout | P0 | 6h | M1-T09, M2-T04 |
| M2-T11 | Frontend: Users admin page + Audit read page | P1 | 5h | M2-T06, T07 |
| M2-T12 | Frontend tests: login form, protected route redirect, role gating | P0 | 3h | M2-T10 |
| M2-T13 | Update `API_DOCUMENTATION.md` + `AUTHENTICATION_AND_RBAC.md` statuses; wire audit into all new mutations | P0 | 2h | M2-T07 |

**Additional M2 acceptance checks before M3.** Verify first Admin registration, concurrent registration denial, login redirect, user creation with temporary passwords, recovery emails, one-use reset links, session revocation and MFA management. See [tests](../backend/tests/test_registration.py) and [setup](DEVELOPMENT_SETUP.md).

---

## M3 — Linux Server Management

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M3-T01 | Models: `NodeGroup`, `Node`, `SshCredential`, `NodeSnapshot` + migrations + constraints | P0 | 5h | M2 |
| M3-T02 | Envelope encryption service (`ALAM_MASTER_KEY`, AES-GCM) + decrypt + wrong-key fail-closed + tests | P0 | 6h | M3-T01 |
| M3-T03 | Management command: re-encrypt credentials on master-key rotation | P1 | 3h | M3-T02 |
| M3-T04 | Validators: hostname, IP, port, SSH user, tags, group name; inventory-injection rejection tests | P0 | 4h | — |
| M3-T05 | Node/group serializers + views + RBAC; credential write-only enforcement; delete blocked with active jobs | P0 | 6h | M3-T01, T02, T04 |
| M3-T06 | SSH probe backend interface + worker task (TCP/auth/host-key/python3/sudo checks, timeout) | P0 | 8h | M3-T02 |
| M3-T07 | D-11 HostKeyRevision, independent confirmation and pre-auth verification, credential purpose and rotation | P0 | 5h | M3-T06 |
| M3-T08 | Target resolution service (node ids ∪ group ids, exclude disabled, dedupe) + tests | P0 | 3h | M3-T01 |
| M3-T09 | `system_info.yml` + `disk_report.yml` read-only playbooks; collect-info task; snapshot storage; metrics endpoint | P0 | 6h | M3-T06 |
| M3-T10 | Dashboard summary endpoint (node counts, status, latest metrics, job placeholders) | P0 | 3h | M3-T01 |
| M3-T11 | Backend tests: encryption, secret never serialized/logged (SEC-T01..T03), validation (T09), probe faked, host-key (T12) | P0 | 6h | M3-T05..T07 |
| M3-T12 | Frontend: Nodes list/detail/create/edit, credential form (write-only UI), connection test UX, groups, metrics display | P0 | 10h | M3-T05, T06, T09, T10 |
| M3-T13 | Frontend tests: node form validation, credential never redisplayed, status badges | P0 | 3h | M3-T12 |
| M3-T14 | Lab validation: Ubuntu 24.04 + one RHEL-family host connect + collect facts | P0 | 4h | M3-T06, T09 |
| M3-T15 | Update docs statuses + `LINUX_SERVER_MANAGEMENT.md` verification notes | P1 | 2h | all M3 |

---

## M4 — Ansible Automation

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M4-T01 | Models: `Playbook`, `ExecutionJob`, `JobTarget`, `JobLog` + constraints + indexes | P0 | 5h | M3-T01 |
| M4-T02 | Catalog sync management command: scan `ALAM_PLAYBOOK_DIR`, hash versioning, no auto-enable, path-bound checks + tests | P0 | 5h | M4-T01 |
| M4-T03 | Playbook parameter schema validation module + tests (unknown/extra key rejection) | P0 | 4h | M4-T01 |
| M4-T04 | `ExecutionBackend` interface + fake backend for tests | P0 | 2h | — |
| M4-T05 | `AnsibleRunnerBackend`: per-job private dir (0700), generated inventory, known_hosts from verified public keys, limit=targets, timeout, remove keys after run | P0 | 10h | M4-T04, M3-T02, M3-T07, M3-T08 |
| M4-T06 | D-13 snapshot validation and pre-M6 gate, Celery `execute_job` task: atomic claim, run, event parsing, per-host results, logs with redaction + cap, final state | P0 | 10h | M4-T05 |
| M4-T07 | Cancellation flag + process-group termination | P0 | 4h | M4-T06 |
| M4-T08 | Beat reconciler: stale `running` → `failed` with reason | P0 | 3h | M4-T06 |
| M4-T09 | Jobs/playbooks API + RBAC + `/logs/` + `/cancel/`; audit events for all transitions | P0 | 6h | M4-T06 |
| M4-T10 | Security tests: path traversal (T08), params (T10), limit (T11), redaction, log XSS (T13), double-claim | P0 | 5h | M4-T06 |
| M4-T11 | `install_git.yml` first end-to-end installation playbook; lab validation + idempotency run | P0 | 4h | M4-T06 |
| M4-T12 | Frontend: Playbook Library, launch dialog (targets picker, param form from schema), Jobs list, Job detail with polling + text log viewer | P0 | 12h | M4-T09 |
| M4-T13 | Frontend tests: launch form schema rendering, status badges, log viewer escapes | P1 | 4h | M4-T12 |
| M4-T14 | Update docs statuses + `ANSIBLE_AUTOMATION.md` verification notes | P1 | 2h | all M4 |

---

## M5 — Software Installation Automation

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M5-T01 | Shared `ansible/roles/common/` (safe defaults, OS family checks) as needed | P1 | 4h | M4 |
| M5-T02 | `install_git.yml` finalized + verified (if not fully in M4-T11) | P0 | 2h | M4-T11 |
| M5-T03 | `install_nginx.yml` + param schema + verify | P0 | 6h | M5-T01 |
| M5-T04 | `install_lamp.yml` + params (secret handling `no_log`) + verify | P0 | 8h | M5-T01 |
| M5-T05 | `install_docker.yml` + params + verify | P0 | 5h | M5-T01 |
| M5-T06 | `update_system.yml` + `security_update.yml` + verify | P0 | 4h | M5-T01 |
| M5-T07 | `create_user.yml` + `disable_user.yml` + param validation + verify | P1 | 5h | M5-T01 |
| M5-T08 | `configure_ssh.yml` (fail-safe, critical risk, explicit confirm param) + careful verification on disposable VM | P1 | 6h | M5-T01 |
| M5-T09 | `server_backup.yml`, `disk_report.yml` (finalize), `system_info.yml` (finalize) | P1 | 5h | M5-T01 |
| M5-T10 | CI: ansible-lint + yamllint + syntax check on all playbooks | P0 | 2h | M4-T14 |
| M5-T11 | Risk levels + supports_os metadata for all 12; catalog sync verification | P0 | 2h | M5-T03..T09 |
| M5-T12 | Lab verification matrix (Ubuntu 24.04 + Rocky/AlmaLinux 9), idempotency (`changed=0`) recorded | P0 | 8h | M5-T03..T09 |
| M5-T13 | Per-playbook documentation + security review sign-off per playbook | P1 | 4h | M5-T11 |

---

## M5 — Browser Terminal additions

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M5-T14 | Add `TerminalSession`, `TerminalSessionEvent`, and terminal policy models; migrations | P0 | 6h | M3, M2 |
| M5-T15 | Implement the dedicated `alam-terminal` Channels/Daphne WebSocket bridge with in-process `asyncssh` PTY backend; no terminal Celery worker | P0 | 12h | M5-T14 |
| M5-T16 | Implement D-12 step-up and terminal REST ticket creation (recent MFA step-up + `node:terminal_open`), WebSocket first-frame authentication, session list/close, and node-policy restrictions | P0 | 8h | M5-T15 |
| M5-T17 | Add Node Detail live snapshot refresh and browser terminal UI | P0 | 10h | M5-T16, M3-T09 |
| M5-T18 | Implement idle/maximum timeouts, resize, close, reconnect, redacted metadata/summaries, and append-only session events (raw capture disabled by default) | P0 | 8h | M5-T15 |
| M5-T19 | Lab test terminal from browser on Ubuntu and RHEL-family hosts | P0 | 6h | M5-T17 |
| M5-T20 | Update terminal/API/security/testing docs and feature matrix | P0 | 3h | M5-T19 |

---

## M6 — Monitoring and Security

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M6-T01 | Periodic health probe task + status transition audit (once per transition) + schedule config | P0 | 5h | M3-T06 |
| M6-T02 | `/metrics` with django-prometheus; restrict access (auth/network) | P0 | 4h | M1-T07 |
| M6-T03 | Prometheus scrape config + Grafana dashboard JSON(s) in `deployment/` + alert rules; docs | P1 | 6h | M6-T02 |
| M6-T04 | Approval workflow: `JobApproval`, `pending_approval` state, approve/reject API+UI, D-13 frozen requests, independent decision, audit | P0 | 8h | M4-T06 |
| M6-T05 | Notification model + API + UI bell; job failed/finished + approval requested + node offline events | P1 | 6h | M4-T09, M6-T01 |
| M6-T06 | Optional SMTP email adapter for notifications | P2 | 4h | M6-T05 |
| M6-T07 | Enforce MFA for Admin role (policy flag on) | P0 | 3h | M2-T08 |
| M6-T08 | Security headers + CSP for SPA + HSTS in Nginx template; header tests | P0 | 3h | M1-T13 |
| M6-T09 | Tests: approval rules, notifications, metrics access, transition audit, MFA enforcement | P0 | 5h | M6-T01..T08 |
| M6-T10 | Review + update `SECURITY_CHECKLIST.md` M1–M6 evidence | P0 | 2h | all M6 |

---

## M7 — Enterprise Readiness

| Task | Description | Priority | Est. | Depends |
|---|---|---|---|---|
| M7-T01 | Production Nginx config (TLS, static SPA, proxy, limits, headers) | P0 | 4h | M6-T08 |
| M7-T02 | systemd units: `alam-api` (gunicorn WSGI), `alam-terminal` (Daphne ASGI), Celery worker, Celery beat with sandboxing + `EnvironmentFile` | P0 | 5h | M1-T07, M5-T15 |
| M7-T03 | Deployment runbook validated on fresh Ubuntu 24.04 VM (install/upgrade/rollback) | P0 | 8h | M7-T01, T02 |
| M7-T04 | Backup script + systemd timer + restore drill executed; RTO/RPO recorded | P0 | 6h | M7-T03 |
| M7-T05 | Logrotate/journald retention config; disk-usage notes | P1 | 2h | M7-T02 |
| M7-T06 | Performance pass: seed 20 nodes/100 jobs; measure + fix N+1; document worker concurrency | P1 | 6h | M4, M6 |
| M7-T07 | Docker Compose alternative (optional) in `deployment/docker/` | P2 | 6h | M7-T03 |
| M7-T08 | Release process + `v0.1.0` tag + release notes after all M1–M7 acceptance criteria and the D-01 first-use flow pass; update `CHANGELOG.md` | P0 | 3h | M1–M6, M7-T03, M7-T17 |
| M7-T09 | Community files: `SECURITY.md`, root `CONTRIBUTING.md`, CODEOWNERS, PR/issue templates (LICENSE and CLA already present) | P0 | 3h | M1-T02 |
| M7-T10 | Final dependency audit; SECURITY_CHECKLIST sign-off; docs verification sweep (remove/confirm "Not Yet Verified") | P0 | 4h | all M7 |
| M7-T11 | Create root `run.sh` and modular `scripts/lib/*.sh` installer library | P0 | 8h | M7-T03 |
| M7-T12 | Implement OS/package/PostgreSQL/Redis/Django migration/frontend/systemd/Nginx phases | P0 | 12h | M7-T11 |
| M7-T13 | Generate and persist Django/JWT/PostgreSQL/master secrets in `/etc/alam/alam.env` (`root:alam`, 0640); never store the registration code there | P0 | 6h | M7-T12 |
| M7-T14 | Issue the one-time registration code and dashboard URL after health checks on fresh installations | P0 | 4h | M7-T13 |
| M7-T15 | Implement `run.sh` root boundary, `--install`, `--upgrade`, `--repair`, `--status` (no sudo), `--uninstall`, `--purge-data`, `--unattended`, and idempotent reruns | P0 | 8h | M7-T12 |
| M7-T16 | Automatic HTTPS selection: Let's Encrypt with domain+email, otherwise self-signed for the configured host/IP; always serve HTTPS | P0 | 6h | M7-T12 |
| M7-T17 | Validate install/upgrade/repair/rollback on fresh Ubuntu 24.04 VM, including non-interactive and rerun cases | P0 | 10h | M7-T14,T15,T16 |
| M7-T18 | Uninstall tests: preserve DB and keys by default; delete data only with explicit `--purge-data`; verify master-key recovery copy | P0 | 4h | M7-T17 |
| M7-T19 | Update installation, deployment, backup, troubleshooting, and security docs | P0 | 4h | M7-T17 |

---

## API contract checks

Use [OPENAPI.yaml](OPENAPI.yaml) for the planned wire format and [API_SECURITY.md](API_SECURITY.md) for per-request checks. At M1 add [contract checks](TESTING_STRATEGY.md#api-contract-checks) to M1-T14. At each milestone compare runtime operations with the approved subset. M4 uses polling and M5 adds the [terminal protocol](WEBSOCKET_EVENTS.md). Read-only job streams, outbound webhooks and scoped service tokens are separate post-M7 proposals without estimates.

## Server operations backlog

These work items cover the [feature priorities](FEATURE_MATRIX.md#server-operations-priorities). Live Terminal stays in M5. OPS items are proposed for post-M7 planning and have no estimates yet. Each row describes an acceptance test for the API and dashboard. Split larger items into implementation and test tasks before scheduling them.

Enforce node permissions and audit access on the server. Route infrastructure changes through the existing catalog, approval and job pipeline. Verify denial as well as success for each operation. Implement maintenance windows before scheduled changes, scheduling before scheduled backups, and comparison before drift detection.

| Reference | Feature | Acceptance check |
|---|---|---|
| OPS-01 | Server Bulk Import (CSV) | Preview a CSV with duplicate and invalid rows. Report errors by row, import confirmed valid entries once and require host-key verification before use. Accept credential references only. |
| M5-T14–T20 | Live Terminal | Use M5-T14 through M5-T20 (MOD-1-F8). Verify access with recent MFA and a trusted host key. Deny unauthorized users and audit timeouts. |
| OPS-03 | Service Manager | Show current state and verify the final state after an approved action. Reject services outside the node’s allowed list. |
| OPS-04 | Package Manager | Preview eligible package updates on the selected OS. Run a catalog job and display resulting versions or per-node failures. |
| OPS-05 | Scheduled Automation | Extend MOD-5-F5. Show timezone and next run, support pause and resume, prevent overlapping runs and recheck permissions, windows and approvals at execution. |
| OPS-06 | Failed Job Retry | Create a linked job on explicit confirmation. Exclude successful nodes, revalidate targets and approvals and preserve the original results. |
| OPS-07 | Maintenance Window | Apply timezone-aware windows to manual, retried and scheduled changes. Test both boundaries and record blocked attempts. Keep read-only checks available. |
| OPS-08 | Alert Rules | Configure a threshold and duration. Test sustained breach, duplicate suppression, recovery and missing samples using M6 monitoring data. |
| OPS-09 | Server Log Viewer | Filter authorized sources by service and time. Bound output size, redact secrets and audit access. Reject arbitrary paths and commands. |
| OPS-10 | Backup Manager | Schedule server_backup.yml through Scheduled Automation. Track backup identity, target and outcome. Verify a separately authorized test restore and record its result. |
| OPS-11 | Server Comparison | Compare two authorized snapshots with capture times. Highlight differences in packages, services and selected settings. Mark missing data as unknown. |
| OPS-12 | Configuration Drift Detection | Reuse Server Comparison against a versioned baseline. Report changed settings, flag stale observations and require separate approval for remediation. |
| OPS-13 | File Manager | Scope reads and writes separately. Test denied paths and symlink escapes. Audit changes and route writes through approved jobs. |
| OPS-14 | Software Template Builder | Version templates using catalog playbooks and validated parameters. Reject raw scripts and unknown parameters. Recheck permissions and playbook version at launch. |
| OPS-15 | AI Assistant | Extend MOD-7-F4. Use redacted diagnostic data and show proposed targets, parameters and playbook. Require human approval before any job and prevent direct shell access. |

## Suggested issue label set

`milestone:M1` … `milestone:M7`, `area:backend`, `area:frontend`, `area:ansible`, `area:devops`, `area:security`, `area:docs`, `priority:P0|P1|P2`, `type:feature|fix|docs|security|test|chore`.

## Definition of Done (applies to every task)

- [ ] Code implemented, linted, typechecked.
- [ ] Tests added/updated and passing; CI green.
- [ ] Security implications considered (secret handling, RBAC, validation).
- [ ] Documentation updated in the same PR (status labels reflect reality).
- [ ] Task ID referenced in PR description; commit messages follow Conventional Commits (`DEVELOPER_WORKFLOW.md`).
- [ ] No secrets, no unrelated changes, no broken links.
