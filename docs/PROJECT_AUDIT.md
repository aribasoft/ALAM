# PROJECT AUDIT — ARIBA Linux Automation Manager (ALAM)

> **Audit date:** 2026-12-27
> **Audit scope:** Repository `aribasoft/ALAM`, branch `main`, commit `85e6c1b` ("Create README.md")
> **Audit method:** Full file-tree inspection, README and docs review, `git log`/`git ls-remote` inspection.
> **Evidence rule:** Every statement below is grounded in files that exist in the repository. Nothing is assumed to exist because the README mentions it.

---

## 1. Executive Summary

ALAM is at the **planning / concept stage**. At the time of audit the repository contains:

| Path | Type | State |
|---|---|---|
| `README.md` | Markdown design document | Committed (`85e6c1b`) |
| `docs/idea.md` | Markdown design document | Untracked, working copy only |

There is **no application source code, no configuration files, no dependency manifests, no tests, no CI, no license, no `.gitignore`, and no `.env.example`** in the repository. Every feature described in `README.md` is a proposal, not an implemented capability.

**Key numbers**

| Metric | Value |
|---|---|
| Commits on `main` | 1 (`85e6c1b Create README.md`) |
| Tracked files | 1 (`README.md`) |
| Lines of production code | 0 |
| Lines of documentation (tracked) | 469 (`README.md`) |
| Test files / test coverage | 0 / N/A |
| CI/CD workflows | 0 |
| AI agent skills | 0 (13 created in this documentation pass, see `.opencode/skills/`) |

**Overall assessment:** The project has a clear, coherent product vision and a sensible target architecture (Django + DRF + PostgreSQL + Redis + Celery + Ansible Runner + React), but it is currently **documentation-only**. The next engineering action is Milestone 1 scaffolding (see `DEVELOPMENT_ROADMAP.md`), not further planning.

---

## 2. Current Project Status

**README status line** (`README.md:452-456`): *"Status: Idea & Architecture Planning."*

This audit confirms that status is accurate:

- [x] Product vision written
- [x] Target architecture described (text diagram)
- [x] Target stack listed
- [x] Roadmap phases listed (all checkboxes unchecked, `README.md:355-405`)
- [ ] Repository scaffold (`backend/`, `frontend/`, `ansible/`, `deployment/`, `scripts/`, `tests/`) — **not present**
- [ ] Any executable code — **not present**
- [ ] Environment template (`.env.example`) — **not present**
- [ ] License — **not present** (`README.md:469`: "To be determined")

---

## 3. Technology Stack (Planned Only)

The table below reproduces `README.md:166-185` / `docs/idea.md:166-185`. **None of these are installed, pinned, or configured by anything in the repository.**

| Component | Planned technology | Verification in repo |
|---|---|---|
| Master OS | Ubuntu Server 24.04 LTS | Stated in README only |
| Backend | Python / Django | Stated; no `requirements*.txt`, `pyproject.toml`, or `manage.py` |
| API | Django REST Framework | Stated; no serializer/view/url code |
| Automation | Ansible Core | Stated; no `ansible.cfg` or playbooks |
| Execution | Ansible Runner | Stated; no Python dependency declared |
| Frontend | React + TypeScript | Stated; no `package.json`, `vite.config`, `tsconfig.json` |
| UI | Tailwind CSS | Stated; no Tailwind config |
| Database | PostgreSQL | Stated; no schema/migrations |
| Background Jobs | Celery | Stated; no Celery app |
| Message Broker | Redis | Stated; no Redis config |
| Remote Access | SSH | Stated; no key management code |
| Reverse Proxy | Nginx | Stated; no `deployment/nginx/` |
| Monitoring | Prometheus + Grafana | Stated; no config |
| AI Integration | Future LLM integration | Explicitly future (`README.md:409-428`) |

> **Terminology note:** the README says "Ansible Core" while the install snippet (`README.md:265-272`) installs the `ansible` community package and then references playbooks (`README.md:323-325`) that do not exist. The implementation should standardize on `ansible-core` (pinned) + `ansible-runner`, unless community collections are deliberately required.

---

## 4. Existing Directory Structure (Actual)

```text
ALAM/
├── .git/
├── README.md                 # 469 lines — product vision, planned architecture, roadmap
└── docs/
    └── idea.md               # Untracked; byte-identical to README.md apart from trailing newline
```

