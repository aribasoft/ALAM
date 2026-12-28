# DEVELOPMENT ROADMAP — ALAM

> **M4 in review.** See the [tracker](../dev-task.md). M5–M7 remain planned.
> This roadmap refines the phases in `README.md:355-405` into 7 engineering milestones with acceptance criteria. Task-level breakdown: `DEVELOPMENT_PLAN.md`.
> **Module mapping (2026-12-27):** milestones are unchanged; this roadmap now maps delivery work to the seven established ALAM modules (MOD-1..MOD-7). See `FEATURE_MATRIX.md` for feature status and `MODULE_ARCHITECTURE.md` for module boundaries.

**Complexity scale:** S ≈ 1–3 days · M ≈ 1–2 weeks · L ≈ 2–4 weeks · XL ≈ 4+ weeks (one developer, part-time estimates; adjust to team size).

---

[Lab prototype](PROTOTYPE.md) exercises selected M1–M4 tasks before D-01 release acceptance.

## Roadmap at a glance

| # | Milestone | Priority | Complexity | Depends on | Exit criterion |
|---|---|---|---|---|---|
| M1 | Project Foundation | **P0 — Critical** | M | — | Bootable backend+frontend skeleton, CI green |
| M2 | Authentication & Administration | **P0 — Critical** | L | M1 | RBAC + audit log working with tests |
| M3 | Linux Server Management | **P0 — Critical** | L | M2 | Register node, verify SSH, collect facts |
| M4 | Ansible Automation | **P0 — Critical** | XL | M3 | Run registered playbook, full job lifecycle |
| M5 | Playbooks and Browser Terminal | P0 — Critical | L | M4 | 12 catalog playbooks + D-01 browser terminal implemented and verified |
| M6 | Monitoring & Security | P0 — Critical | L | M4 | Health monitoring, approvals, notifications |
| M7 | Enterprise Readiness | P0 — Critical | L | M2–M6 | Installer, production deployment, backup/restore drill, `v0.1.0` release |
| Post | Server operations and AI Assistant | Product priorities below | Unestimated | M7 | Acceptance checks for each OPS item |

```mermaid
flowchart LR
    M1["M1 Foundation"] --> M2["M2 Auth & Admin"]
    M2 --> M3["M3 Server Mgmt"]
    M3 --> M4["M4 Ansible Automation"]
    M4 --> M5["M5 Install Playbooks"]
    M4 --> M6["M6 Monitoring & Security"]
    M5 --> M7["M7 Enterprise Readiness"]
    M6 --> M7
    M7 -.-> OPS["Server operations backlog and future AI Assistant"]
```

---

## Module mapping (established modules)

The seven product modules are fixed names from the ALAM vision and are used across the repository (`FEATURE_MATRIX.md`). Milestones cut across modules; a module is delivered incrementally.

| Module | ID | Milestones | Delivery focus |
|---|---|---|---|
| Centralized Linux Server Management (Node Manager) | MOD-1 | M2 (prereq.) → M3 → M4 | User model/auth prereq.; node/group/credential/snapshot models, SSH probe, target resolution, `system_info`/`disk_report` facts; delete guard for active jobs |
| Ansible Automation Engine | MOD-2 | M1 → M4; M6 hook | Celery/worker skeleton; playbook registry, runner, job state machine, logs, cancellable execution; approval state hook in M6 |
| Application Installation Manager | MOD-3 | M4 → M5 | `install_git` as first E2E installation playbook in M4; `install_lamp`, `install_nginx`, `install_docker`, remaining installation playbooks in M5 |
| Server Monitoring | MOD-4 | M3 → M6 | On-demand inventory/metrics summary and dashboard M3; health checks, Prometheus/Grafana, notifications, security dashboards M6 |
| Configuration Management | MOD-5 | M5; M6+ (PLANNED) | `update_system`, `security_update`, `create_user`, `disable_user`, `configure_ssh`, `server_backup`; scheduled automation UI remains PLANNED |
| Security & Audit Management | MOD-6 | M1–M4, M6, M7 | CI security gates; auth/RBAC/MFA, audit writer, default-deny enforcement; approval workflow and hardening; final checklist sign-off |
| Multi-Server Administration | MOD-7 | M3, M4, M7; Post-M7 | Groups and target resolution M3; N-target job model M4; multi-server scale validation M7; AI fleet selection remains Post-M7 |

