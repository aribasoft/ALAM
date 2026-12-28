# ALAM — Documentation Index

> **ARIBA Linux Automation Manager (ALAM)** — Centralized Linux server management and Ansible automation platform.
> Maintainer documentation system. Last updated: 2026-12-28.

---

## Read this first

M1 is in progress. See the [setup](DEVELOPMENT_SETUP.md) for the running local stack and the [tracker](../dev-task.md) for verification. The offline dashboard preview still uses simulated data.

### Status legend

| Label | Meaning |
|---|---|
| **IMPLEMENTED** | Exists in this repository and works as described |
| **PARTIALLY IMPLEMENTED** | Part exists in this repository; gaps are stated |
| **DOCUMENTED / NOT IMPLEMENTED** | Requirement and design are documented here; no code exists yet |
| **PLANNED** | Future/roadmap item; design may be outline-level only |
| **NOT VERIFIED** | Proposed/expected behavior has not been validated against a running system |

> **Legacy labels:** older documents use `Implemented`, `Partially Implemented`, `Planned`, and `Not Yet Verified`. They map to the canonical labels above as: Implemented → IMPLEMENTED; Partially Implemented → PARTIALLY IMPLEMENTED; Planned → DOCUMENTED / NOT IMPLEMENTED (or PLANNED when only a roadmap/future item exists); Not Yet Verified → NOT VERIFIED. `FEATURE_MATRIX.md` and `MODULE_ARCHITECTURE.md` use the canonical labels.
>
> **The API draft describes planned behavior.** Proposed endpoints, environment variables, database tables, and commands in this documentation are design baselines for upcoming milestones. They will be marked **IMPLEMENTED** only after code and tests land.

---

## Design preview

Open the offline [Dashboard and Server Details preview](ALAM.html) in a browser. See the [prototype scope and acceptance checks](PROTOTYPE.md) for the planned single-client lab build. The preview uses simulated data.

## Start here by role

| You are… | Read, in order |
|---|---|
| New to the project | `../README.md` → `PROJECT_OVERVIEW.md` → `GETTING_STARTED.md` |
| A contributor | `GETTING_STARTED.md` → `DEVELOPER_WORKFLOW.md` → `CONTRIBUTION_GUIDE.md` |
| An architect / reviewer | `PROJECT_AUDIT.md` → `FEATURE_MATRIX.md` → `MODULE_ARCHITECTURE.md` → `SYSTEM_ARCHITECTURE.md` → `SECURITY_ARCHITECTURE.md` |
| A backend developer | `TECHNOLOGY_STACK.md` → `DATABASE_DESIGN.md` → `API_DOCUMENTATION.md` → `AUTHENTICATION_AND_RBAC.md` |
| An automation / Linux engineer | `LINUX_SERVER_MANAGEMENT.md` → `ANSIBLE_AUTOMATION.md` → `CONFIGURATION.md` |
| A DevOps engineer | `INSTALLATION_GUIDE.md` → `RELEASE_AND_DEPLOYMENT.md` → `MONITORING_AND_LOGGING.md` → `BACKUP_AND_RECOVERY.md` |
| A security reviewer | `SECURITY_ARCHITECTURE.md` → `SECURITY_CHECKLIST.md` → `AUTHENTICATION_AND_RBAC.md` |
| Planning work | `DEVELOPMENT_ROADMAP.md` → `DEVELOPMENT_PLAN.md` → `DECISION_LOG.md` → `CHANGELOG.md` |
| Stuck on a problem | `TROUBLESHOOTING.md` |

---

## Document catalog

### 1. Assessment & overview

