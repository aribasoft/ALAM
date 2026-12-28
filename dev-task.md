# ALAM development tasks

**M4 in review · 2026-12-28** · 107 implementation tasks across M1–M7. [Run the local foundation](docs/DEVELOPMENT_SETUP.md). The [offline preview](docs/ALAM.html) remains separate.

Local verification covered 55 backend tests (92.41% coverage), ten frontend tests, a real Celery worker, PostgreSQL 16 migrations, Redis 7, browser checks at three widths, dependency audits and secret scanning. No hosted checks or merges are claimed.

Use the [development plan](docs/DEVELOPMENT_PLAN.md) for task IDs, priorities and estimates, the [roadmap](docs/DEVELOPMENT_ROADMAP.md) for acceptance criteria and the [decision log](docs/DECISION_LOG.md) for D-01 through D-13.

## Start here

1. Review M1-T01 through M1-T13, M2-T01 through M2-T13 M3-T01 through M3-T15 and M4-T01 through M4-T14 and run the [local checks](docs/DEVELOPMENT_SETUP.md#6-verification).
2. Verify the [workflow](.github/workflows/ci.yml) on GitHub, enable required checks and complete M1-T14 through M1-T16.
3. Follow M1 → M2 → M3 → M4. After M4, run M5 and M6 in parallel. Complete both before M7. Reserve **M7-T08** for the final release.

| Milestone | Tasks | Plan estimate | REST operations added |
|---|---:|---:|---:|
| [M1 · Foundation](#m1) | 16 | 42.5 h | 3 |
| [M2 · Authentication and administration](#m2) | 13 | 57 h | 24 |
| [M3 · Linux server management](#m3) | 15 | 74 h | 17 |
| [M4 · Ansible automation](#m4) | 14 | 76 h | 9 |
| [M5 · Playbooks and browser terminal](#m5) | 20 | 114 h | 6 |
| [M6 · Monitoring and security](#m6) | 10 | 46 h | 4 |
| [M7 · Installation and release](#m7) | 19 | 109 h | 0 |
| **Total** | **107** | **518.5 h** | **63** |

Estimates include optional work and exclude the post-M7 backlog. P0 marks the critical path, P1 important work and P2 release-quality improvements. A dash in **Needs** means no additional task dependency within the milestone sequence. Short IDs such as T03 refer to the same milestone. **Evidence** stays empty until a test report, PR or sanitized lab record is available.

## First lab demonstration

Use one Ubuntu 24.04 Master and one Ubuntu 24.04 client. These [prototype checks](docs/PROTOTYPE.md) reuse M1–M4 work and add no hours. Use one manual refresh and only read-only `system_info.yml`. Leave scheduled refresh, browser SSH and the production installer for later milestones.

- [ ] **Boot · M1-T03–T07, T09, T13** Verify local HTTPS, readiness and a real worker consuming a test task.
- [ ] **Access · M2-T03–T07, T10** Sign in as Admin and Viewer. Verify logout and audit records. Viewer execution must return 403 without a worker starting.
- [ ] **Trust · M3-T01–T07, T12** Register the client, encrypt the automation key and verify the console fingerprint. Reject unverified or changed host keys before authentication.
- [ ] **Facts · M3-T09–T10, M4-T01–T06, T09, T12** Run twice against one target without escalation. Compare the timestamp, OS, uptime, CPU, memory and disk with the client. Record both job IDs, zero changes and audit events.
- [ ] **Failure and persistence · M3-T13, M4-T10, T13** Reload and confirm saved results. Disconnect the client and verify bounded failure with the prior timestamp. Reject unregistered playbooks before dispatch. Check logs, responses, audit, Redis and temporary files for secret leakage.

## Implementation tracker

Use Planned → In progress → In review → Done. Record blockers in Evidence. Assign an owner when work starts. The checks below expand the source tasks. Milestone closeout excludes the closeout task itself. M7 sign-off precedes tagging, and optional tasks apply only when selected.

## M1

### Foundation

[Development Setup](docs/DEVELOPMENT_SETUP.md) · [Configuration](docs/CONFIGURATION.md) · [Technology Stack](docs/TECHNOLOGY_STACK.md) · [System Architecture](docs/SYSTEM_ARCHITECTURE.md)

- **T03–T08, T11** Pin dependencies, configure separate `POSTGRES_*` variables and define the custom user before the first migration. Migrate a clean PostgreSQL 16 database. Liveness returns 200. Readiness returns 503 on loss of either Redis or PostgreSQL and 200 after recovery.
- **T09–T16** Verify a clean frontend install, build and tests. Include `scripts/` and `tests/` in the scaffold. Run both API checks below in CI, verify the secret scanner with a synthetic fixture (SEC-T14) and require green checks before merge.

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M1-T01 | Add `.gitignore` (Python, Node, `.env*` except `.env.example`, Ansible artifacts, IDE/OS) | P0 | 0.5h | — | Unassigned | In review | Ignore rules checked |
| M1-T02 | Maintainer — add `SECURITY.md` stub and root `CONTRIBUTING.md` pointer (Apache-2.0 `LICENSE` and `CLA.md` are present) | P0 | 1h | — | Unassigned | In review | [Security](SECURITY.md) and [contributions](CONTRIBUTING.md) |
| M1-T03 | Scaffold `backend/` Django project with `config/settings/{base,dev,prod}.py`, env parsing, prod fail-fast validation | P0 | 4h | — | Unassigned | In review | Production startup tests |
| M1-T04 | Custom `User` model (`AUTH_USER_MODEL`) with role field placeholder, first migration | P0 | 3h | M1-T03 | Unassigned | In review | Clean PostgreSQL 16 migration |
| M1-T05 | Structured logging config with secret-redaction filter, `request_id` middleware, error envelope exception handler | P0 | 4h | M1-T03 | Unassigned | In review | Log and envelope tests |
| M1-T06 | `api` app — `/api/v1/health/`, `/api/v1/health/ready/`, `/api/v1/meta/`, OpenAPI via drf-spectacular | P0 | 4h | M1-T03 | Unassigned | In review | Runtime schema and API tests |
| M1-T07 | Celery app + Redis config, eager-mode smoke test | P0 | 3h | M1-T03 | Unassigned | In review | Eager and real worker passed |
| M1-T08 | Backend tooling — `pyproject.toml` (ruff, pytest, coverage, mypy/pyright), tests for T03/T05/T06 | P0 | 3h | M1-T03–T07 | Unassigned | In review | Ruff, mypy, pytest passed |
| M1-T09 | `frontend/` Vite + React + TS + Tailwind scaffold, router, API client, auth context stub | P0 | 5h | — | Unassigned | In review | Chromium at 390, 1024 and 1440 px |
| M1-T10 | Frontend tooling — ESLint, Prettier, Vitest, Testing Library, baseline tests | P0 | 3h | M1-T09 | Unassigned | In review | Lint, typecheck, Vitest and build passed |
| M1-T11 | `.env.example` matching `CONFIGURATION.md` + test asserting all settings vars appear | P0 | 2h | M1-T03 | Unassigned | In review | Template coverage test |
| M1-T12 | `ansible/` skeleton — `ansible.cfg`, `inventory/`, `playbooks/`, `roles/`, `group_vars/`, README | P1 | 2h | — | Unassigned | In review | [Layout](ansible/README.md) present |
| M1-T13 | `deployment/nginx/alam.conf` template, `deployment/docker/` decision doc/placeholder | P1 | 2h | M1-T09 | Unassigned | In review | Nginx syntax and Compose startup passed |
| M1-T14 | GitHub Actions CI — backend lint/typecheck/tests, frontend lint/typecheck/tests, migration check, secret scan, dependency audit | P0 | 4h | M1-T08, T10 | Unassigned | In progress | actionlint and local checks passed. Hosted run pending |
| M1-T15 | Enable branch protection (required checks) + PR template + issue templates | P0 | 1h | M1-T14 | Unassigned | In progress | Templates added. Remote branch rules pending |
| M1-T16 | Update docs status labels (M1 items → Implemented) and `DEVELOPMENT_SETUP.md` commands verified | P0 | 1h | T01–T15 | Unassigned | In progress | Local setup verified. Final status depends on T14–T15 |

## M2

### Authentication and administration

[Authentication And Rbac](docs/AUTHENTICATION_AND_RBAC.md) · [Api Security](docs/API_SECURITY.md) · [Api Permission Matrix](docs/API_PERMISSION_MATRIX.md)

- **T01–T05, T08, T10** Fetch CSRF before login, refresh and logout. Keep access tokens in memory and rotate the Secure, HttpOnly, SameSite=Strict cookie. Reuse revokes the login family. Test TOTP replay, recovery codes and throttling with `Retry-After`.
- **T06–T13** Cover role listing, password change/reset, session revocation and scoped audit reads. Prove Viewer mutation denial, Operator administration denial, last-Admin protection and inactive-user rejection (SEC-T04–T07). Check both API and navigation.

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M2-T01 | Verify ADR-001 token storage, cookie and CSRF contracts | P0 | 1h | — | Unassigned | In review | CSRF, Origin and browser storage checks |
| M2-T02 | User model finalization — dedicated Role FK per D-10, Argon2 hashers, password validators | P0 | 4h | M1-T04 | Unassigned | In review | UUID role FK, Argon2 and password validation |
| M2-T03 | Role/permission map + central DRF permission class, default deny | P0 | 5h | M2-T02 | Unassigned | In review | Role matrix and direct denial tests |
| M2-T04 | Token endpoints — `/auth/token/`, `/auth/token/refresh/`, `/auth/logout/` with rotation + blacklist + generic errors | P0 | 5h | M2-T02 | Unassigned | In review | Cookie rotation, family replay and logout |
| M2-T05 | Login rate limiting/backoff, timing-uniform failure path | P0 | 3h | M2-T04 | Unassigned | In review | Redis counters and Retry-After tests |
| M2-T06 | `/auth/me/`, user CRUD API with last-admin guard, self-elevation block, deactivate | P0 | 5h | M2-T03 | Unassigned | In review | Concurrent Admin deactivation and self-change tests |
| M2-T07 | Audit model + service + read API + wiring for auth/user events | P0 | 6h | M2-T03 | Unassigned | In review | Audit filter and database immutability tests |
| M2-T08 | TOTP MFA — enroll/verify/recovery codes (hashed, single-use), replay protection | P0 | 6h | M2-T04 | Unassigned | In review | Encrypted enrollment, replay, recovery and step-up tests |
| M2-T09 | Backend tests — token lifecycle, RBAC matrix parametrized, audit, rate limit, MFA (SEC-T04–T07) | P0 | 6h | M2-T04–T08 | Unassigned | In review | [Backend tests](backend/tests/test_auth.py) |
| M2-T10 | Frontend — login page, silent refresh, protected routes, role-aware nav, logout | P0 | 6h | M1-T09, M2-T04 | Unassigned | In review | Chromium login, reload and logout |
| M2-T11 | Frontend — Users admin page + Audit read page | P1 | 5h | M2-T06, T07 | Unassigned | In review | Chromium user creation, audit and Viewer denial |
| M2-T12 | Frontend tests — login form, protected route redirect, role gating | P0 | 3h | M2-T10 | Unassigned | In review | [Frontend tests](frontend/src/App.test.tsx) |
| M2-T13 | Update `API_DOCUMENTATION.md` + `AUTHENTICATION_AND_RBAC.md` statuses, wire audit into all new mutations | P0 | 2h | M2-T07 | Unassigned | In review | [API guide](docs/API_DOCUMENTATION.md) and [RBAC](docs/AUTHENTICATION_AND_RBAC.md) |

**Additional M2 acceptance checks before M3.** Verify first Admin registration, concurrent registration denial, login redirect, user creation with temporary passwords, recovery emails, one-use reset links, session revocation and MFA management. See [tests](backend/tests/test_registration.py) and [setup](docs/DEVELOPMENT_SETUP.md).

## M3

### Linux server management

[Linux Server Management](docs/LINUX_SERVER_MANAGEMENT.md) · [Database Design](docs/DATABASE_DESIGN.md) · [Dashboard](docs/DASHBOARD.md)

- **T01–T08, T11** Use UUID domain IDs and bigint event IDs. Confirm the candidate fingerprint independently before authentication. Save the full host key and revision. Endpoint changes, mismatches and rotation invalidate affected access. Test stale candidates, separate identities, encrypted storage and secret-free responses (SEC-T01–T03, T09, T12, T15).
- **T05–T10** Implement 24-hour idempotency for marked operations. A lost response can be retried without dispatching again. Concurrent and conflicting submissions return the documented 409 codes. Wire the active-job deletion guard to real jobs in M4.
- **T09–T14** Compare stored facts on both OS families. Use stored data on page load, filter only inventory rows and keep counts scoped. Distinguish unknown health, disabled nodes, stale samples, missing values and measured zero. Show job widgets as unavailable until M4. Test keyboard focus and 390, 1024 and 1440 px layouts.

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M3-T01 | Models — `NodeGroup`, `Node`, `SshCredential`, `NodeSnapshot` + migrations + constraints | P0 | 5h | M2 | Codex | In review | [models and migration](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T02 | Envelope encryption service (`ALAM_MASTER_KEY`, AES-GCM) + decrypt + wrong-key fail-closed + tests | P0 | 6h | M3-T01 | Codex | In review | [vault tests](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T03 | Management command — re-encrypt credentials on master-key rotation | P1 | 3h | M3-T02 | Codex | In review | [rotate_master_key](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T04 | Validators — hostname, IP, port, SSH user, tags, group name, inventory-injection rejection tests | P0 | 4h | — | Codex | In review | [validation cases](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T05 | Node/group serializers + views + RBAC, credential write-only enforcement, delete blocked with active jobs | P0 | 6h | M3-T01, T02, T04 | Codex | In review | [17 M3 operations](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T06 | SSH probe backend interface + worker task (TCP/auth/host-key/python3/sudo checks, timeout) | P0 | 8h | M3-T02 | Codex | In review | [SSH probe](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T07 | D-11 HostKeyRevision, independent confirmation and pre-auth verification, credential purpose and rotation | P0 | 5h | M3-T06 | Codex | In review | [trust and stale revisions](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T08 | Target resolution service (node ids ∪ group ids, exclude disabled, dedupe) + tests | P0 | 3h | M3-T01 | Codex | In review | [target resolution](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T09 | `system_info.yml` + `disk_report.yml` read-only playbooks, collect-info task, snapshot storage, metrics endpoint | P0 | 6h | M3-T06 | Codex | In review | [Ansible snapshots](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T10 | Dashboard summary endpoint (node counts, status, latest metrics, job placeholders) | P0 | 3h | M3-T01 | Codex | In review | [summary API](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T11 | Backend tests — encryption, secret never serialized/logged (SEC-T01–T03), validation (T09), probe faked, host-key (T12) | P0 | 6h | M3-T05–T07 | Codex | In review | [backend tests](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T12 | Frontend — Nodes list/detail/create/edit, credential form (write-only UI), connection test UX, groups, metrics display | P0 | 10h | M3-T05, T06, T09, T10 | Codex | In review | [Servers UI](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T13 | Frontend tests — node form validation, credential never redisplayed, status badges | P0 | 3h | M3-T12 | Codex | In review | [component tests](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T14 | Lab validation — Ubuntu 24.04 + one RHEL-family host connect + collect facts | P0 | 4h | M3-T06, T09 | Codex | In review | [Ubuntu and Rocky lab](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |
| M3-T15 | Update docs statuses + `LINUX_SERVER_MANAGEMENT.md` verification notes | P1 | 2h | T01–T14 | Codex | In review | [verification notes](docs/LINUX_SERVER_MANAGEMENT.md#local-verification) |

## M4

### Ansible automation

[Ansible Automation](docs/ANSIBLE_AUTOMATION.md) · [Module Architecture](docs/MODULE_ARCHITECTURE.md) · [Api Error Codes](docs/API_ERROR_CODES.md)

- **T01–T06** Freeze targets, revisions, catalog digest, risk, parameters and secret references. Reject gated submissions until M6. Recheck permissions and exact inputs on claim. Dispatch only after commit and reconcile queue failures. Pass IDs to workers and remove private files on every exit.
- **T07–T13** Exercise competing workers, cancellation, timeout, crash recovery and partial host failure. Verify bounded text logs, scoped job totals and polling that stops at completion or access loss. Run SEC-T08, T10, T11, T13 and the applicable T19 checks. Repeat Git installation on Ubuntu with zero changes.

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M4-T01 | Models — `Playbook`, `ExecutionJob`, `JobTarget`, `JobLog` + constraints + indexes | P0 | 5h | M3-T01 | Claude | In review | [models and migration](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T02 | Catalog sync management command — scan `ALAM_PLAYBOOK_DIR`, hash versioning, no auto-enable, path-bound checks + tests | P0 | 5h | M4-T01 | Claude | In review | [catalog tests](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T03 | Playbook parameter schema validation module + tests (unknown/extra key rejection) | P0 | 4h | M4-T01 | Claude | In review | [schema cases](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T04 | `ExecutionBackend` interface + fake backend for tests | P0 | 2h | — | Claude | In review | [fake backend](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T05 | `AnsibleRunnerBackend` — per-job private dir (0700), generated inventory, known_hosts from verified public keys, limit=targets, timeout, remove keys after run | P0 | 10h | M4-T04, M3-T02, M3-T07, M3-T08 | Claude | In review | [runner and lab](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T06 | D-13 snapshot validation and pre-M6 gate, Celery `execute_job` task — atomic claim, run, event parsing, per-host results, logs with redaction + cap, final state | P0 | 10h | M4-T05 | Claude | In review | [lifecycle and drift tests](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T07 | Cancellation flag + process-group termination | P0 | 4h | M4-T06 | Claude | In review | [process cancellation](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T08 | Beat reconciler — stale `running` → `failed` with reason | P0 | 3h | M4-T06 | Claude | In review | [reconciler test](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T09 | Jobs/playbooks API + RBAC + `/logs/` + `/cancel/`, audit events for all transitions | P0 | 6h | M4-T06 | Claude | In review | [API and audit tests](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T10 | Security tests — path traversal (T08), params (T10), limit (T11), redaction, log XSS (T13), double-claim | P0 | 5h | M4-T06 | Claude | In review | [security cases](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T11 | `install_git.yml` first end-to-end installation playbook, lab validation + idempotency run | P0 | 4h | M4-T06 | Claude | In review | [Ubuntu lab](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T12 | Frontend — Playbook Library, launch dialog (targets picker, param form from schema), Jobs list, Job detail with polling + text log viewer | P0 | 12h | M4-T09 | Claude | In review | [browser flow](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T13 | Frontend tests — launch form schema rendering, status badges, log viewer escapes | P1 | 4h | M4-T12 | Claude | In review | [component tests](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |
| M4-T14 | Update docs statuses + `ANSIBLE_AUTOMATION.md` verification notes | P1 | 2h | T01–T13 | Claude | In review | [verification record](docs/ANSIBLE_AUTOMATION.md#11-local-verification) |

## M5

### Playbooks and browser terminal

[Websocket Events](docs/WEBSOCKET_EVENTS.md) · [Security Architecture](docs/SECURITY_ARCHITECTURE.md) · [Ansible Automation](docs/ANSIBLE_AUTOMATION.md)

- **T01–T13** Lint and syntax-check all 12 playbooks. Record OS, risk, supported parameters, first result and second-run `changed=0`. Verify Git, Nginx and Docker on Ubuntu and Rocky/AlmaLinux 9. Test gated playbooks only in the isolated authoring lab until M6.
- **T14–T17** Require a separate restricted SSH identity on port 22. Verify same-login MFA within 300 seconds at issue and redemption. Check exact Origin and atomically consume a 30-second ticket in the first frame within five seconds. Test replay and concurrent redemption.
- **T18–T20** Only owner input resets the 10-minute idle limit. Enforce the two-hour cap. Close on revocation, trust loss, logout or coordination failure. Reconnect with a new session and ticket. Verify 30-day cleanup, disabled raw capture and SEC-T15–T17 on both OS families.

#### Catalog

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M5-T01 | Shared `ansible/roles/common/` (safe defaults, OS family checks) as needed | P1 | 4h | M4 | Unassigned | Planned | — |
| M5-T02 | `install_git.yml` finalized + verified (if not fully in M4-T11) | P0 | 2h | M4-T11 | Unassigned | Planned | — |
| M5-T03 | `install_nginx.yml` + param schema + verify | P0 | 6h | M5-T01 | Unassigned | Planned | — |
| M5-T04 | `install_lamp.yml` + params (secret handling `no_log`) + verify | P0 | 8h | M5-T01 | Unassigned | Planned | — |
| M5-T05 | `install_docker.yml` + params + verify | P0 | 5h | M5-T01 | Unassigned | Planned | — |
| M5-T06 | `update_system.yml` + `security_update.yml` + verify | P0 | 4h | M5-T01 | Unassigned | Planned | — |
| M5-T07 | `create_user.yml` + `disable_user.yml` + param validation + verify | P1 | 5h | M5-T01 | Unassigned | Planned | — |
| M5-T08 | `configure_ssh.yml` (fail-safe, critical risk, explicit confirm param) + careful verification on disposable VM | P1 | 6h | M5-T01 | Unassigned | Planned | — |
| M5-T09 | `server_backup.yml`, `disk_report.yml` (finalize), `system_info.yml` (finalize) | P1 | 5h | M5-T01 | Unassigned | Planned | — |
| M5-T10 | CI — ansible-lint + yamllint + syntax check on all playbooks | P0 | 2h | M4-T14 | Unassigned | Planned | — |
| M5-T11 | Risk levels + supports_os metadata for all 12, catalog sync verification | P0 | 2h | M5-T03–T09 | Unassigned | Planned | — |
| M5-T12 | Lab verification matrix (Ubuntu 24.04 + Rocky/AlmaLinux 9), idempotency (`changed=0`) recorded | P0 | 8h | M5-T03–T09 | Unassigned | Planned | — |
| M5-T13 | Per-playbook documentation + security review sign-off per playbook | P1 | 4h | M5-T11 | Unassigned | Planned | — |

#### Browser terminal

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M5-T14 | Add `TerminalSession`, `TerminalSessionEvent`, and terminal policy models, migrations | P0 | 6h | M3, M2 | Unassigned | Planned | — |
| M5-T15 | Implement the dedicated `alam-terminal` Channels/Daphne WebSocket bridge with in-process `asyncssh` PTY backend, no terminal Celery worker | P0 | 12h | M5-T14 | Unassigned | Planned | — |
| M5-T16 | Implement D-12 step-up and terminal REST ticket creation (recent MFA step-up + `node:terminal_open`), WebSocket first-frame authentication, session list/close, and node-policy restrictions | P0 | 8h | M5-T15 | Unassigned | Planned | — |
| M5-T17 | Add Node Detail live snapshot refresh and browser terminal UI | P0 | 10h | M5-T16, M3-T09 | Unassigned | Planned | — |
| M5-T18 | Implement idle/maximum timeouts, resize, close, reconnect, redacted metadata/summaries, and append-only session events (raw capture disabled by default) | P0 | 8h | M5-T15 | Unassigned | Planned | — |
| M5-T19 | Lab test terminal from browser on Ubuntu and RHEL-family hosts | P0 | 6h | M5-T17 | Unassigned | Planned | — |
| M5-T20 | Update terminal/API/security/testing docs and feature matrix | P0 | 3h | M5-T19 | Unassigned | Planned | — |

## M6

### Monitoring and security

[Monitoring And Logging](docs/MONITORING_AND_LOGGING.md) · [Security Checklist](docs/SECURITY_CHECKLIST.md)

- **T01–T03, T05** Schedule fact refresh, audit each state transition once and scope notifications to recipients. Distinguish user metrics from restricted Prometheus scrapes. Verify alerting, failed-login and job-failure views. Show trends only with timestamped history.
- **T04, T09** Return 409 `approver_unavailable` without a different eligible Admin. Race approve/reject, require reasons and prove at most one enqueue. Reject changed inputs at decision and claim. Run SEC-T18–T19 and verify approved LAMP installation on Ubuntu.
- **T07–T10** Verify Admin MFA, headers, terminal policy restrictions, session failure auditing and retention. Record checklist evidence. Keep optional SMTP independent of core tests.

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M6-T01 | Periodic health probe task + status transition audit (once per transition) + schedule config | P0 | 5h | M3-T06 | Unassigned | Planned | — |
| M6-T02 | `/metrics` with django-prometheus, restrict access (auth/network) | P0 | 4h | M1-T07 | Unassigned | Planned | — |
| M6-T03 | Prometheus scrape config + Grafana dashboard JSON(s) in `deployment/` + alert rules, docs | P1 | 6h | M6-T02 | Unassigned | Planned | — |
| M6-T04 | Approval workflow — `JobApproval`, `pending_approval` state, approve/reject API+UI, D-13 frozen requests, independent decision, audit | P0 | 8h | M4-T06 | Unassigned | Planned | — |
| M6-T05 | Notification model + API + UI bell, job failed/finished + approval requested + node offline events | P1 | 6h | M4-T09, M6-T01 | Unassigned | Planned | — |
| M6-T06 | Optional SMTP email adapter for notifications | P2 | 4h | M6-T05 | Unassigned | Planned | — |
| M6-T07 | Enforce MFA for Admin role (policy flag on) | P0 | 3h | M2-T08 | Unassigned | Planned | — |
| M6-T08 | Security headers + CSP for SPA + HSTS in Nginx template, header tests | P0 | 3h | M1-T13 | Unassigned | Planned | — |
| M6-T09 | Tests — approval rules, notifications, metrics access, transition audit, MFA enforcement | P0 | 5h | M6-T01–T08 | Unassigned | Planned | — |
| M6-T10 | Review + update `SECURITY_CHECKLIST.md` M1–M6 evidence | P0 | 2h | T01–T09 as applicable | Unassigned | Planned | — |

## M7

### Installation and release

[Installation Guide](docs/INSTALLATION_GUIDE.md) · [Release And Deployment](docs/RELEASE_AND_DEPLOYMENT.md) · [Backup And Recovery](docs/BACKUP_AND_RECOVERY.md) · [Troubleshooting](docs/TROUBLESHOOTING.md)

- **T01–T05, T11–T18** On fresh Ubuntu 24.04 verify unattended install in under 60 minutes, interactive setup, both TLS paths, reboot, rerun, repair, pre-upgrade backup and rollback. Verify first-login password change, default data preservation and explicit purge on disposable systems.
- **T04, T06** Restore an encrypted offsite backup with the matching master key. Measure recovery time and data loss. Check query counts and worker concurrency with 20 nodes and 100 jobs.
- **T08, T10, T17–T19** Run the full D-01 flow from `sudo ./run.sh` through first login, independent host verification, separate credentials, facts, terminal, playbook and logs. Require green CI, Playwright, security review and all required milestone evidence before tagging `v0.1.0`.

| ID | Task | Priority | Est. | Needs | Owner | Status | Evidence |
|---|---|---|---|---|---|---|---|
| M7-T01 | Production Nginx config (TLS, static SPA, proxy, limits, headers) | P0 | 4h | M6-T08 | Unassigned | Planned | — |
| M7-T02 | systemd units — `alam-api` (gunicorn WSGI), `alam-terminal` (Daphne ASGI), Celery worker, Celery beat with sandboxing + `EnvironmentFile` | P0 | 5h | M1-T07, M5-T15 | Unassigned | Planned | — |
| M7-T03 | Deployment runbook validated on fresh Ubuntu 24.04 VM (install/upgrade/rollback) | P0 | 8h | M7-T01, T02 | Unassigned | Planned | — |
| M7-T04 | Backup script + systemd timer + restore drill executed, RTO/RPO recorded | P0 | 6h | M7-T03 | Unassigned | Planned | — |
| M7-T05 | Logrotate/journald retention config, disk-usage notes | P1 | 2h | M7-T02 | Unassigned | Planned | — |
| M7-T06 | Performance pass — seed 20 nodes/100 jobs, measure + fix N+1, document worker concurrency | P1 | 6h | M4, M6 | Unassigned | Planned | — |
| M7-T07 | Docker Compose alternative (optional) in `deployment/docker/` | P2 | 6h | M7-T03 | Unassigned | Planned | — |
| M7-T09 | Community files — `SECURITY.md`, root `CONTRIBUTING.md`, CODEOWNERS, PR/issue templates (LICENSE and CLA already present) | P0 | 3h | M1-T02 | Unassigned | Planned | — |
| M7-T11 | Create root `run.sh` and modular `scripts/lib/*.sh` installer library | P0 | 8h | M7-T03 | Unassigned | Planned | — |
| M7-T12 | Implement OS/package/PostgreSQL/Redis/Django migration/frontend/systemd/Nginx phases | P0 | 12h | M7-T11 | Unassigned | Planned | — |
| M7-T13 | Generate and persist Django/JWT/PostgreSQL/master secrets in `/etc/alam/alam.env` (`root:alam`, 0640), never store the registration code there | P0 | 6h | M7-T12 | Unassigned | Planned | — |
| M7-T14 | Issue the one-time registration code and dashboard URL after health checks on fresh installations | P0 | 4h | M7-T13 | Unassigned | Planned | — |
| M7-T15 | Implement `run.sh` root boundary, `--install`, `--upgrade`, `--repair`, `--status` (no sudo), `--uninstall`, `--purge-data`, `--unattended`, and idempotent reruns | P0 | 8h | M7-T12 | Unassigned | Planned | — |
| M7-T16 | Automatic HTTPS selection — Let's Encrypt with domain+email, otherwise self-signed for the configured host/IP, always serve HTTPS | P0 | 6h | M7-T12 | Unassigned | Planned | — |
| M7-T17 | Validate install/upgrade/repair/rollback on fresh Ubuntu 24.04 VM, including non-interactive and rerun cases | P0 | 10h | M7-T14, T15, T16 | Unassigned | Planned | — |
| M7-T18 | Uninstall tests — preserve DB and keys by default, delete data only with explicit `--purge-data`, verify master-key recovery copy | P0 | 4h | M7-T17 | Unassigned | Planned | — |
| M7-T19 | Update installation, deployment, backup, troubleshooting, and security docs | P0 | 4h | M7-T17 | Unassigned | Planned | — |
| M7-T10 | Final dependency audit, SECURITY_CHECKLIST sign-off, docs verification sweep (remove/confirm "Not Yet Verified") | P0 | 4h | Required M7 work except T08 and T10 | Unassigned | Planned | — |
| M7-T08 | Release process + `v0.1.0` tag + release notes after all M1–M7 acceptance criteria and the D-01 first-use flow pass, update `CHANGELOG.md` | P0 | 3h | T10, D-01, M1–M7 checks | Unassigned | Planned | — |

## After M7

The [feature matrix](docs/FEATURE_MATRIX.md) places Live Terminal in M5. The remaining 14 OPS proposals cover 32 REST operations. All are unassigned and unestimated. Apply server-side scope checks and audit both success and denial. Route changes through catalog jobs and approvals.

| ID | Priority | Feature | Needs after M7 | Acceptance check |
|---|---|---|---|---|
| OPS-01 | High | Server Bulk Import (CSV) | — | Preview a CSV with duplicate and invalid rows. Report errors by row, import confirmed valid entries once and require host-key verification before use. Accept credential references only. |
| OPS-07 | High | Maintenance Window | — | Apply timezone-aware windows to manual, retried and scheduled changes. Test both boundaries and record blocked attempts. Keep read-only checks available. |
| OPS-06 | High | Failed Job Retry | — | Create a linked job on explicit confirmation. Exclude successful nodes, revalidate targets and approvals and preserve the original results. |
| OPS-03 | High | Service Manager | — | Show current state and verify the final state after an approved action. Reject services outside the node’s allowed list. |
| OPS-04 | High | Package Manager | — | Preview eligible package updates on the selected OS. Run a catalog job and display resulting versions or per-node failures. |
| OPS-05 | High | Scheduled Automation | OPS-07 | Extend MOD-5-F5. Show timezone and next run, support pause and resume, prevent overlapping runs and recheck permissions, windows and approvals at execution. |
| OPS-10 | High | Backup Manager | OPS-05 | Schedule server_backup.yml through Scheduled Automation. Track backup identity, target and outcome. Verify a separately authorized test restore and record its result. |
| OPS-08 | High | Alert Rules | — | Configure a threshold and duration. Test sustained breach, duplicate suppression, recovery and missing samples using M6 monitoring data. |
| OPS-09 | High | Server Log Viewer | — | Filter authorized sources by service and time. Bound output size, redact secrets and audit access. Reject arbitrary paths and commands. |
| OPS-11 | Medium | Server Comparison | — | Compare two authorized snapshots with capture times. Highlight differences in packages, services and selected settings. Mark missing data as unknown. |
| OPS-12 | Medium | Configuration Drift Detection | OPS-11 | Reuse Server Comparison against a versioned baseline. Report changed settings, flag stale observations and require separate approval for remediation. |
| OPS-13 | Medium | File Manager | — | Scope reads and writes separately. Test denied paths and symlink escapes. Audit changes and route writes through approved jobs. |
| OPS-14 | Medium | Software Template Builder | — | Version templates using catalog playbooks and validated parameters. Reject raw scripts and unknown parameters. Recheck permissions and playbook version at launch. |
| OPS-15 | Future | AI Assistant | — | Extend MOD-7-F4. Use redacted diagnostic data and show proposed targets, parameters and playbook. Require human approval before any job and prevent direct shell access. |

### Other proposals

Keep the eight Future REST operations disabled until explicitly released.

- [ ] Read-only job log stream with one-use tickets, cursor recovery and REST fallback. Keep M4 polling available.
- [ ] Outbound webhooks with approved destinations, signature verification, deduplication and bounded retries.
- [ ] Scoped service tokens with fresh MFA, one-time display, expiry and immediate revocation.
- [ ] Evaluate Wazuh integration separately from the REST proposals.

## Workflow for every task

- [ ] Confirm scope, dependencies and acceptance checks. Include the task ID in the PR.
- [ ] Implement and test success, denial and failure paths. Review credentials, validation, resource scope and audit behavior.
- [ ] Compare runtime routes, permissions, payloads and errors with the current [OpenAPI](docs/OPENAPI.yaml) milestone subset and [endpoint matrix](docs/API_ENDPOINT_MATRIX.md). Keep unreleased operations disabled.
- [ ] Update relevant documentation and status labels in the same PR. Attach sanitized verification evidence and track unrelated defects in the [bug inventory](bugs-inventor.md).
- [ ] Run applicable lint, type, migration, build, test and security checks. Follow the [testing strategy](docs/TESTING_STRATEGY.md) and [review workflow](docs/DEVELOPER_WORKFLOW.md). Mark Done after green CI, review and merge.

For offline contract checks, install PyYAML, jsonschema and openapi-spec-validator in a development environment and run from the repository root.

```sh
python3 docs/tools/render_api.py --check
python3 docs/tools/check_api.py
```
