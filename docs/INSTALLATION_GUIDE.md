# INSTALLATION GUIDE — ALAM

> **Status:** Planned / **Not Yet Verified**.
> **Important:** No ALAM application code exists yet (`backend/`, `frontend/`, `ansible/`, `deployment/` are all planned). This guide describes the **target installation** of the full platform on a Master Node and preparation of Client Nodes. Only the repository clone and generic Ubuntu/Ansible commands are runnable today; sections marked **[M1+]**, **[M3+]** require code that will be added in those milestones.
> All commands target **Ubuntu Server 24.04 LTS** as the Master Node unless stated otherwise.

---

## 1. Topology

| Role | Count (MVP) | OS | Purpose |
|---|---|---|---|
| Master Node | 1 | Ubuntu Server 24.04 LTS | Dashboard, API, DB, Redis, workers, Ansible Runner |
| Client Node | 3 | Ubuntu / Debian / Rocky / AlmaLinux | Managed hosts |

---

## 2. Prerequisites

### 2.1 Master Node

- Ubuntu Server 24.04 LTS with sudo access.
- Static IP or resolvable hostname; inbound 443/tcp (and 80/tcp for redirect) for the dashboard.
- Outbound 22/tcp to Client Nodes.
- Packages installed in later steps: `git`, `python3`, `python3-venv`, `python3-pip`, `postgresql`, `redis-server`, `nginx`, `ansible-core` (or via pip in the virtualenv — choose one and be consistent).

### 2.2 Client Nodes

- One of: Ubuntu, Debian, Rocky Linux, AlmaLinux (RHEL-compatible).
- SSH server enabled (`sshd` listening on the configured port, default 22).
- Python 3 present (required by Ansible modules).
- A dedicated automation user, e.g. `alam`, with sudo privileges scoped to required operations (see §6 and `SECURITY_CHECKLIST.md`).

> **Not Yet Verified:** exact minimum Ansible/Python versions for every distro must be validated in M3/M5 on real hosts.

---

## 3. Clone the repository (current, runnable)

```bash
git clone https://github.com/aribasoft/ALAM.git
cd ALAM
```

> **Status:** Implemented (repository exists). This is the canonical clone URL. The older URL in the pre-audit README (`boniyeamincse/ariba-linux-automation-manager.git`) was stale and has been corrected in `README.md`.

---

## 4. Master Node base setup (runnable today)

### 4.1 Update the system

```bash
sudo apt update
sudo apt upgrade -y
```

### 4.2 Install base packages

```bash
sudo apt install -y git python3 python3-venv python3-pip postgresql redis-server nginx
```

Verify versions:

```bash
python3 --version
psql --version
redis-server --version
nginx -v
```

> **Not Yet Verified:** package availability/version on your exact Ubuntu 24.04 image. Output is expected to show Python 3.12.x, PostgreSQL 16.x (Ubuntu default), Redis 7.x, nginx 1.24.x.

### 4.3 Install Ansible tooling

Project target is `ansible-core` + `ansible-runner` inside the backend virtualenv (pinned at M1/M3). For a quick manual connectivity check only, the README's system package works:

```bash
sudo apt install -y ansible
ansible --version
```

> **Planned:** once `backend/requirements*.txt` exists, `ansible-core` and `ansible-runner` are installed from the pinned manifest instead of the system package. Do not rely on the system `ansible` package for the application.

---

## 5. Database setup (Planned — M1)

After Milestone 1 adds `backend/` with Django migrations:

```bash
sudo -u postgres psql <<'SQL'
CREATE USER alam WITH PASSWORD 'CHANGE_ME_STRONG_PASSWORD';
CREATE DATABASE alam OWNER alam;
ALTER ROLE alam SET client_encoding TO 'utf8';
ALTER ROLE alam SET default_transaction_isolation TO 'read committed';
ALTER ROLE alam SET timezone TO 'UTC';
SQL
```

