<p align="center">
  <img src="assets/logo/logo-512.png" alt="ALAM - ARIBA Linux Automation Manager" width="260">
</p>

<h1 align="center">ARIBA Linux Automation Manager (ALAM)</h1>

<p align="center">
  <strong>One Master. Many Servers. Centralized Automation.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-blue.svg" alt="License: Apache 2.0"></a>
  <a href="docs/CHANGELOG.md"><img src="https://img.shields.io/badge/status-M4%20in%20review-yellow.svg" alt="Status: M4 in review"></a>
  <img src="https://img.shields.io/badge/python-3.12%E2%80%933.14-3776AB.svg" alt="Python 3.12-3.14">
  <img src="https://img.shields.io/badge/node-22.13%2B-5FA04E.svg" alt="Node 22.13+">
  <img src="https://img.shields.io/badge/Django-5.2-092E20.svg" alt="Django 5.2">
  <img src="https://img.shields.io/badge/React-19-61DAFB.svg" alt="React 19">
</p>

---

**ALAM** is a centralized Linux infrastructure management and automation platform. It lets administrators register Linux servers, organize them into groups, and run approved Ansible playbooks from a single web dashboard instead of connecting to each server over SSH by hand.

---

## Project Status

**Milestone 2 — Authentication & Administration** is implemented locally:
first-admin registration, login/refresh/logout, RBAC, TOTP MFA, user management, and audit logging, with a React dashboard shell. Backend and frontend test suites and a CI workflow are in place.

**Milestone 3 — Linux server management** is available locally under Servers.

**Milestone 4 — Ansible automation** is available locally under Playbooks and Jobs, with three playbooks: Install Git, System information and Disk report. The remaining playbooks, browser terminal, approvals, periodic monitoring and production installation are planned for M5–M7. See the [development roadmap](docs/DEVELOPMENT_ROADMAP.md) and [feature matrix](docs/FEATURE_MATRIX.md) for the exact scope.

---

## What Is Implemented

- **Linux node management** — node CRUD, groups, encrypted SSH credentials, host-key verification, system inventory collection.
- **Ansible automation** — reviewed playbook catalog, job launch on servers or groups, per-server results, cancellation and job history.
- **Authentication & sessions** — first-admin registration via a one-time registration code, JWT access/refresh with rotation and blacklist, logout, forgotten-password recovery flow.
- **RBAC** — Admin, Operator, and Viewer roles enforced server-side.
- **Multi-factor authentication** — TOTP enrollment with QR code and recovery-code replacement.
- **User administration** — create/edit/disable accounts with a last-admin guard.
- **Audit trail** — authentication and administrative events recorded.
- **Health & API contracts** — liveness/readiness endpoints, OpenAPI schema generation with validation, Postman collection, API error envelope.
- **Frontend** — Vite + React + TypeScript + Tailwind shell with login, protected routes, Users, Account, and Audit views.
- **Developer tooling** — Docker Compose for PostgreSQL and Redis, init script generating local secrets, backend/frontend test suites, GitHub Actions CI with lint, typecheck, tests, migration checks, API drift checks, and gitleaks.

## Planned Capabilities

- **Ansible automation** — allow-listed playbook registry, job execution through Celery + Ansible Runner, per-job isolation, timeout/cancellation, redacted logs.
- **Playbook library** — LAMP, Nginx, Docker, system updates, users, SSH hardening, Git, backup, disk and system reports.
- **Monitoring** — node health checks, resource utilization, Prometheus/Grafana, alerts.
- **Browser terminal** — audited, MFA-protected SSH/PTY sessions.
- **Installation & release** — `run.sh` installer with one-time registration code, Nginx/systemd artifacts, backup and restore runbook.
- **Future** — approval-gated AI automation assistant and Wazuh integration.

---

## Architecture

```text
                         Administrator
                               |
                        React Dashboard
                               |
                        Django REST API
                               |
              +----------------+----------------+
              |                                 |
         PostgreSQL                          Redis
                                                |
                                         Celery Workers
                                                |
                                          Ansible Runner
                                                |
                                          Ansible Core
                                                |
                                            SSH (keys)
                                                |
                    +---------------------------+---------------------------+
                    |                           |                           |
               Client Node 01              Client Node 02              Client Node 03
               Ubuntu / Debian             Rocky / AlmaLinux           RHEL-compatible
```

- **Master Node** — hosts the dashboard, API, database, queue, and Ansible execution; stores the inventory, playbooks, SSH credentials, and audit logs.
- **Client Nodes** — managed Linux servers reached over SSH; no agent is required for the initial design.