---

## Milestone 1 — Project Foundation

**Status:** In progress · **Priority:** P0 · **Complexity:** M
**Modules:** All modules — foundation (MOD-2 automation/worker skeleton; MOD-6 auth/audit foundations and security gates; MOD-1/3/4/5/7 directory and contract placeholders)

### Objectives
Turn the documentation-only repository into a buildable, testable skeleton that matches the planned structure and enforces quality gates from the first commit.

### Features
- Repository scaffold (`backend/`, `frontend/`, `ansible/`, `deployment/`, `scripts/`, `tests/`) matching `README.md:187-231`.
- Django project with split settings (`base`/`dev`/`prod`), custom user model placeholder, `/api/v1/health/` and `/api/v1/health/ready/`.
- Frontend Vite + React + TypeScript + Tailwind shell with login placeholder and API client stub.
- `.gitignore`, `.env.example`, README quick start, CI pipeline.
- `ansible/ansible.cfg` and directory skeleton (no playbooks required yet).

### Technical requirements
- Python 3.12+, Django 5.x LTS (pin exact), DRF, psycopg 3, Celery, Redis client, drf-spectacular, pytest/pytest-django, ruff, mypy/pyright.
- Node LTS, Vite, React, TypeScript, Tailwind, TanStack Query (pin exact); ESLint/Prettier/Vitest.
- PostgreSQL 16 and Redis 7 available (dev via local install or containers).
- GitHub Actions workflow: backend lint/typecheck/tests, frontend lint/typecheck/tests, migration check, secret scan, dependency audit.

### Dependencies
None (first milestone).

### Development tasks
1. Add `.gitignore` (Python, Node, `.env*` except `.env.example`, Ansible artifacts, IDE/OS).
2. Add `SECURITY.md` stub and contribution pointer (`LICENSE` and `CLA.md` are already present).
3. Scaffold `backend/` with `config/settings/{base,dev,prod}.py`, env parsing, logging with redaction filter, `request_id` middleware.
4. Add `api/` app with `/api/v1/health/`, `/api/v1/health/ready/`, error envelope handler, OpenAPI schema route.
5. Add `AUTH_USER_MODEL` (custom user with role placeholder) **before** first migration.
6. Configure Celery app + Redis; add smoke task test with eager mode.
7. Write backend tests: health endpoints, settings prod-fails-without-secret, migration check.
8. Scaffold `frontend/` with Vite + React + TS + Tailwind, router, API client, `npm run build` passing.
9. Add `deployment/nginx/alam.conf` template and `deployment/docker/` placeholder or documented alternative.
10. Create `ansible/ansible.cfg`, `ansible/inventory/`, `ansible/playbooks/` skeleton with README explaining conventions.
11. Add CI workflow with required checks; branch protection on `main` (manual step).
12. Update docs status labels for everything landed.

### Acceptance criteria
- [ ] Fresh clone → `backend` tests pass and `manage.py check` clean using `.env.example` values.
- [ ] `python manage.py migrate` works on a clean PostgreSQL 16; `makemigrations --check` clean in CI.
- [ ] `frontend`: `npm ci`, `npm run lint`, `npm run typecheck`, `npm run build`, `npm test` all pass.
- [ ] `/api/v1/health/` returns 200; `/ready/` returns 503 when Redis/DB unreachable, 200 when both reachable.
- [ ] CI passes on PR and is required for merge; secret scan blocks a planted test secret.
- [ ] `.env.example` covers every env var read by settings (test enforces).
- [ ] No secrets in git history.

### Testing requirements
Health endpoint tests; settings fail-fast test; Celery eager smoke test; frontend render test + API client unit test; CI migration check.

---

## Milestone 2 — Authentication and Administration

**Status:** In review locally · **Priority:** P0 · **Complexity:** L
**Modules:** MOD-6 Security & Audit Management (primary); prerequisites for MOD-1 and all modules

