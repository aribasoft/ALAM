# ARIBA Linux Automation Manager (ALAM)

### Centralized Linux Server Management & Ansible Automation Platform

<p align="center">

**One Master. Multiple Servers. Centralized Automation.**

</p>

---

> **M1 in progress.** [Start the local development stack](docs/DEVELOPMENT_SETUP.md) to check the Django API, PostgreSQL and Redis from the React status page. See the [task tracker](dev-task.md) for verification and outstanding work. Login, server operations, automation and production deployment are planned.

---

## Design preview

Open the offline [Dashboard and Server Details preview](docs/ALAM.html) in a browser. See the [prototype scope and acceptance checks](docs/PROTOTYPE.md) for the planned single-client lab build. The preview uses simulated data.

## Overview

**ARIBA Linux Automation Manager (ALAM)** is a centralized Linux infrastructure management and automation platform designed to simplify system administration through a web-based dashboard.

The platform allows administrators to register multiple Linux servers, manage infrastructure, and execute predefined Ansible Playbooks with a single click.

Instead of manually connecting to individual servers through SSH and executing commands, administrators can manage their infrastructure from one centralized Master Node.

ALAM uses **Ansible** as its automation engine and executes predefined automation tasks through a secure backend execution system.

The long-term vision is to introduce AI-powered automation, intelligent infrastructure management, and centralized security monitoring.

## Project Vision

Build a centralized infrastructure management platform where system administrators can manage multiple Linux servers, automate repetitive operations, deploy software, maintain configurations, and monitor infrastructure from a single interface.

## Key Features (Planned)

### 1. Centralized Dashboard

See the [dashboard design and data contract](docs/DASHBOARD.md) and [interactive preview](docs/ALAM.html).

- Total registered Linux servers.
- Online and offline server status.
- CPU, RAM, and disk utilization.
- Recent automation activities.
- Successful and failed job statistics.

### 2. Linux Node Management
- Add and register Linux servers.
- Configure hostname and IP address.
- Configure SSH authentication.
- Test SSH connectivity.
- Organize servers into groups.
- View server information.
- Update or remove registered nodes.

### 3. Ansible Playbook Library

A centralized collection of predefined automation playbooks.

| Playbook | Description |
|---|---|
| `install_lamp.yml` | Install Apache, MariaDB and PHP |
| `install_nginx.yml` | Install and configure Nginx |
| `install_docker.yml` | Install Docker Engine |
| `update_system.yml` | Update Linux packages |
| `security_update.yml` | Apply security updates |
| `create_user.yml` | Create Linux users |
| `disable_user.yml` | Disable Linux users |
| `configure_ssh.yml` | Configure SSH security |
| `install_git.yml` | Install Git |
| `server_backup.yml` | Backup server configurations |
| `disk_report.yml` | Generate disk usage reports |
| `system_info.yml` | Collect system information |

### 4. One-Click Automation

Execute infrastructure operations directly from the dashboard.

Example:

1. Select a registered Linux server.
2. Open the Playbook Library.
3. Select Install LAMP Stack.
4. Review the target server and configuration.
5. Click Execute.
6. Backend triggers Ansible Runner.
7. Ansible connects to the target through SSH.
8. The playbook performs the requested operation.
9. Execution results appear in the dashboard.

### 5. Execution History
- Job ID and playbook name.
- Target server information.
- Execution status.
- Start and completion time.
- Standard output and error logs.
- Execution reports.

### 6. Infrastructure Monitoring

Planned monitoring capabilities:

- Server availability.
- CPU utilization.
- RAM utilization.
- Disk usage.
- System uptime.
- Network information.
- Operating system information.
- Running services.

### 7. Server operations priorities