| Document | Purpose | Status of content |
|---|---|---|
| [`PROJECT_AUDIT.md`](PROJECT_AUDIT.md) | Evidence-based audit of the repository at commit `85e6c1b` | Audit (factual) |
| [`FEATURE_MATRIX.md`](FEATURE_MATRIX.md) | Seven established modules reconciled against README, docs, and roadmap: features, status, ownership, gaps | Reconciliation (factual + planned design) |
| [`MODULE_ARCHITECTURE.md`](MODULE_ARCHITECTURE.md) | Seven-module boundaries, communication contracts, data ownership, multi-server flow, security invariants | Planned |
| [`PROJECT_OVERVIEW.md`](PROJECT_OVERVIEW.md) | What ALAM is, who it is for, scope and MVP | Product definition |
| [`TECHNOLOGY_STACK.md`](TECHNOLOGY_STACK.md) | Planned stack, versions policy, alternatives considered | Planned |
| [`SYSTEM_ARCHITECTURE.md`](SYSTEM_ARCHITECTURE.md) | Target architecture, components, trust boundaries, request/job flows | Planned |

### 2. Getting started

| Document | Purpose | Status of content |
|---|---|---|
| [`GETTING_STARTED.md`](GETTING_STARTED.md) | New-developer onboarding path | Mixed (current repo facts + planned steps) |
| [`INSTALLATION_GUIDE.md`](INSTALLATION_GUIDE.md) | Target deployment on Ubuntu Server 24.04 + client node prep | Planned / Not Yet Verified |
| [`DEVELOPMENT_SETUP.md`](DEVELOPMENT_SETUP.md) | Local dev environment for backend/frontend/Ansible | Planned / Not Yet Verified |
| [`CONFIGURATION.md`](CONFIGURATION.md) | Configuration & environment variable contract | Planned |

### 3. Functional design

| Document | Purpose | Status of content |
|---|---|---|
| [`DASHBOARD.md`](DASHBOARD.md) | Dashboard and Server Details layout, API mapping, access and acceptance checks | Planned |
| [`LINUX_SERVER_MANAGEMENT.md`](LINUX_SERVER_MANAGEMENT.md) | Node registration, SSH connectivity, inventory, metrics, services | Planned |
| [`ANSIBLE_AUTOMATION.md`](ANSIBLE_AUTOMATION.md) | Playbook registry, execution lifecycle, runner integration, safety rules | Planned |
| [`API_DOCUMENTATION.md`](API_DOCUMENTATION.md) | Proposed REST API contract (v1) | Planned |
| [`OPENAPI.yaml`](OPENAPI.yaml) | OpenAPI 3.1 draft with examples | Design only |
| [`POSTMAN_COLLECTION.json`](POSTMAN_COLLECTION.json) | Importable Postman v2.1 requests | Design only |
| [`API_ENDPOINT_MATRIX.md`](API_ENDPOINT_MATRIX.md) | REST paths, stages, payloads and status codes | Design only |
| [`API_PERMISSION_MATRIX.md`](API_PERMISSION_MATRIX.md) | Default grants and role restrictions by operation | Design only |
| [`API_ERROR_CODES.md`](API_ERROR_CODES.md) | Error meanings and retry guidance | Design only |
| [`API_SECURITY.md`](API_SECURITY.md) | CSRF, idempotency, limits and service integrations | Design only |
| [`WEBSOCKET_EVENTS.md`](WEBSOCKET_EVENTS.md) | Terminal and job stream protocol | Design only |
| [`DATABASE_DESIGN.md`](DATABASE_DESIGN.md) | Proposed data model and relationships | Planned |
| [`AUTHENTICATION_AND_RBAC.md`](AUTHENTICATION_AND_RBAC.md) | Auth flows, token policy, role/permission matrix, MFA | Planned |

### 4. Operations & quality

| Document | Purpose | Status of content |
|---|---|---|
| [`SECURITY_ARCHITECTURE.md`](SECURITY_ARCHITECTURE.md) | Threat model and security control design | Planned |
| [`SECURITY_CHECKLIST.md`](SECURITY_CHECKLIST.md) | Actionable security checklist mapped to milestones | Reference |
| [`MONITORING_AND_LOGGING.md`](MONITORING_AND_LOGGING.md) | Application logging, metrics, audit trail, Prometheus/Grafana plan | Planned |
| [`BACKUP_AND_RECOVERY.md`](BACKUP_AND_RECOVERY.md) | Backup policy and restore runbook for Master Node state | Planned / Not Yet Verified |
| [`TESTING_STRATEGY.md`](TESTING_STRATEGY.md) | Test pyramid, tooling, fixtures, CI gates | Planned |
| [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) | Diagnosing common failures (SSH, Ansible, Celery, DB, Nginx) | Reference / Not Yet Verified |