### Objectives
Secure the control plane: users authenticate, roles are enforced server-side, and security-relevant actions are audited.

### Features
- Login / refresh / logout (JWT with rotation + blacklist), `/auth/me/` with role + permissions.
- RBAC: Admin / Operator / Viewer roles and permission matrix (`AUTHENTICATION_AND_RBAC.md`).
- User management API (create/update/deactivate/reset password/change role).
- TOTP MFA enrollment + verification (basic; enforcement for Admin policy flag).
- Audit log model, writer, and read API.
- Login rate limiting.
- Frontend: login page, auth context, protected routes, role-aware navigation, Users page (Admin only), Audit page (read-only).

### Technical requirements
- SimpleJWT + token blacklist app; Argon2 hasher; `pyotp`/`django-otp`; DRF throttle classes.
- Permission class centralizing role → permission checks; tests per role×permission.
- ADR-001 recorded for SPA token storage decision and implemented consistently.
- Audit model with indexes; append-only enforcement.

### Dependencies
M1.

### Development tasks
1. Implement User model (custom, role FK/group mapping), Argon2 hashers, password policy validator.
2. Implement token endpoints with rotation/blacklist, generic errors, rate limits, uniform timing.
3. Implement role/permission map and DRF permission classes; default-deny.
4. Implement users API with last-admin guard and self-elevation block.
5. Implement audit service (`audit_event(actor, action, target, metadata, ip)`), wire into auth & user actions, read API with filters.
6. Implement MFA enrollment/verify/recovery codes (hashed, single-use).
7. Implement frontend login, silent refresh, protected routes, role-based UI gating, Users + Audit pages.
8. Write tests per `TESTING_STRATEGY.md` §6 (SEC-T04..T07) and audit assertions.
9. Document implemented endpoints in `API_DOCUMENTATION.md` (change status to Implemented).

### Acceptance criteria
- [ ] Token lifecycle (login, refresh rotation, reuse rejection, logout blacklist) passes automated tests.
- [ ] Role matrix enforced on every endpoint; Viewer 403 on all mutations; Operator blocked from user/playbook management; tests parametrized over roles.
- [ ] Deactivating a user invalidates access immediately; last Admin cannot be deactivated/demoted/self-elevated.
- [ ] Login rate limit with backoff; brute-force test passes.
- [ ] MFA enroll + login verify works; TOTP replay rejected; recovery code single-use.
- [ ] Audit rows created for all listed auth/admin events with actor, ip, timestamp; no update/delete path.
- [ ] No password/hash/token/MFA secret in logs or API responses (tests).

### Testing requirements
Unit + API tests for auth, RBAC, MFA, audit, rate limit; SEC-T04..T07; frontend component tests for login/protected routes.

---

## Milestone 3 — Linux Server Management

**Status:** Not started · **Priority:** P0 · **Complexity:** L
**Modules:** MOD-1 Centralized Linux Server Management (primary); MOD-7 groups/targets; MOD-4 on-demand snapshot/summary; MOD-6 enforcement

### Objectives
Let Operators register, verify, organize, and inspect Linux servers over SSH with credentials protected at rest and host-key verification enforced.

### Features
- Node CRUD (name, hostname, IP, SSH port, user, group, tags, enabled).
- Node groups CRUD.
- SSH credential submission (write-only) with envelope encryption; rotation.
- Connectivity test (TCP, auth, host-key, python3, sudo check) with timeout.
- Host-key fingerprint confirmation/verification.
- Inventory collection (`system_info`, `disk_report` facts) → `NodeSnapshot`, metrics endpoint.
- Dashboard summary endpoint + frontend Dashboard, Nodes list/detail/form, Node groups, connection test UI.

### Technical requirements
- `cryptography` AES-GCM (or Fernet) envelope encryption using `ALAM_MASTER_KEY`; key versioning.
- SSH probe implemented in worker (e.g., `asyncssh`/`paramiko` or runner ad-hoc — decide at M3) behind an interface, mocked in tests.
- Inventory generation module producing safe YAML/JSON from validated fields.
- Strict validators for hostname/IP/port/user/tags; inventory-injection tests.
- `system_info.yml`, `disk_report.yml` playbooks (read-only).

