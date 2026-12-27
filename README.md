# ARIBA Linux Automation Manager (ALAM)

### Centralized Linux Server Management & Ansible Automation Platform

<p align="center">

**One Master. Multiple Servers. Centralized Automation.**

</p>

---

## Overview

**ARIBA Linux Automation Manager (ALAM)** is a centralized Linux infrastructure management and automation platform designed to simplify system administration through a web-based dashboard.

The platform allows administrators to register multiple Linux servers, manage infrastructure, and execute predefined Ansible Playbooks with a single click.

Instead of manually connecting to individual servers through SSH and executing commands, administrators can manage their infrastructure from one centralized Master Node.

ALAM uses **Ansible** as its automation engine and executes predefined automation tasks through a secure backend execution system.

The long-term vision is to introduce AI-powered automation, intelligent infrastructure management, and centralized security monitoring.

## Project Vision

Build a centralized infrastructure management platform where system administrators can manage multiple Linux servers, automate repetitive operations, deploy software, maintain configurations, and monitor infrastructure from a single interface.

## Key Features

### 1. Centralized Dashboard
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

Client servers will communicate through SSH. A dedicated client agent is not required for the initial implementation.

---

## Technology Stack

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

---

## Project Structure

```text
ariba-linux-automation-manager/
│
├── backend/
│   ├── config/
│   ├── api/
│   ├── nodes/
│   ├── automation/
│   ├── execution/
│   ├── authentication/
│   ├── monitoring/
│   └── audit/
│
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── layouts/
│       ├── services/
│       └── hooks/
│
├── ansible/
│   ├── inventory/
│   ├── playbooks/
│   ├── roles/
│   ├── group_vars/
│   └── ansible.cfg
│
├── deployment/
│   ├── nginx/
│   └── docker/
│
├── docs/
│   ├── architecture.md
│   ├── installation.md
│   └── user_guide.md
│
├── scripts/
├── tests/
├── .env.example
├── README.md
└── idea.md
```

---

## Getting Started

### Prerequisites

Master Node:

- Ubuntu Server 24.04 LTS
- Python 3
- Ansible Core
- Node.js
- PostgreSQL
- Redis
- Git

Client Nodes:

- Supported Linux distribution.
- SSH service enabled.
- Python available for Ansible modules where required.
- Dedicated automation account.
- Appropriate sudo privileges.

### 1. Clone Repository

```bash
git clone https://github.com/boniyeamincse/ariba-linux-automation-manager.git

cd ariba-linux-automation-manager
```

### 2. Install Ansible

```bash
sudo apt update

sudo apt install ansible -y

ansible --version
```

### 3. Configure SSH Authentication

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

### 4. Configure Ansible Inventory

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

### 5. Test Ansible Connectivity

```bash
ansible all \
  -i ansible/inventory/hosts.ini \
  -m ping
```

### 6. Run an Automation Playbook

```bash
ansible-playbook \
  -i ansible/inventory/hosts.ini \
  ansible/playbooks/install_lamp.yml
```

*Note: These commands demonstrate the initial Ansible workflow. Full web application installation and integration instructions will be added as development progresses.*

---

## Security

Security is a core requirement of ARIBA.

Planned security controls:

- SSH key-based authentication.
- Dedicated automation accounts.
- Least-privilege sudo permissions.
- Role-Based Access Control (RBAC).
- Secure credential storage.
- Encrypted communication.
- Administrator authentication.
- Multi-Factor Authentication (MFA).
- Playbook execution approval.
- Complete audit logging.
- Restricted automation operations.
- Execution timeout and cancellation.

Production operations must require appropriate authorization and must not expose unrestricted shell execution through the web dashboard.

---

## Development Roadmap

### Phase 1 — Infrastructure Foundation
- [ ] Setup Ubuntu Master Node.
- [ ] Install Ansible Core.
- [ ] Configure SSH authentication.
- [ ] Connect three Linux Client Nodes.
- [ ] Configure Ansible inventory.
- [ ] Test remote connectivity.

### Phase 2 — Backend Development
- [ ] Initialize Django backend.
- [ ] Configure PostgreSQL.
- [ ] Develop Node Management API.
- [ ] Integrate Ansible Runner.
- [ ] Implement background job execution.
- [ ] Implement execution logging.

### Phase 3 — Frontend Development
- [ ] Build Ariba Control Center.
- [ ] Develop dashboard.
- [ ] Develop Node Management interface.
- [ ] Build Playbook Library.
- [ ] Implement one-click execution.
- [ ] Develop execution history.

### Phase 4 — Automation Library
- [ ] LAMP Stack Installation.
- [ ] Nginx Installation.
- [ ] Docker Installation.
- [ ] Linux System Updates.
- [ ] User Management.
- [ ] Server Information Collection.

### Phase 5 — Security & Monitoring
- [ ] Implement RBAC.
- [ ] Add MFA support.
- [ ] Secure SSH credentials.
- [ ] Implement execution approval.
- [ ] Add audit logging.
- [ ] Implement server monitoring.

### Phase 6 — Advanced Features
- [ ] Scheduled automation.
- [ ] Automated backups.
- [ ] Multi-server automation.
- [ ] Infrastructure reporting.
- [ ] Prometheus integration.
- [ ] Grafana integration.
- [ ] AI-powered automation assistant.
- [ ] Wazuh security integration.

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

AI will operate through approved automation workflows rather than unrestricted server access.

---

## Initial MVP

The first release will focus on a small, functional infrastructure.

| Component | Initial Target |
|---|---|
| Master Node | 1 Ubuntu Server |
| Client Nodes | 3 Linux Servers |
| Automation Engine | Ansible Core |
| Backend | Django |
| Frontend | React |
| Database | PostgreSQL |
| Job Execution | Ansible Runner |

**First Milestone:**

Successfully register a remote Ubuntu server, select the LAMP Stack Playbook from the ARIBA dashboard, click Execute, and install Apache, MariaDB, and PHP through the backend.

---

## Project Status

**Status:** Idea & Architecture Planning

The project is planned as a modular, extensible platform. Features will be implemented and tested incrementally.

## Vision

ARIBA aims to simplify Linux infrastructure management by bringing server administration, automation, monitoring, and security operations into one centralized platform.

**ARIBA — Smarter Infrastructure. Simplified Operations.**

---

**Project:** ARIBA Linux Automation Manager (ALAM)  
**Brand:** ARIBA  
**Author:** Boni Yeamin  
**License:** To be determined