Detailed architecture, trust boundaries, and ADRs: [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md).

---

## Technology Stack

| Layer | Technology |
|---|---|
| Master OS (target) | Ubuntu Server 24.04 LTS |
| Backend | Python 3.12+, Django 5.2, Django REST Framework |
| API contract | drf-spectacular / OpenAPI |
| Auth | SimpleJWT, TOTP (pyotp), Argon2 password hashing |
| Automation | Ansible Core, Ansible Runner |
| Background jobs | Celery + Redis |
| Database | PostgreSQL 16 |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, TanStack Query |
| Reverse proxy | Nginx |
| Monitoring (planned) | Prometheus + Grafana |
| Containers (local) | Docker Compose |

Rationale and version policy: [`docs/TECHNOLOGY_STACK.md`](docs/TECHNOLOGY_STACK.md).

---

## Getting Started (Local Development)

**Prerequisites:** Python 3.12–3.14 with `uv`, Node.js 22.13+ with `npm`, Git, Docker Compose v2.

```sh
git clone https://github.com/aribasoft/ALAM.git
cd ALAM

# Generate a private .env and start PostgreSQL + Redis
scripts/init-dev
scripts/dev-services up -d --wait

# Backend
cd backend
uv sync --locked
uv run python manage.py migrate
uv run python manage.py registration_code   # prints a one-time admin code
uv run python manage.py runserver 127.0.0.1:8000
```

```sh
# Frontend (new terminal)
cd frontend
npm ci
npm run dev
```

Open the frontend, register the first Admin with the code, then sign in. Full steps, endpoints, and troubleshooting: [`docs/DEVELOPMENT_SETUP.md`](docs/DEVELOPMENT_SETUP.md).

### Quality checks

```sh
# Backend
cd backend
uv run ruff check . && uv run ruff format --check . && uv run mypy .
uv run pytest --cov=api --cov=config --cov=authentication

# Frontend
cd frontend
npm run lint && npm run typecheck && npm test && npm run build
```

---

## Documentation

Complete, status-labeled documentation lives in [`docs/`](docs/README.md).

| Topic | Document |
|---|---|
| Onboarding path | [`docs/GETTING_STARTED.md`](docs/GETTING_STARTED.md) |
| Product overview & MVP | [`docs/PROJECT_OVERVIEW.md`](docs/PROJECT_OVERVIEW.md) |
| Current evidence-based state | [`docs/PROJECT_AUDIT.md`](docs/PROJECT_AUDIT.md) |
| Feature status | [`docs/FEATURE_MATRIX.md`](docs/FEATURE_MATRIX.md) |
| System architecture | [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) |
| Module boundaries | [`docs/MODULE_ARCHITECTURE.md`](docs/MODULE_ARCHITECTURE.md) |
| Roadmap (M1–M7) | [`docs/DEVELOPMENT_ROADMAP.md`](docs/DEVELOPMENT_ROADMAP.md) |
| Task-level plan | [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) |
| Local development setup | [`docs/DEVELOPMENT_SETUP.md`](docs/DEVELOPMENT_SETUP.md) |
| Production installation (planned) | [`docs/INSTALLATION_GUIDE.md`](docs/INSTALLATION_GUIDE.md) |
| API contract & references | [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) · [OpenAPI](docs/OPENAPI.yaml) · [Postman](docs/POSTMAN_COLLECTION.json) · [Endpoint matrix](docs/API_ENDPOINT_MATRIX.md) · [Permissions](docs/API_PERMISSION_MATRIX.md) |
| Database design | [`docs/DATABASE_DESIGN.md`](docs/DATABASE_DESIGN.md) |
| Ansible automation | [`docs/ANSIBLE_AUTOMATION.md`](docs/ANSIBLE_AUTOMATION.md) |
| Linux server management | [`docs/LINUX_SERVER_MANAGEMENT.md`](docs/LINUX_SERVER_MANAGEMENT.md) |
| Authentication & RBAC | [`docs/AUTHENTICATION_AND_RBAC.md`](docs/AUTHENTICATION_AND_RBAC.md) |
| Security architecture & checklist | [`docs/SECURITY_ARCHITECTURE.md`](docs/SECURITY_ARCHITECTURE.md) · [`docs/SECURITY_CHECKLIST.md`](docs/SECURITY_CHECKLIST.md) |
| Configuration & environment | [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) |
| Monitoring & logging | [`docs/MONITORING_AND_LOGGING.md`](docs/MONITORING_AND_LOGGING.md) |
| Backup & recovery | [`docs/BACKUP_AND_RECOVERY.md`](docs/BACKUP_AND_RECOVERY.md) |
| Testing strategy | [`docs/TESTING_STRATEGY.md`](docs/TESTING_STRATEGY.md) |
| Release & deployment | [`docs/RELEASE_AND_DEPLOYMENT.md`](docs/RELEASE_AND_DEPLOYMENT.md) |
| Troubleshooting | [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) |
| Decision log | [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) |
| Changelog | [`docs/CHANGELOG.md`](docs/CHANGELOG.md) |
| Dashboard preview | [`docs/ALAM.html`](docs/ALAM.html) · [`docs/DASHBOARD.md`](docs/DASHBOARD.md) · [`docs/PROTOTYPE.md`](docs/PROTOTYPE.md) |
| Contribution & workflow | [`docs/CONTRIBUTION_GUIDE.md`](docs/CONTRIBUTION_GUIDE.md) · [`docs/DEVELOPER_WORKFLOW.md`](docs/DEVELOPER_WORKFLOW.md) |