The structure described in `README.md:187-231` (`backend/`, `frontend/`, `ansible/`, `deployment/`, `scripts/`, `tests/`, `.env.example`, and docs `architecture.md`, `installation.md`, `user_guide.md`) **does not exist**. Those paths are a future target, not a current inventory.

---

## 5. Architecture Assessment

### 5.1 What exists

- A high-level text architecture diagram (`README.md:105-135`) describing: React dashboard → Django REST API → PostgreSQL + Redis → Celery workers → Ansible Runner → Ansible Core → SSH → client nodes.
- A clear Master/Client node responsibility split (`README.md:137-162`).
- A stated support matrix for client distributions (Ubuntu, Debian, Rocky Linux, AlmaLinux, RHEL-compatible) — marked "planned".

### 5.2 What is missing (design gaps)

| Area | Gap | Impact |
|---|---|---|
| Trust boundaries | No network/trust-boundary diagram; Master Node is assumed trusted, client reachability is undefined | Security review cannot validate the design |
| Authentication | No concrete auth design (session vs JWT, token lifetime, MFA) | Blocks Milestone 2 |
| RBAC | Roles named only implicitly ("administrator", "RBAC") | Blocks API authorization design |
| Data model | No entity list, no relationships, no retention rules | Blocks DB design and migrations |
| Job lifecycle | States named only loosely ("execution history") | Blocks Celery/Ansible Runner integration |
| SSH credential handling | "Manage SSH keys" stated; storage, encryption, rotation, host-key verification unspecified | Highest-risk design gap |
| Playbook registry | Playbooks referenced by filename only; no parameter contract, no allow-list, no versioning | Blocks safe execution model |
| Concurrency & locking | No model for multi-node jobs, overlapping runs on the same host, cancellation | Blocks Milestone 4 |
| Observability | No structured logging, metrics, or audit schema defined | Blocks Milestone 6 |
| Deployment topology | Nginx mentioned; no process topology (gunicorn/uvicorn, Celery concurrency, systemd vs Docker) | Blocks Milestone 7 |
| API versioning | Not mentioned | Must be decided before first endpoint ships |
| Failure handling | No retry/timeout/partial-failure semantics for playbooks | Operational risk |