### Dependencies
M2 (auth/RBAC/audit), M1 (Celery/worker, DB).

### Development tasks
1. Models: `NodeGroup`, `Node`, `SshCredential`, `NodeSnapshot` + migrations.
2. Credential encryption service + rotation + management command for master-key re-encryption.
3. Serializers/views for nodes/groups with RBAC and never-serialized private key.
4. Connectivity probe task + API endpoint + status updates.
5. Host-key fingerprint flow (Admin independently confirms fingerprint and pins full public key per D-11).
6. Targets resolution service (node ids ∪ group ids, exclude disabled, dedupe) with tests.
7. `system_info.yml` + `disk_report.yml` playbooks; collect-info task storing snapshot.
8. Dashboard summary endpoint (counts, status, recent jobs placeholder, latest metrics).
9. Frontend: Nodes CRUD, credential form (password-type input, never redisplayed), connection test, node detail metrics, groups.
10. Tests: validation, encryption roundtrip, key never in output/logs, probe faked, injection rejection (SEC-T01–T03, T09, T12).
11. Update docs.

### Acceptance criteria
- [ ] Create/edit/disable/delete node + group via API and UI; invalid inputs rejected with field errors.
- [ ] Private key never returned or logged; DB stores ciphertext; wrong master key fails closed (tests).
- [ ] Connection test returns success/failure, latency, checks, error within timeout; host-key mismatch blocks and audits.
- [ ] Inventory collection stores OS/distribution/version, CPU, RAM, disk, uptime for Ubuntu 24.04 and one RHEL-family host in the lab.
- [ ] Inventory injection strings (`\n`, `=`, `#`, spaces) rejected in identifiers.
- [ ] Deleting a node with active jobs blocked with 409.
- [ ] Dashboard shows accurate node totals/status.

### Testing requirements
Unit tests for validators/encryption/targets; API tests with mocked probe; SEC-T01–T03, T09, T12; lab verification of two playbooks on two OS families.

---

## Milestone 4 — Ansible Automation