### AI skills (OpenCode)

Project-specific skills live in [`.opencode/skills/`](.opencode/skills/) and are auto-discovered by OpenCode:
`alam-software-architect`, `alam-django-backend`, `alam-react-frontend`, `alam-linux-administration`, `alam-ansible-automation`, `alam-api-engineering`, `alam-database-engineering`, `alam-devops-engineering`, `alam-security-engineering`, `alam-testing-qa`, `alam-documentation-engineer`, `alam-code-review`, `alam-git-contributor`.

---

## Project Structure

```text
ALAM/
├── assets/logo/          # project logo
├── backend/              # Django + DRF backend (config, api, authentication, tests)
├── frontend/             # React + TypeScript + Vite dashboard
├── ansible/              # inventory, playbooks, roles, group_vars (scaffold)
├── deployment/           # Docker Compose and Nginx configuration
├── scripts/              # init-dev, dev-services
├── tests/                # worker smoke test
├── docs/                 # documentation set, OpenAPI, Postman collection
├── .github/              # CI workflow, issue/PR templates
├── .opencode/skills/     # ALAM skills for OpenCode
├── .env.example
├── CONTRIBUTING.md
├── SECURITY.md
├── CLA.md
└── LICENSE
```

---

## Roadmap

| Milestone | Focus | Status |
|---|---|---|
| M1 | Project foundation, backend/frontend scaffold, CI | In progress |
| M2 | Authentication, RBAC, MFA, user admin, audit | Implemented locally, in review |
| M3 | Linux node management, SSH credentials, inventory | Planned |
| M4 | Ansible playbook registry and job execution | In review |
| M5 | Playbook catalog and browser terminal | Planned |
| M6 | Monitoring, alerts, approvals, hardening | Planned |
| M7 | Production deployment, installer, `v0.1.0` | Planned |

Detailed acceptance criteria: [`docs/DEVELOPMENT_ROADMAP.md`](docs/DEVELOPMENT_ROADMAP.md) · [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md).

---

## Security

Security is a core requirement of ALAM. The planned and implemented controls include:

- SSH key-based authentication with host-key verification.
- Dedicated automation identities and least-privilege sudo.
- Role-Based Access Control enforced server-side.
- Encrypted credential storage at rest (envelope encryption).
- JWT access/refresh with rotation and blacklist, plus TOTP MFA.
- Approval gates for high/critical-risk playbooks (planned).
- Complete audit logging and log redaction.
- Allow-listed playbooks only; execution timeout and cancellation (planned).
- Audited, MFA-protected browser terminal isolated from automation (planned).
- HTTPS/TLS and security headers in production.

Do **not** open public issues for vulnerabilities. Report privately as described in [`SECURITY.md`](SECURITY.md).

---

## Contributing

Engineers worldwide are welcome to contribute. Start with [`docs/CONTRIBUTION_GUIDE.md`](docs/CONTRIBUTION_GUIDE.md) and [`docs/DEVELOPER_WORKFLOW.md`](docs/DEVELOPER_WORKFLOW.md), pick a task from [`dev-task.md`](dev-task.md), and sign the [CLA](CLA.md) before your first pull request.

---

## License

Licensed under the [Apache License, Version 2.0](LICENSE). Contributions require agreement to the [Contributor License Agreement](CLA.md).

---

<p align="center">
  <strong>ARIBA — Smarter Infrastructure. Simplified Operations.</strong><br>
  Developed and maintained by <strong>Ariba Soft</strong> · Author: <strong>Boni Yeamin</strong>
</p>