These features are planned. Live Terminal is part of M5. The [feature matrix](docs/FEATURE_MATRIX.md#server-operations-priorities) maps each item to its module and [acceptance checks](docs/DEVELOPMENT_PLAN.md#server-operations-backlog).

| Feature | Purpose | Priority |
|---|---|---|
| Server Bulk Import (CSV) | Preview and register multiple Linux nodes. | High |
| Live Terminal | Open an audited browser SSH session. | High |
| Service Manager | Check, start and stop services such as Nginx, Apache and MySQL. | High |
| Package Manager | List installed versions and manage updates. | High |
| Scheduled Automation | Run recurring playbooks on selected targets. | High |
| Failed Job Retry | Retry selected failed targets from a previous job. | High |
| Maintenance Window | Limit production changes to permitted times. | High |
| Alert Rules | Notify operators when CPU, RAM or disk limits are exceeded. | High |
| Server Log Viewer | Inspect client logs from the dashboard. | High |
| Backup Manager | Schedule client backups and track restores. | High |
| Server Comparison | Compare two servers side by side. | Medium |
| Configuration Drift Detection | Detect changes from an approved baseline. | Medium |
| File Manager | Browse and manage files in approved directories. | Medium |
| Software Template Builder | Save reusable software installation configurations. | Medium |
| AI Assistant | Explain failures and suggest automation for review. | Future |

---

## Architecture

```text
                ARIBA CONTROL CENTER
                         |
                         |
                 React Dashboard
                         |
                         |
                  Django REST API
                         |
              ---------------------
              |                   |
        PostgreSQL            Redis
              |                   |
              |              Celery Workers
              |                   |
              |             Ansible Runner
              |                   |
              |              Ansible Core
              |                   |
              ---------------------
                         |
                      SSH Keys
                         |
             -----------------------
             |          |          |
          Client 01  Client 02  Client 03
             |          |          |
           Ubuntu     Debian     Rocky Linux
```

### Master Node

The Master Node manages the entire automation infrastructure.

Responsibilities:
- Host the web dashboard and backend.
- Maintain client inventory.
- Store automation playbooks.
- Execute Ansible jobs.
- Manage SSH authentication.
- Collect execution results.
- Maintain audit logs.

### Client Nodes

Client Nodes are remote Linux servers managed by the Master Node.

Supported distributions are planned to include:

- Ubuntu
- Debian
- Rocky Linux
- AlmaLinux
- RHEL-compatible distributions

Client servers communicate through SSH. A dedicated client agent is not required for the initial implementation.

> Detailed target architecture, component responsibilities, trust boundaries, request/job flows, and ADRs: [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md).

---

## Technology Stack (Planned)

| Component | Technology |
|---|---|
| Master OS | Ubuntu Server 24.04 LTS |
| Backend | Python / Django |
| API | Django REST Framework |
| Automation | Ansible Core |
| Execution | Ansible Runner |
| Frontend | React + TypeScript |
| UI | Tailwind CSS |
| Database | PostgreSQL |
| Background Jobs | Celery |
| Message Broker | Redis |
| Remote Access | SSH |
| Reverse Proxy | Nginx |
| Monitoring | Prometheus + Grafana |
| AI Integration | Future LLM Integration |

> Rationale, version policy, and alternatives: [`docs/TECHNOLOGY_STACK.md`](docs/TECHNOLOGY_STACK.md).

---

## Documentation

Complete, status-labeled documentation lives in [`docs/`](docs/README.md).

| Start with | What it covers |
|---|---|
| [`docs/GETTING_STARTED.md`](docs/GETTING_STARTED.md) | Onboarding path for new developers/operators/AI agents |
| [`docs/PROJECT_AUDIT.md`](docs/PROJECT_AUDIT.md) | What actually exists today (evidence-based) |
| [`docs/FEATURE_MATRIX.md`](docs/FEATURE_MATRIX.md) | Seven established modules reconciled against README/docs/roadmap, with gaps |
| [`docs/MODULE_ARCHITECTURE.md`](docs/MODULE_ARCHITECTURE.md) | Module boundaries, communication contracts, data ownership, multi-server flow |
| [`docs/PROJECT_OVERVIEW.md`](docs/PROJECT_OVERVIEW.md) | Product definition, scope, MVP |
| [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) | Target architecture, flows, ADRs |
| [`docs/DEVELOPMENT_ROADMAP.md`](docs/DEVELOPMENT_ROADMAP.md) | 7 milestones M1–M7 with acceptance criteria |
| [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) | Task-level plan with dependency ordering |
| [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) | Approved MVP, terminal, metrics, installer, and licensing decisions |
| [`docs/DEVELOPER_WORKFLOW.md`](docs/DEVELOPER_WORKFLOW.md) | Branch/commit/PR workflow and skill usage |
| [`docs/CONTRIBUTION_GUIDE.md`](docs/CONTRIBUTION_GUIDE.md) | How to contribute safely |
| [`LICENSE`](LICENSE) | Apache License, Version 2.0 (project license) |
| [`CLA.md`](CLA.md) | Contributor License Agreement (individual and corporate) |
| [`docs/DEVELOPMENT_SETUP.md`](docs/DEVELOPMENT_SETUP.md) | Local dev environment (planned commands) |
| [`docs/INSTALLATION_GUIDE.md`](docs/INSTALLATION_GUIDE.md) | Target deployment on Ubuntu 24.04 (planned) |
| [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) | Proposed `/api/v1/` contract |
| [OpenAPI draft](docs/OPENAPI.yaml) · [Postman collection](docs/POSTMAN_COLLECTION.json) | Planned REST operations with example requests |
| [Endpoint index](docs/API_ENDPOINT_MATRIX.md) · [Permission matrix](docs/API_PERMISSION_MATRIX.md) | Delivery stages, payloads and default grants |
| [`docs/DATABASE_DESIGN.md`](docs/DATABASE_DESIGN.md) | Proposed data model |
| [`docs/ANSIBLE_AUTOMATION.md`](docs/ANSIBLE_AUTOMATION.md) | Playbook catalog, runner, job lifecycle |
| [`docs/LINUX_SERVER_MANAGEMENT.md`](docs/LINUX_SERVER_MANAGEMENT.md) | Node registration, SSH, inventory, metrics |
| [`docs/AUTHENTICATION_AND_RBAC.md`](docs/AUTHENTICATION_AND_RBAC.md) | Auth flows, tokens, roles/permissions, MFA |
| [`docs/SECURITY_ARCHITECTURE.md`](docs/SECURITY_ARCHITECTURE.md) | Threat model and controls |
| [`docs/SECURITY_CHECKLIST.md`](docs/SECURITY_CHECKLIST.md) | Actionable security checklist |
| [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) | Environment variable contract |
| [`docs/MONITORING_AND_LOGGING.md`](docs/MONITORING_AND_LOGGING.md) | Logging, metrics, monitoring plan |
| [`docs/BACKUP_AND_RECOVERY.md`](docs/BACKUP_AND_RECOVERY.md) | Backup policy and restore runbook |
| [`docs/TESTING_STRATEGY.md`](docs/TESTING_STRATEGY.md) | Test pyramid, tooling, SEC-T tests |
| [`docs/RELEASE_AND_DEPLOYMENT.md`](docs/RELEASE_AND_DEPLOYMENT.md) | Release/deploy/rollback process (planned) |
| [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) | Diagnosing common failures |
| [`docs/CHANGELOG.md`](docs/CHANGELOG.md) | Change history |
| [`docs/idea.md`](docs/idea.md) | Archived original idea document (historical; not authoritative) |

### AI skills (OpenCode)

Project-specific skills live in [`.opencode/skills/`](.opencode/skills/) and are auto-discovered by OpenCode:

`alam-software-architect` · `alam-django-backend` · `alam-react-frontend` · `alam-linux-administration` · `alam-ansible-automation` · `alam-api-engineering` · `alam-database-engineering` · `alam-devops-engineering` · `alam-security-engineering` · `alam-testing-qa` · `alam-documentation-engineer` · `alam-code-review` · `alam-git-contributor`

Restart OpenCode after adding/editing skills. See `docs/DEVELOPER_WORKFLOW.md` §4 for which skill to load when.

---

## Project Structure

**Actual current repository:**

```text
ALAM/
├── README.md             # this file
├── docs/                 # documentation set + archived idea.md
│   └── ...
└── .opencode/
    └── skills/           # 13 ALAM skills (SKILL.md per skill)
```

**Target layout** (includes later milestones)

```text
ALAM/
├── backend/
│   ├── config/
│   ├── api/
│   ├── nodes/
│   ├── automation/
│   ├── execution/
│   ├── authentication/
│   ├── monitoring/
│   └── audit/
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── layouts/
│       ├── services/
│       └── hooks/
├── ansible/
│   ├── inventory/
│   ├── playbooks/
│   ├── roles/
│   ├── group_vars/
│   └── ansible.cfg
├── deployment/
│   ├── nginx/
│   ├── systemd/          # planned
│   └── docker/
├── docs/                 # existing documentation
├── scripts/
├── tests/
├── .env.example          # local development template
├── README.md
└── .opencode/skills/
```

---

## Getting Started

### Prerequisites (planned)

Master Node:

- Ubuntu Server 24.04 LTS
- Python 3.12+
- Ansible Core (as a pinned application dependency; installed by the deployment, not required globally for backend dev)
- Node.js LTS
- PostgreSQL 16
- Redis 7
- Git

Client Nodes:

- Supported Linux distribution.
- SSH service enabled.
- Python available for Ansible modules where required.
- Dedicated automation account.
- Appropriate sudo privileges.

> For the current M1 application use the [development setup](docs/DEVELOPMENT_SETUP.md). The steps below describe the planned deployment and manual lab workflow.

### 1. Clone Repository

```bash
git clone https://github.com/aribasoft/ALAM.git
cd ALAM
```

### 2. Install Ansible (lab / planned)

```bash
sudo apt update
sudo apt install ansible -y
ansible --version
```

### 3. Configure SSH Authentication (planned)

Generate an SSH key on the Master Node:

```bash
ssh-keygen -t ed25519
```

Copy the public key to a client:

```bash
ssh-copy-id admin@CLIENT_IP
```

Test connectivity:

```bash
ssh admin@CLIENT_IP
```

### 4. Configure Ansible Inventory (planned)

Example `ansible/inventory/hosts.ini`:

```ini
[ubuntu_servers]
web-server-01 ansible_host=192.168.1.101
app-server-01 ansible_host=192.168.1.102

[debian_servers]
db-server-01 ansible_host=192.168.1.103

[linux_servers:children]
ubuntu_servers
debian_servers
```

### 5. Test Ansible Connectivity (planned)

```bash
ansible all \
  -i ansible/inventory/hosts.ini \
  -m ping
```

### 6. Run an Automation Playbook (planned)

```bash
ansible-playbook \
  -i ansible/inventory/hosts.ini \
  ansible/playbooks/install_lamp.yml
```

> **Note:** ALAM's intended operation is through the web dashboard; the CLI steps above describe the manual equivalent used for lab validation. Full application installation instructions will be validated and updated as M1/M7 land.

---

## Security

Security is a core requirement of ARIBA.

Planned security controls (see [`docs/SECURITY_ARCHITECTURE.md`](docs/SECURITY_ARCHITECTURE.md)):

- SSH key-based authentication.
- Dedicated automation accounts.
- Least-privilege sudo permissions.
- Role-Based Access Control (RBAC).
- Secure credential storage (envelope encryption at rest).
- Encrypted communication (HTTPS, TLS).
- Administrator authentication with short-lived tokens and refresh rotation.
- Multi-Factor Authentication (MFA).
- Playbook execution approval for high/critical risk actions.
- Complete audit logging.
- Restricted automation operations (allow-listed playbooks only).
- Execution timeout and cancellation.
- Policy-controlled browser terminal with SSH/PTY isolation and session audit.
- Live and historical node resource visibility.
- One-command Master Node installation and repair (`run.sh`).

Production operations must require appropriate authorization. Repeatable automation is restricted to allow-listed playbooks; terminal access is separate, MFA-protected, host-key verified, timeout-limited, and audited.

**Reporting a vulnerability:** privately to the maintainer until a `SECURITY.md` channel is published (see [`docs/CONTRIBUTION_GUIDE.md`](docs/CONTRIBUTION_GUIDE.md) §5).

---

## Development Roadmap (M1–M7)

Full details, acceptance criteria, and complexity: [`docs/DEVELOPMENT_ROADMAP.md`](docs/DEVELOPMENT_ROADMAP.md). Task breakdown: [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md). All M1–M7 milestones are on the P0 critical path for the first `v0.1.0` release; the D-01 MVP flow is complete when M7 delivers `run.sh` and the M5 terminal.

### M1 — Project Foundation
- [x] Repository scaffold: `backend/`, `frontend/`, `ansible/`, `deployment/`, `scripts/`, `tests/`
- [x] Django project with split settings, health endpoints, error envelope
- [x] React/TS/Tailwind shell with API client
- [ ] `.env.example`, `.gitignore`, CI pipeline with required checks

### M2 — Authentication & Administration
- [ ] Login/refresh/logout with rotation and blacklist
- [ ] RBAC (Admin / Operator / Viewer) with server-side enforcement
- [ ] User management with last-admin guard
- [ ] TOTP MFA and audit logging
- [ ] Frontend login, protected routes, Users and Audit pages

### M3 — Linux Server Management
- [ ] Node groups and node CRUD
- [ ] Encrypted SSH credential storage (write-only API)
- [ ] SSH connectivity test with host-key fingerprint confirmation
- [ ] System/disk inventory collection and dashboard summary

### M4 — Ansible Automation
- [ ] Playbook registry with hash versioning and disabled-by-default catalog sync
- [ ] Job execution via Celery + Ansible Runner with per-job isolation
- [ ] Timeout, cancellation, stale-job reconciler, redacted logs
- [ ] Frontend Playbook Library, job launch, job history and log viewer

### M5 — Playbooks & Browser Terminal
- [ ] All 12 catalog playbooks (LAMP, Nginx, Docker, updates, users, SSH, Git, backup, disk/system info)
- [ ] Parameter schemas, risk levels, lint/syntax CI gates
- [ ] Lab verification and idempotency evidence

### M5 additions — Browser terminal

- [ ] Authorized SSH/PTY browser terminal for registered nodes
- [ ] MFA/RBAC/host-key/timeout/reconnect/session audit
- [ ] Node detail live CPU, RAM, disk, uptime, OS/network information

### M6 — Monitoring & Security
- [ ] Periodic node health checks and status transitions
- [ ] Prometheus metrics, Grafana dashboards, alerts (optional stack)
- [ ] Approval workflow for high/critical risk playbooks
- [ ] Notifications, Admin MFA enforcement, security headers/CSP

### M7 — Enterprise Readiness
- [ ] Production Nginx/systemd artifacts and deployment runbook
- [ ] Backup script + timer with restore drill evidence
- [ ] Performance pass, release `v0.1.0`, rollback verification
- [x] Add open-source `LICENSE` (Apache-2.0) and contributor `CLA.md`
- [ ] Finalize remaining community files (SECURITY.md, templates)

### M7 additions — Automated installation

- [ ] `run.sh` interactive and unattended installer
- [ ] Install, upgrade, repair, status, and uninstall actions
- [ ] Generated secrets and initial admin credential
- [ ] Final dashboard URL printed only after health checks

### Post-M7 — Future
- [ ] AI-powered automation assistant (proposal-only, approval-gated)
- [ ] Wazuh security integration
- [ ] [Server operations backlog](docs/DEVELOPMENT_PLAN.md#server-operations-backlog), including scheduled automation

---

## AI-Powered Automation — Future Vision

ARIBA will eventually support natural-language infrastructure automation.

Example administrator request:

"Install Docker on all Ubuntu servers."

The AI assistant will:

1. Understand the request.
2. Identify matching Linux servers.
3. Select an approved Ansible Playbook.
4. Prepare execution parameters.
5. Display the proposed operation.
6. Request administrator approval.
7. Trigger the approved automation job.
8. Generate an execution summary.

AI will operate through approved automation workflows rather than unrestricted server access. **The AI assistant is deferred until after M7** and must never bypass approval gates, the playbook allow-list, host-key verification, or RBAC.

---

## Initial MVP

The MVP is a complete first-use flow:

1. Run `sudo ./run.sh` on an Ubuntu 24.04 Master Node.
2. ALAM installs dependencies, creates secrets, creates the first admin, starts services, and prints the dashboard URL.
3. Register a Linux client, verify its host key independently and configure separate automation and terminal identities.
4. View CPU, RAM, disk, uptime, OS, network, process, and service facts on the node page.
5. Open an authorized, MFA-protected browser terminal to the client.
6. Run an allow-listed playbook and view status, logs, and per-host results.

`install_lamp.yml` is a planned M5 demonstration. The core pipeline can be proven earlier with `install_git.yml` or a read-only lab playbook.

---

## Project Status

**M1 in progress.** Local foundation checks are covered in the [development setup](docs/DEVELOPMENT_SETUP.md). Hosted CI, branch protection and review remain pending.

The project is planned as a modular, extensible platform. Features will be implemented and tested incrementally, with documentation status labels updated only when code and verification exist.

**Contributions:** Engineers worldwide are welcome to contribute to ALAM — see [`docs/CONTRIBUTION_GUIDE.md`](docs/CONTRIBUTION_GUIDE.md) for the fork/PR workflow, standards, and CLA process.

## Vision

ARIBA aims to simplify Linux infrastructure management by bringing server administration, automation, monitoring, and security operations into one centralized platform.

**ARIBA — Smarter Infrastructure. Simplified Operations.**

---

**Project:** ARIBA Linux Automation Manager (ALAM)  
**Brand:** ARIBA  
**Developed and maintained by:** Ariba Soft  
**Author:** Boni Yeamin  
**License:** [Apache License 2.0](LICENSE). Contributions require agreement to the [Contributor License Agreement](CLA.md).