**Status:** In review, [verified locally](ANSIBLE_AUTOMATION.md#11-local-verification) · **Priority:** P0 · **Complexity:** XL
**Modules:** MOD-2 Ansible Automation Engine (primary); MOD-7 multi-target job model; MOD-6 enforcement; playbook content from MOD-3 (`install_git`) and MOD-1 (read-only playbooks)

### Objectives
Deliver the core promise: run server-registered Ansible playbooks against selected nodes from the UI, with a complete, safe, observable job lifecycle.

### Features
- Playbook registry + sync command (scan `ALAM_PLAYBOOK_DIR`, hash→version, disabled-by-default for new entries).
- Playbook parameter schema validation.
- Job creation (playbook + targets + params) with RBAC.
- Celery + Ansible Runner execution: generated inventory, per-job private dir, host-key-verified SSH, limit=targets, timeout, cancellation, log capture + redaction.
- Job state machine + atomic claim + beat reconciler for stale jobs.
- Job list/detail/logs API + per-host results.
- Frontend: Playbook Library page, job launch dialog (target picker + param form), Jobs history, Job detail with live-ish status polling and log viewer (text-rendered).

### Technical requirements
- `ansible-runner` + pinned `ansible-core`; execution backend interface for testability.
- Worker runs as unprivileged OS user; per-job temp dir `0700`; SSH key material in private temp and removed after run.
- Host-key verification (`StrictHostKeyChecking=yes`) with per-job `known_hosts`.
- Allow-list: path canonicalization inside `ALAM_PLAYBOOK_DIR`; reject traversal/symlinks.
- Job status check constraint; conditional update claim; `cancel_requested` handling; timeout enforcement.
- Log redaction; size cap `ALAM_JOB_LOG_MAX_BYTES`.
- Beat schedule: stale-job reconciler.

### Dependencies
M3 (nodes, credentials, targets), M1 (Celery).

### Development tasks
1. Models: `Playbook`, `ExecutionJob`, `JobTarget`, `JobLog` + migrations.
2. Catalog sync management command + tests (hash versioning, no auto-enable, path bound).
3. Param schema validation (JSON Schema subset) + tests.
4. `ExecutionBackend` interface + `AnsibleRunnerBackend` implementation; generated inventory builder with escaping tests.
5. Celery task `execute_job`: claim → run → capture events → persist per-host results/logs → final state; timeout + cancel.
6. Beat reconciler task + tests (stale running → failed).
7. API endpoints + RBAC; logs endpoint with pagination/truncation; cancellation endpoint.
8. Audit events `job.created/started/finished/failed/cancelled`.
9. Frontend pages/components + polling; log viewer text-only.
10. Tests: state machine, double-claim, cancel, timeout, path traversal (SEC-T08), params (T10), limit (T11), redaction, log XSS (T13).
11. First installation playbook `install_git.yml` as end-to-end lab validation.

### Acceptance criteria
- [ ] Admin syncs catalog; new playbooks are disabled until enabled; path traversal impossible (tests).
- [ ] Operator launches an enabled playbook on a node; job goes queued→running→succeeded with per-host result and logs.
- [ ] Disabled/unknown playbook and invalid params rejected and audited.
- [ ] Worker crash leaves job recoverable: reconciler marks stale job failed after grace.
- [ ] Cancellation terminates the runner process group and final state is `cancelled`.
- [ ] Timeout enforced; per-host failure makes job `failed`.
- [ ] Secret values/keys never in logs/API/DB plaintext (tests).
- [ ] Two concurrent launches of the same job cannot both run (double-claim test).
- [ ] `install_git.yml` verified idempotent (`changed=0` on second run) on Ubuntu 24.04 lab VM.

### Testing requirements
Unit+integration for registry, schema, inventory, task, reconciler, API; SEC-T08, T10, T11, T13; frontend tests for launch form and job views; lab E2E.

---

## Milestone 5 — Playbooks and Browser Terminal

**Status:** Not started · **Priority:** P0 · **Complexity:** L
**Modules:** MOD-3 Application Installation Manager + MOD-5 Configuration Management + MOD-1 browser terminal (primary); MOD-2 runner/catalog; MOD-1/MOD-4 finalize read-only playbooks

### Objectives
Implement the 12 playbooks promised in `README.md:51-64`, with parameter contracts, risk levels, and verified idempotency on supported distros. Deliver the D-01/D-02 browser terminal over SSH/PTY and finalize the `NodeSnapshot` data shown on node detail.

### Features
- Playbooks: `install_lamp.yml`, `install_nginx.yml`, `install_docker.yml`, `update_system.yml`, `security_update.yml`, `create_user.yml`, `disable_user.yml`, `configure_ssh.yml`, `install_git.yml`, `server_backup.yml`, `disk_report.yml`, `system_info.yml`.
- Shared roles (`common` etc.) as needed.
- Risk-level metadata + parameter schemas registered in catalog.
- High/critical ALAM submissions disabled until mandatory M6 approval is available (playbook jobs only; terminal sessions are not approval-gated).
- Playbook docs (each playbook: purpose, params, supported OS, safety notes, example).
- Browser terminal: `alam-terminal` Channels/Daphne service with in-process `asyncssh`; REST ticket creation; WebSocket first-frame auth; `TerminalPolicy`/`TerminalSession`/`TerminalSessionEvent`; RBAC, recent MFA step-up, verified host key, idle/max limits, policy restrictions, reconnect, redacted summaries and audit.
- Node detail uses the latest `NodeSnapshot` for CPU, load, RAM, disk, uptime, OS/kernel, network, process count, and services (no `NodeMetric` table).

### Technical requirements
- FQCN modules, `become` only where needed, OS-family branching, idempotent tasks, `no_log` on secret tasks, no `curl | bash`, no shell interpolation.
- `ansible-lint` + `yamllint` clean; syntax check in CI.
- Lab verification on Ubuntu 24.04 and Rocky/AlmaLinux 9.
- Terminal follows D-02/D-03/D-07/D-08: unprivileged ASGI service, no credentials in the browser, no ticket in URLs/logs, no trust-on-first-use, restrictive-only node/role policy, raw transcript capture disabled by default with 30-day metadata/redacted-event retention.

### Dependencies
M4 (execution pipeline), M3 (nodes, including host-key verification), M2 (auth/RBAC/MFA).

### Development tasks
1. Author playbooks per catalog; add roles/vars; parameter schemas.
2. Security review of each (sudo scope, secret handling, lockout risk of `configure_ssh`).
3. CI: ansible-lint + syntax-check all.
4. Lab verification matrix; record idempotency results.
5. Per-playbook documentation in `docs/playbooks/` (planned path) or `ANSIBLE_AUTOMATION.md` addendum.
6. Register/enable through catalog sync in lab; verify risk levels.
7. Implement terminal models/migrations, `asyncssh` bridge, REST tickets, WebSocket authorization, policy enforcement, UI, redaction, and session timeout/reconnect tests.

### Acceptance criteria
- [ ] All 12 playbooks exist, lint-clean, syntax-check clean, and are registered via catalog sync.
- [ ] Verify `install_lamp` in the isolated M5 lab and confirm ALAM blocks gated jobs until M6.
- [ ] `install_nginx`, `install_docker`, `update_system`, `install_git`, `system_info`, `disk_report` verified on Ubuntu 24.04 lab VM via ALAM job pipeline; at least `install_nginx`, `install_docker`, `install_git` also on Rocky/AlmaLinux 9.
- [ ] Second run of each verified playbook reports `changed=0` (idempotent).
- [ ] `configure_ssh.yml` fails safe (never disables current access without explicit confirm param) and is marked `critical` risk.
- [ ] `create_user`/`disable_user` param validation rejects invalid usernames.
- [ ] No playbook uses `shell`/`command` with untrusted interpolation or `curl | bash`.
- [ ] Authorized browser terminal opens to a host-key-verified node over the `alam-terminal` WebSocket; Viewer and unprivileged Operator are rejected; MFA step-up and node-policy denial paths are tested.
- [ ] Idle/maximum timeouts, resize, close, reconnect, and redacted session events are verified; raw output is not stored by default and cleanup removes events after 30 days.

### Testing requirements
Lint/syntax CI; lab verification matrix; idempotency checks; param validation tests; security review checklist signed per playbook. Terminal: auth/ticket replay/host-key/policy/timeout/redaction tests from `TESTING_STRATEGY.md` (SEC-T15–T20) plus an E2E browser session on a disposable lab VM.

---

## Milestone 6 — Monitoring and Security

**Status:** Not started · **Priority:** P0 · **Complexity:** L
**Modules:** MOD-4 Server Monitoring + MOD-6 Security & Audit Management (approval/MFA/headers) (primary); MOD-2 approval state hook

### Objectives
Make infrastructure and job health visible, add governance (approval workflow), notifications, and production-grade security enforcement.

### Features
- Periodic node health checks + status transitions + audit once per transition.
- Scheduled inventory refresh.
- Prometheus `/metrics` + Grafana dashboards + alert rules (optional components).
- Approval workflow for high/critical risk playbooks (pending_approval state, approve/reject, self-approval blocked).
- Notifications (in-app; optional email) for job finished/failed, approval requested, node offline.
- MFA enforcement for Admin; tighten production security headers/CSP.
- Security dashboards: failed logins, job failure rate.

### Technical requirements
- Celery beat schedules; health probe reuses M3 probe.
- `django-prometheus`; scrape config; dashboard JSON in `deployment/` (planned path).
- Approval state in state machine + API + UI; audit.
- Notification model + UI bell; SMTP env config optional.
- Security headers, CSP for SPA, HSTS in Nginx template.

### Dependencies
M4 (jobs, beat, runner), M3 (nodes), M2 (auth, RBAC, audit).

### Development tasks
1. Health probe task + transition audit + dashboard status is live.
2. `metrics` endpoint (restricted) + metric instrumentation.
3. Prometheus scrape config + Grafana dashboards JSON + alert rules; README for optional monitoring stack.
4. Approval workflow: model, state, API, RBAC, UI, audit, self-approval rule, last-approver edge case.
5. Notification model/API/UI; email adapter optional.
6. Enforce MFA for Admin; CSP/HSTS/security headers; review `SECURITY_CHECKLIST.md` status.
7. Tests: approval rules, notifications, metrics endpoint auth, health transition audit.

### Acceptance criteria
- [ ] Node offline/online transitions detected and audited once; dashboard updates.
- [ ] `/metrics` requires auth or is network-restricted; Prometheus scrapes it; at least one Grafana dashboard imports cleanly.
- [ ] Verify `install_lamp` end to end on Ubuntu 24.04 through ALAM with independent approval.
- [ ] High/critical playbook jobs go to `pending_approval`; creator cannot approve own job; approval → queued; rejection terminal; audited.
- [ ] Notifications appear for job failure and approval request.
- [ ] Admin without MFA is forced to enroll (policy flag on); CSP/HSTS verified by header check.
- [ ] SECURITY_CHECKLIST items for M1–M6 marked done with evidence.

### Testing requirements
Unit/API tests for approval and notifications; metrics endpoint permission test; header test; lab verification of transitions.

---

## Milestone 7 — Enterprise Readiness

**Status:** Not started · **Priority:** P0 · **Complexity:** L
**Modules:** All modules — installer/deployment/operations; MOD-7 multi-server scale validation; MOD-6 final security sign-off

### Objectives
Make ALAM deployable through `run.sh`, operable, recoverable, and releasable as `v0.1.0` after all M1–M7 milestones; complete the D-01 first-use flow.

### Features
- One-command `run.sh` installer (install/upgrade/repair/status/uninstall, interactive/unattended, idempotent), automatic HTTPS selection, generated secrets and one-time registration code.
- Production deployment artifacts: Nginx site config (TLS, headers, static SPA, terminal WebSocket route), systemd units (`alam-api`/gunicorn, `alam-terminal`/Daphne, worker, beat) with sandboxing, logrotate, optional Docker Compose.
- Release/versioning process (SemVer, CHANGELOG, tags), deployment runbook, rollback, and `v0.1.0` release after M1–M7.
- Backup script/timer + restore drill executed and recorded; Ops docs validated.
- Performance pass: query indexes verified, pagination, caching where measured (Redis), worker concurrency documented.
- Multi-user/multi-server scale validation (e.g., 3 workers, 20 nodes simulated list/100 jobs load test).
- Finalize SECURITY.md, CONTRIBUTING.md, CODEOWNERS, issue/PR templates (LICENSE and CLA are already present).

### Technical requirements
- systemd units with `User=`, `ProtectSystem=strict`/`NoNewPrivileges` where compatible, `EnvironmentFile=/etc/alam/alam.env`; env file `/etc/alam/alam.env` is `root:alam` 0640 and `/etc/alam` is 0750. The one-time registration code is never persisted there.
- gunicorn `alam-api` binds an internal socket; Daphne `alam-terminal` binds loopback only; Nginx proxies `/api/`, static SPA, and the terminal WebSocket route. `run.sh` uses Let's Encrypt when domain+email are provided and a self-signed certificate otherwise.
- Release tag + changelog per release; `v0.1.0` only after all M1–M7 gate; upgrade/rollback procedure.
- Backup timer + offsite copy instructions validated.

### Dependencies
M2–M6.

### Development tasks
1. Write `run.sh` + modular shell library and deployment templates in `deployment/nginx/`, `deployment/systemd/`, `deployment/docker/`; implement idempotent install/upgrade/repair/status/uninstall, `--unattended`, root boundary, automatic TLS, secret generation, and one-time registration code output.
2. Write install/upgrade/rollback runbooks and validate on fresh Ubuntu 24.04 VM.
3. Backup script + systemd timer; execute restore drill; record RTO/RPO.
4. Load/perf test: seed 20 nodes / 100 jobs; measure list endpoints; fix N+1s (assert query counts in tests where useful).
5. Release checklist + tag `v0.1.0` after all M1–M7 acceptance criteria and D-01 first-use flow pass; update CHANGELOG.
6. Community files: SECURITY.md, root CONTRIBUTING pointer, CODEOWNERS, templates (LICENSE and CLA already present).
7. Final security checklist sign-off; dependency audit clean/no high+critical unmitigated.
8. Update all docs: remove "Not Yet Verified" only where verified; status labels accurate.

### Acceptance criteria
- [ ] Fresh Ubuntu 24.04 VM → `sudo ./run.sh --unattended` installs in < 60 min; HTTPS works; `alam-api`, `alam-terminal`, worker, and beat survive reboot; rerun is idempotent and preserves secrets/admin.
- [ ] The D-01 MVP flow (login → register/host-key-verify node → node facts → browser terminal → allow-listed playbook/logs) passes on that installation, and uninstall preserves data unless `--purge-data` is explicit.
- [ ] Backup runs via timer; restore drill completed and documented with measured time.
- [ ] Rollback to previous release tested.
- [ ] List/dashboard endpoints have no N+1 (asserted or measured); 100-job history loads fast.
- [ ] Release tagged, changelog complete, release notes published.
- [ ] All SECURITY_CHECKLIST items for M1–M7 resolved or explicitly accepted with rationale.

### Testing requirements
Fresh-VM deployment verification; restore drill; rollback test; E2E Playwright suite green; full test suite green in CI.

---

## Post-Milestone — Future / Explicitly Deferred

The [feature matrix](FEATURE_MATRIX.md#server-operations-priorities) records 10 High and 4 Medium priorities plus the future AI Assistant. Live Terminal remains in M5. The remaining [work items](DEVELOPMENT_PLAN.md#server-operations-backlog) are proposed for delivery after M7. The order below reflects dependencies within each priority.

| Priority | Proposed sequence |
|---|---|
| High | Server Bulk Import (CSV), Maintenance Window, Failed Job Retry, Service Manager, Package Manager |
| High | Scheduled Automation, Backup Manager, Alert Rules, Server Log Viewer |
| Medium | Server Comparison, Configuration Drift Detection, File Manager, Software Template Builder |
| Future | AI Assistant for troubleshooting and human-reviewed automation proposals |


| Item | Module | Source | When |
|---|---|---|---|
| Wazuh integration | MOD-6 / MOD-4 | `README.md:405` | Post-M7 |
| Multi-Master / HA | — | Not in README | Not planned |
| SSO/SAML | — | Not in README | Not planned |

---

## Priority summary (recommended execution order)

1. **M1 → M2 → M3 → M4** sequentially (strict dependencies; core value).
2. **M5** can start playbook authoring in parallel with late M4 once catalog/schema contracts are frozen, but verification needs M4.
3. **M6** partially parallel with M5 (health checks) but approval workflow depends on M4 state machine.
4. **M7** last; remaining community files (SECURITY.md, templates) earlier — recommended immediately at M1.

---

## M5 additions — Controlled Browser Terminal

M5 will also deliver the first browser-terminal experience after the core job pipeline is stable:

- Node-detail page with latest CPU/RAM/disk/uptime/OS metrics.
- `TerminalSession` and terminal-session event records.
- REST endpoints for opening and closing sessions.
- WebSocket transport for SSH/PTY input, output, resize, ping, and close events.
- Admin/authorized Operator access with MFA where policy requires it.
- 10-minute idle timeout and configurable maximum session duration.
- Host-key mismatch/session errors surfaced to the browser and audited.
- Redacted session summary and terminal close/timeout audit events.

Browser terminal work depends on M3 SSH credentials and M4 connection/RBAC/audit foundations.

---

## M6 additions — Terminal Hardening and Live Monitoring

M6 adds:

- Periodic metric refresh and node status transitions.
- Terminal policy by role/node/group.
- Transcript retention policy and optional transcript review.
- Prometheus `/metrics`, Grafana resource dashboards, and alert rules.
- Terminal session notifications and failed-session auditing.

---

## M7 additions — Automated Installation

M7 is also the first verified automatic installation target:

- Repository-level `scripts/run.sh` or `run.sh` at repository root.
- Interactive and unattended install modes.
- Idempotent install, upgrade, repair, status, and uninstall actions.
- Random secrets and first Admin registration code issuance.
- PostgreSQL, Redis, Django migrations, frontend build, Celery, Nginx, TLS, and systemd setup.
- Final URL and credentials output only after health checks pass.
- Fresh Ubuntu 24.04 VM install/upgrade/repair/rollback verification.