These gaps are filled by the *design proposals* in `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `SECURITY_ARCHITECTURE.md`, and `AUTHENTICATION_AND_RBAC.md`. All of those documents are labelled **Planned** and are not implemented.

---

## 6. Implemented vs. Planned Feature Matrix

Source: `README.md:29-101` (features) and `README.md:355-405` (roadmap).

| Feature | README location | Status in code | Classification |
|---|---|---|---|
| Centralized dashboard (counts, status, CPU/RAM/disk, recent jobs) | `README.md:31-36` | No code | **Planned** |
| Register Linux nodes (hostname/IP/SSH test/groups/remove) | `README.md:38-46` | No code | **Planned** |
| Playbook library (12 named playbooks) | `README.md:47-64` | No YAML files | **Planned** |
| One-click execution flow | `README.md:66-81` | No code | **Planned** |
| Execution history (job id, status, stdout/stderr) | `README.md:82-88` | No code | **Planned** |
| Infrastructure monitoring (availability, CPU, RAM, disk, services) | `README.md:90-101` | No code; README itself says "Planned monitoring capabilities" | **Planned** |
| RBAC | `README.md:340` | No code | **Planned** |
| MFA | `README.md:345` | No code | **Planned** |
| Secure credential storage | `README.md:342` | No code | **Planned** |
| Execution approval | `README.md:346` | No code | **Planned** |
| Audit logging | `README.md:347` | No code | **Planned** |
| AI natural-language automation | `README.md:409-428` | No code | **Planned (future)** |
| Prometheus / Grafana / Wazuh | `README.md:402-406` | No code | **Planned (future)** |

**Partially implemented features: none.** There is no partial code to classify.

---

## 7. Documentation Audit

| Check | Result |
|---|---|
| `README.md` exists | Yes (`README.md:1-469`) |
| Documentation directory | `docs/` exists, contains only `idea.md` |
| `docs/idea.md` tracked by git | **No** — untracked (`git status` shows `docs/`) |
| `docs/idea.md` uniqueness | Duplicate of `README.md` (diff = trailing newline only) |
| Clone URL in README | **Stale**: `README.md:260` points to `boniyeamincse/ariba-linux-automation-manager.git`; actual remote is `aribasoft/ALAM.git` |
| Root `idea.md` listed in structure (`README.md:230`) | Does not exist at root; actual file is `docs/idea.md` |
| `docs/architecture.md`, `docs/installation.md`, `docs/user_guide.md` listed (`README.md:222-224`) | **Do not exist** |
| Installation instructions | Only a manual Ansible demo (`README.md:257-328`); explicitly marked as "initial Ansible workflow" and pointing to non-existent inventory/playbooks |
| License | Not present; README says "To be determined" (`README.md:469`) |
| Contribution guide | Not present before this pass (now `docs/CONTRIBUTION_GUIDE.md`) |
| Code of conduct / security policy | Not present |

---

## 8. Technical Debt

| ID | Item | Severity | Recommendation |
|---|---|---|---|
| TD-01 | `docs/idea.md` duplicates `README.md` and is untracked | Low | Keep `README.md` as canonical; leave `idea.md` as an archived snapshot (untracked or moved to `docs/archive/`), or commit it with a header noting it is superseded |
| TD-02 | Stale clone URL in README (`README.md:260`) | Medium | Fixed in this pass — README now points to `https://github.com/aribasoft/ALAM.git` |
| TD-03 | README "Project Structure" lists files/dirs that do not exist | Medium | Structure is now explicitly labelled as target layout |
| TD-04 | No `.gitignore` (Python, Node, env, Ansible artifacts) | High (once code lands) | Add at Milestone 1 before the first backend/frontend commit |
| TD-05 | No license | Medium | Maintainer decision required; until chosen, contributions have unclear terms |
| TD-06 | No dependency manifests / version pins | High | Pin Python (Django LTS, DRF, celery, redis, ansible-core, ansible-runner, psycopg) and Node dependencies at Milestone 1 |
| TD-07 | Ambiguous Ansible packaging (`ansible` vs `ansible-core`) | Medium | Standardize on `ansible-core` + explicit collection requirements |
| TD-08 | No CI pipeline | Medium | Add lint/test/secret-scan workflow at Milestone 1 |
| TD-09 | No tests or test strategy | High | `TESTING_STRATEGY.md` defines the target; tests begin Milestone 1 |
| TD-10 | No environment variable contract / `.env.example` | High | `CONFIGURATION.md` defines the proposed contract (Planned) |
| TD-11 | README roadmap phases vs. requested milestones differ in naming | Low | `DEVELOPMENT_ROADMAP.md` adopts 7 milestones; README roadmap kept as product-facing summary |
| TD-12 | No issue/PR templates or CODEOWNERS | Low | Add under `.github/` at Milestone 1 |

---

## 9. Security Concerns

No security control is implemented because no application code exists. The concerns below are **design risks that must be resolved before execution features ship** (Milestones 2–4).