Then configure Django with the `DATABASE_*` environment variables documented in `CONFIGURATION.md` and run:

```bash
cd backend
source .venv/bin/activate
python manage.py migrate
python manage.py createsuperuser
```

> **Status:** Planned. The schema, settings modules, and migration commands above are targets; verify exact command names against the backend once it exists.

---

## 6. Client node preparation (runnable today with manual SSH/Ansible)

### 6.1 Create the automation user on each client

```bash
# On the client node
sudo useradd -m -s /bin/bash alam
sudo mkdir -p /home/alam/.ssh
sudo chmod 700 /home/alam/.ssh
```

### 6.2 Grant scoped sudo

Target policy (least privilege — do **not** use passwordless ALL unless explicitly accepted as lab-only):

```bash
# On the client node — example for Ubuntu/Debian; adjust per distribution
sudo visudo -f /etc/sudoers.d/alam
```

Example content (review before use; the exact command list must match the playbooks you allow):

```text
alam ALL=(ALL) NOPASSWD: /usr/bin/apt-get, /usr/bin/apt, /usr/bin/systemctl, /usr/sbin/useradd, /usr/sbin/usermod
```

> **Planned / Not Yet Verified:** the exact sudoers list will be derived from the implemented playbooks in M4/M5. For a throwaway lab you may temporarily grant broader rights, but never on production hosts.

### 6.3 SSH key authentication from the Master Node

Generate a key on the Master Node (ed25519):

```bash
ssh-keygen -t ed25519 -C "alam-master-automation" -f ~/.ssh/alam_ed25519
```

Copy the public key to a client:

```bash
ssh-copy-id -i ~/.ssh/alam_ed25519.pub alam@CLIENT_IP
```

Test:

```bash
ssh -i ~/.ssh/alam_ed25519 -o IdentitiesOnly=yes alam@CLIENT_IP 'hostname && id'
```

> **Note:** The application will not use `~/.ssh/alam_ed25519` directly; it stores per-node credentials encrypted in the database (see `LINUX_SERVER_MANAGEMENT.md`). Manual keys are only for initial lab validation and bootstrap.

---

## 7. Ansible connectivity smoke test (runnable today)

Create an inventory file (temporary; the application generates inventories from DB at runtime):

```ini
[ubuntu_servers]
web-01 ansible_host=192.168.1.101 ansible_user=alam ansible_ssh_private_key_file=~/.ssh/alam_ed25519

[debian_servers]
db-01 ansible_host=192.168.1.103 ansible_user=alam ansible_ssh_private_key_file=~/.ssh/alam_ed25519

[linux_servers:children]
ubuntu_servers
debian_servers
```

Ping all hosts:

```bash
ansible all -i inventory.ini -m ping
```

Expected output: `SUCCESS => {"changed": false, "ping": "pong"}` per host.

> **Not Yet Verified:** example inventory uses example IPs. `ansible/playbooks/install_lamp.yml` does not exist yet in the repository, so `ansible-playbook ... install_lamp.yml` cannot run until Milestone 5 creates it.

---

## 8. Backend installation (Planned — M1)

```bash
cd ALAM/backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp ../.env.example ../.env   # then edit values
```

Start the API (development):

```bash
python manage.py runserver 0.0.0.0:8000
```

Start a Celery worker (separate terminal):

```bash
celery -A config worker -l info
```

> **Status:** Planned. These files (`backend/requirements.txt`, `.env.example`, `config/`) do not exist until M1.

---

## 9. Frontend installation (Planned — M1)

```bash
cd ALAM/frontend
npm ci
npm run build
```

The production build (`frontend/dist/`) is served by Nginx (`RELEASE_AND_DEPLOYMENT.md`). For local development see `DEVELOPMENT_SETUP.md`.

---

## 10. Production deployment (Planned — M7)

Configure Nginx, gunicorn, systemd units for API/worker/beat, HTTPS certificate, then enable services. Full procedure: `RELEASE_AND_DEPLOYMENT.md`. Do not expose Django `runserver` or Redis/PostgreSQL beyond loopback in production.