### 5. Planning & process

| Document | Purpose | Status of content |
|---|---|---|
| [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) | 7 milestones with objectives, acceptance criteria, complexity | Planned |
| [`DEVELOPMENT_PLAN.md`](DEVELOPMENT_PLAN.md) | Task breakdown and dependency ordering per milestone | Planned |
| [`DEVELOPER_WORKFLOW.md`](DEVELOPER_WORKFLOW.md) | Branches, commits, PRs, review checklist, release flow | Process (adopted) |
| [`CONTRIBUTION_GUIDE.md`](CONTRIBUTION_GUIDE.md) | How to contribute safely | Process (adopted) |
| [`RELEASE_AND_DEPLOYMENT.md`](RELEASE_AND_DEPLOYMENT.md) | Versioning, environments, deployment topology, rollback | Planned |
| [`CHANGELOG.md`](CHANGELOG.md) | Change history (Keep a Changelog format) | Living document |
| [`PROJECT_COMPLETION_REPORT.md`](PROJECT_COMPLETION_REPORT.md) | Report for this documentation/skills pass | Factual report |
| [`DECISION_LOG.md`](DECISION_LOG.md) | Approved MVP, browser-terminal, live-metrics, automated-installer, and licensing decisions | Planning decisions |
| [`../LICENSE`](../LICENSE) | Apache License, Version 2.0 | Adopted |
| [`../CLA.md`](../CLA.md) | Contributor License Agreement (individual and corporate) | Adopted |

### 6. Archived / source material

| File | Note |
|---|---|
| [`idea.md`](idea.md) | Original idea document. Byte-identical to the original `README.md`; kept as historical source. Not authoritative where it conflicts with the new README. |

---

## AI skills

Project-specific OpenCode skills live in `.opencode/skills/`:

| Skill | Focus |
|---|---|
| `alam-software-architect` | Architecture decisions, module boundaries, ADRs |
| `alam-django-backend` | Django/DRF + Celery backend implementation |
| `alam-react-frontend` | React + TypeScript + Tailwind dashboard |
| `alam-linux-administration` | Master/client Linux system administration |
| `alam-ansible-automation` | Playbooks, roles, runner, inventory generation |
| `alam-api-engineering` | REST API design, serializers, versioning, OpenAPI |
| `alam-database-engineering` | PostgreSQL schema, migrations, queries |
| `alam-devops-engineering` | CI/CD, deployment, Nginx, systemd, environments |
| `alam-security-engineering` | Threat modeling, secrets, SSH, RBAC hardening |
| `alam-testing-qa` | Test strategy and automated QA |
| `alam-documentation-engineer` | Docs standards, status labels, Mermaid, links |
| `alam-code-review` | Review checklist for ALAM pull requests |
| `alam-git-contributor` | Git and open-source contribution workflow (fork/PR, commits, international collaboration) |

Skills are auto-discovered by OpenCode from `.opencode/skills/<name>/SKILL.md`. After adding or editing skills, restart OpenCode to load them.

---

## Documentation conventions

- **Never fabricate implemented functionality.** If it is not in the code, label it **DOCUMENTED / NOT IMPLEMENTED** (design exists) or **PLANNED** (future item); mark behavior **NOT VERIFIED** until tested.
- Verification labels are per requirement/behavior, not per document: a module can be documented as designed while its runtime behavior is **NOT VERIFIED**.
- Use fenced code blocks with language tags (`bash`, `python`, `yaml`, `json`, `http`, `mermaid`).
- Relative links only inside the repository.
- When a proposed endpoint, env var, or table is added to code, update its status label in the same pull request (and `FEATURE_MATRIX.md` where the feature is tracked).