| ID | Concern | Why it matters for ALAM | Required design response |
|---|---|---|---|
| SEC-01 | **SSH private key storage** | Master stores keys that grant root-level access to many hosts | Envelope encryption at rest with a master key from environment/secret store; never expose private keys over the API; no private keys in DB plaintext or logs (`SECURITY_ARCHITECTURE.md`) |
| SEC-02 | **SSH host-key verification** | Without known-hosts verification, Ansible can be MITM'd | Record host key fingerprint on node registration; use `StrictHostKeyChecking=yes` at execution |
| SEC-03 | **Arbitrary command / playbook execution** | Web dashboard aimed at Ansible is a remote-code-execution surface by definition | Only server-registered, allow-listed playbooks; no arbitrary playbook path or shell command from API input; typed, allow-listed `extra_vars` |
| SEC-04 | **Privilege escalation model** | Ansible needs `become` for installs | Dedicated automation account with narrowly scoped sudoers; document exact sudo rules; no passwordless all-command sudo by default |
| SEC-05 | **Ansible Runner process isolation** | Runner executes playbooks with Master Node privileges | Run as unprivileged service user/container; constrained working dir; timeouts; no shared writable dirs with web process |
| SEC-06 | **Credential leakage in job logs** | Playbooks may print secrets | Log redaction/no_log; auditor view separated from raw logs; avoid passing secrets via `extra_vars` CLI |
| SEC-07 | **API authentication** | Anyone who reaches the API can manage hosts | Auth required on every non-health endpoint; short-lived access tokens; refresh rotation; MFA for admins |
| SEC-08 | **RBAC enforcement** | "Administrator" is not a permission model | Explicit role→permission matrix checked server-side; default deny |
| SEC-09 | **Input validation** | Hostnames, IPs, group names, playbook params feed Ansible inventory | Validate IP/CIDR/hostname format; reject newline/inventory-injection characters; never build inventory by naive string concatenation |
| SEC-10 | **Ansible inventory injection** | Inventory contains `ansible_host`, `ansible_user`, etc. | Generate inventory in a safe format (YAML/JSON) from validated DB fields; escape or reject values with special characters |
| SEC-11 | **Secret management** | Django `SECRET_KEY`, DB creds, encryption key | `.env` never committed; `.env.example` has placeholders only; production via systemd `EnvironmentFile` or secret manager |
| SEC-12 | **Dependency vulnerabilities** | Python/Node/Ansible Galaxy supply chain | Pin versions + lockfiles; `pip-audit` / `npm audit` in CI; review Galaxy roles |
| SEC-13 | **Transport security** | Master↔client SSH, browser↔Master HTTPS | TLS at Nginx; API only over HTTPS in production; SSH key-only auth |
| SEC-14 | **Audit logging** | Admin actions and executions need non-repudiation | Append-only audit table/stream capturing actor, action, target, result, timestamp |
| SEC-15 | **Unrestricted web shell (explicit non-goal)** | README explicitly excludes it (`README.md:351`) | Never add a free-form command box; enforce allow-list at API layer |
| SEC-16 | **No security policy / reporting process** | External researchers cannot report safely | Add `SECURITY.md` and enable GitHub private vulnerability reporting at Milestone 1 |

`SECURITY_CHECKLIST.md` turns these into actionable, milestone-tagged checklist items.

---

## 10. Development Gaps & Recommendations

### Immediate (before any feature code)

1. **Decide license** — required before accepting external contributions (maintainer decision).
2. **Add `.gitignore`** covering Python, Node, `.env*`, Celery/Ansible artifacts, editor/OS files.
3. **Scaffold repository layout** from the target structure (`backend/`, `frontend/`, `ansible/`, `deployment/`, `scripts/`, `tests/`).
4. **Create `.env.example`** with placeholder values matching `CONFIGURATION.md`.
5. **Initialize backend** (Django project, DRF, PostgreSQL settings via env, Celery app, `/api/v1/health/` endpoint) with tests.
6. **Initialize frontend** (Vite + React + TS + Tailwind, CI lint/typecheck).
7. **Add CI** (lint, typecheck, tests, secret scan) as a required check on `main`.

### Short-term (Milestones 2–4)

8. Implement auth + RBAC + audit log model before any node/execution endpoint.
9. Implement node registration with SSH connectivity test and encrypted credential storage.
10. Implement playbook registry and Ansible Runner integration with hard allow-listing and timeouts.

### Governance / process

11. Add `CONTRIBUTING.md` at repo root pointing to `docs/CONTRIBUTION_GUIDE.md` (or use as-is).
12. Add PR/issue templates and a security policy at `.github/`.
13. Keep documentation status labels (`Implemented` / `Partially Implemented` / `Planned` / `Not Yet Verified`) accurate when code lands.

### Non-recommendations (explicitly out of scope until later)

- AI/LLM automation (`README.md:409-428`) must not begin until the allow-listed playbook execution path is implemented and audited. AI may only *select* from server-registered playbooks with human approval.
- Monitoring stack (Prometheus/Grafana/Wazuh) should follow core node management and execution reliability, not precede them.

---

## 11. Audit Outcome

| Dimension | Rating | Notes |
|---|---|---|
| Vision & requirements clarity | Good | README is detailed and internally consistent about intent |
| Implementation maturity | None | 0% code |
| Documentation completeness | Poor → **Improved by this pass** | This pass adds the full `docs/` system |
| Architecture completeness | Partial (conceptual only) | Design documents in this pass complete the concept; code must validate it |
| Security readiness | Not started | Design baseline and checklist now documented |
| Engineering process readiness | Not started | Workflow, roadmap, testing and release plans documented |
| Open-source readiness | Blocked | License undecided; no SECURITY.md / CONTRIBUTING.md |

**Conclusion:** ALAM is a well-described idea. It is ready to enter Milestone 1 (Project Foundation). No existing code was modified, deleted, or rewritten during this audit; this document and the accompanying documentation/skills are purely additive.