---

## 11. Post-install verification checklist

| Check | Command | Expected | Status |
|---|---|---|---|
| Repository cloned | `git remote -v` | `origin https://github.com/aribasoft/ALAM.git` | Implemented |
| Master OS | `lsb_release -a` | Ubuntu 24.04 | Not Yet Verified |
| PostgreSQL reachable | `pg_isready` | `accepting connections` | Not Yet Verified |
| Redis reachable | `redis-cli ping` | `PONG` | Not Yet Verified |
| Ansible reachable clients | `ansible all -i inventory.ini -m ping` | `pong` per host | Not Yet Verified |
| Backend health endpoint | `curl -s http://127.0.0.1:8000/api/v1/health/` | JSON status | Planned (M1) |
| Frontend built | `ls frontend/dist` | `index.html` | Planned (M1) |
| Dashboard reachable via Nginx | browser to `https://<master>/` | Login page | Planned (M7) |

---

## 12. Uninstall / reset (lab)

> **Not Yet Verified:** commands for removing the installed stack once deployed. In a lab VM, revert the snapshot. For the application stack, disabling and removing the future systemd units (`gunicorn`, `celery-worker`, `celery-beat`) plus dropping the `alam` database/user will be documented after M7.

---

## 13. Related documents

- [`DEVELOPMENT_SETUP.md`](DEVELOPMENT_SETUP.md) — local development without production setup
- [`CONFIGURATION.md`](CONFIGURATION.md) — environment variables
- [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) — SSH/Ansible/DB failures
- [`RELEASE_AND_DEPLOYMENT.md`](RELEASE_AND_DEPLOYMENT.md) — production topology

---

## 1A. Recommended one-command installation (M7)

The primary installation experience will be:

```bash
sudo ./run.sh
```

The installer will:

- Verify Ubuntu 24.04, sudo, architecture, ports, memory, and disk.
- Install PostgreSQL, Redis, Python, Nginx, and required build/runtime packages.
- Create the ALAM service account, `alam` group, and directories.
- Generate database, Django, JWT and master-key secrets. Configure the [dashboard origin and SMTP](CONFIGURATION.md#password-reset-email) for the API and worker.
- Build the frontend and run backend migrations/playbook catalog sync.
- Configure systemd `alam-api` (gunicorn), `alam-terminal` (Daphne), worker, and beat services plus Nginx.
- Configure HTTPS automatically: Let's Encrypt when a domain and email are supplied, otherwise a self-signed certificate for the hostname/IP.
- After health checks print the dashboard URL and one-time registration code. Preserve any existing Admin on reruns.

The command contract (D-05) is:

```bash
sudo ./run.sh
sudo ./run.sh --domain alam.example.com --email admin@example.com
sudo ./run.sh --unattended --domain alam.example.com --email admin@example.com
sudo ./run.sh --upgrade
sudo ./run.sh --repair
./run.sh --status
sudo ./run.sh --uninstall
sudo ./run.sh --uninstall --purge-data
```

Install, upgrade, repair, and uninstall require root; only `--status` is unprivileged. `--unattended` takes all values as flags and never prompts. Reruns are idempotent and preserve existing secrets, the database, and the administrator. A failed install exits non-zero and can be resumed by rerunning. Upgrade backs up before migrating and documents rollback; uninstall preserves the database and keys unless `--purge-data` is explicit.

Secrets are never printed in normal installer logs. The installer writes `/etc/alam/alam.env` as `root:alam` with mode `0640` (directory `/etc/alam` mode `0750`). For the current M2 implementation, run `python manage.py registration_code` in the configured backend environment. Open `/register` on the dashboard within 30 minutes to choose the first Admin password, then use `/login`. Provide a separate master-key backup instruction.

Manual sections below remain as a troubleshooting and deployment reference until `run.sh` is implemented and verified.
