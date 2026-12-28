# TECHNOLOGY STACK — ALAM

> **M1 partially implemented.** Exact versions are recorded in the [Python manifest](../backend/pyproject.toml) and [frontend manifest](../frontend/package.json).
> Use uv.lock and package-lock.json for reproducible installs. Later milestone dependencies remain proposals.

---

## 1. Stack at a glance

| Layer | Planned technology | Target version | Status in repo | Pin decision point |
|---|---|---|---|---|
| Master OS | Ubuntu Server | 24.04 LTS | README only | Infrastructure |
| Backend language | Python | 3.12+ | README only | M1 (`pyproject.toml`) |
| Backend framework | Django | 5.2.20 | Implemented locally | M1 |
| REST API | Django REST Framework | 3.18.3 | Implemented locally | M1 |
| API schema | `drf-spectacular` (OpenAPI 3) | 0.30.0 | Implemented locally | M1 |
| Auth | SimpleJWT and PyOTP | 5.5.1 and 2.12.5 | Local login, rotation and TOTP | M1–M2 |
| Database | PostgreSQL | 16 | Implemented locally | M1 |
| DB driver | `psycopg` (v3) | 3.3.11 | Implemented locally | M1 |
| Background jobs | Celery | 5.7.0 | Implemented locally | M1 |
| Broker / cache | Redis | 7 | Implemented locally | M1 |
| WebSocket / ASGI | Django Channels + Daphne | pin together with Django | Proposed for browser terminal (D-07/D-10) | M5 |
| Terminal SSH | `asyncssh` | to pin | Proposed for browser terminal (D-07/D-10) | M5 |
| Automation | `ansible-core` + `ansible-runner` | 2.21.7 + 2.4.2 | Verified locally with Paramiko 5.1.0 | M3/M4 |
| Frontend framework | React | 19.3.1 | Implemented locally | M1 |
| Frontend language | TypeScript | 5.9.3 | Implemented locally | M1 |
| Build tool | Vite | 8.4.6 | Implemented locally | M1 |
| UI styling | Tailwind CSS | 4.3.5 | Implemented locally | M1 |
| Data fetching | TanStack Query | 5.109.0 | Implemented locally | M1 |
| Routing | React Router | 7.18.8 | Implemented locally | M1 |
| Reverse proxy | Nginx | Ubuntu 24.04 package | README only | M1/M7 |
| WSGI server | gunicorn for `alam-api` | 27.0.1 | Pinned for deployment | M1 |
| ASGI server | Daphne for `alam-terminal` | to pin | Proposed for browser terminal | M5 |
| Metrics | Prometheus + Grafana | current stable | README only | M6 |
| Monitoring integration | `django-prometheus` (proposed) | to pin | Not mentioned in README | M6 |
| Security monitoring | Wazuh (optional) | current stable | README only (`README.md:405`) | Post-M7 |
| AI integration | LLM provider — undecided | N/A | README ("Future LLM Integration") | Post-M7 |

> **Rule:** when a version is "to pin", Milestone 1 must record the exact version and commit a lockfile. Documentation must then replace "to pin" with the pinned version and mark the row **Implemented**.

---

## 2. Why each choice (rationale)

### Backend

- **Django + DRF** — documented in README; provides ORM, migrations, auth primitives, admin, and a mature API framework. Strong fit for a CRUD-heavy control plane with RBAC.
- **PostgreSQL** — relational integrity for nodes/jobs/audit; JSONB for playbook parameter schemas and captured result data; well-understood backup/restore.
- **Celery + Redis** — execution must be asynchronous; Celery tasks give retries, timeouts, and a natural worker boundary around Ansible Runner. Redis is simple to operate on the Master Node and also serves the Channels layer for terminal session coordination.
- **Channels + Daphne + asyncssh** — the browser terminal needs an interactive bidirectional transport and a PTY-capable SSH client. Running these in a dedicated unprivileged `alam-terminal` ASGI service keeps long-lived WebSockets out of the gunicorn API workers (D-07/D-10).
- **ansible-core + ansible-runner** — Ansible is mandated by project direction. Using `ansible-runner` as a library (with an isolated process per job) is safer than shelling out to `ansible-playbook` with string concatenation.

### Frontend

- **React + TypeScript** — documented in README; static typing reduces API contract drift.
- **Vite** — fast dev server; static production build served by Nginx.
- **Tailwind CSS** — documented in README; utility-first styling keeps the dashboard consistent without a heavy component framework.
- **TanStack Query (proposed)** — handles polling of job status, caching, and loading/error states cleanly.

### Operations

- **Nginx** — TLS termination + SPA static hosting + reverse proxy; documented in README.
- **systemd** — target service manager for Master Node services (`alam-api` gunicorn, `alam-terminal` Daphne, celery worker, celery beat). Docker Compose is a supported alternative under `deployment/docker/` (planned).
- **Prometheus + Grafana** — documented as future; use for Master Node metrics and job counters after core features work.

---

## 3. Alternatives considered (and why not chosen for MVP)

| Area | Alternative | Why not (now) |
|---|---|---|
| API framework | FastAPI | README and roadmap are Django-specific; Django admin/ORM/RBAC ecosystem is desired |
| DB | SQLite | Not suitable for concurrent workers and production durability |
| Broker | RabbitMQ | Redis is simpler and already listed in README; Celery works with both |
| Sync automation | `subprocess` calling `ansible-playbook` | Hand-rolled process management, argument escaping risks; Runner provides structured events and timeouts |
| Agent-based management | Salt/Agent on clients | README explicitly says no agent for the initial implementation |
| Frontend | Next.js SSR | No SEO/SSR requirement; SPA behind Nginx is simpler for an authenticated control panel |
| Frontend state | Redux Toolkit | TanStack Query + local state is sufficient; avoid global store complexity until needed |
| Deployment | Kubernetes | Single Master Node MVP; K8s adds operational cost |

---

## 4. Versioning and dependency policy (proposed at M1)

### Python

- Manage with `pyproject.toml` (PEP 621) or `requirements/` split (`base.txt`, `dev.txt`). Choose one at M1 and document it.
- **Dev/prod lockfile** committed (e.g., `requirements.txt` from pip-tools or `uv.lock`) — exact pins for production.
- Vulnerabilities: run `pip-audit` in CI.
- `ansible-core` and `ansible-runner` must be pinned together and tested together; record the compatible pair.

### Node.js

- `package.json` with `package-lock.json` committed.
- Node LTS (20.x or 22.x) via `.nvmrc` / `engines` field.
- Vulnerabilities: `npm audit --omit=dev` in CI.

### Ansible collections

- Only pin collections under `ansible/requirements.yml` if needed (e.g., `community.general`, `ansible.posix`).
- Playbooks must target `ansible-core` modules first; each collection use is reviewed (supply-chain risk).

### OS packages on client nodes

- Playbooks must support the declared support matrix: Ubuntu, Debian, Rocky Linux, AlmaLinux, RHEL-compatible.
- Package installation should use distribution-native package modules (`apt`, `dnf`/`package`), no `curl | bash` from the internet.

---

## 5. Compatibility matrix (target)

| Client OS | Package manager | Minimum Python for Ansible | Notes |
|---|---|---|---|
| Ubuntu 22.04 / 24.04 LTS | `apt` | 3.10+ | Primary target (MVP uses Ubuntu 24.04) |
| Debian 12 | `apt` | 3.11 | |
| Rocky Linux 9 | `dnf` | 3.9+ | `python3` present by default |
| AlmaLinux 9 | `dnf` | 3.9+ | |
| RHEL 9 | `dnf` | 3.9+ | May need `python3` installed |

> **Not Yet Verified:** matrix verified only against README's stated intent (`README.md:154-160`). Must be validated on real VMs in Milestone 3/5.

---

## 6. Repository tooling conventions (proposed)

| Concern | Tool | Config file (planned) |
|---|---|---|
| Python lint/format | Ruff | `pyproject.toml` |
| Python types | mypy (or pyright) | `pyproject.toml` / `pyrightconfig.json` |
| Python tests | pytest + pytest-django | `pyproject.toml` / `pytest.ini` |
| JS lint | ESLint | `frontend/eslint.config.*` |
| JS format | Prettier | `frontend/.prettierrc*` |
| JS types | `tsc --noEmit` | `frontend/tsconfig.json` |
| JS tests | Vitest + Testing Library | `frontend/vitest.config.*` |
| E2E | Playwright (later, M4+) | `frontend/playwright.config.*` |
| YAML lint | yamllint / ansible-lint | `.yamllint`, `ansible/.ansible-lint` |
| Secret scan | gitleaks or trufflehog in CI | `.github/workflows/` |
| CI | GitHub Actions | `.github/workflows/ci.yml` |

None of these files exist yet. Creating them is Milestone 1 work (see `DEVELOPMENT_ROADMAP.md`).

---

## 7. System requirements (target)

### Master Node (minimum for lab/MVP)

| Resource | Min | Recommended |
|---|---|---|
| OS | Ubuntu Server 24.04 LTS | same |
| CPU | 2 vCPU | 4 vCPU |
| RAM | 4 GB | 8 GB |
| Disk | 40 GB SSD | 100 GB SSD |
| Network | Reachable by clients for nothing; must reach clients on 22/tcp | Static IP or DNS name |

> **Not Yet Verified:** sizing is an estimate; validate with a 3-client lab in M3/M4.

### Client Nodes

- Any OS from the compatibility matrix.
- SSH server enabled on 22/tcp (configurable per node).
- An automation account with sudo privileges scoped to required operations.
- Outbound not required from clients.

---

## 8. Licensing of dependencies

| Dependency | License (as of audit) | Concern |
|---|---|---|
| Django, DRF, Celery, psycopg, ansible-core, ansible-runner | BSD / MIT / GPLv3 (ansible-core) | ansible-core is GPLv3; ALAM invokes it as a separate process/tool under Apache-2.0 — confirm distribution obligations with counsel before release |
| React, Vite, Tailwind, TypeScript | MIT / Apache-2.0 | Permissive |
| PostgreSQL | PostgreSQL License | Permissive |
| Redis | RSALv2 / SSPLv1 (Redis ≥ 7.4) vs BSD (7.2) | **Review**: choose/vet the Redis distribution (e.g., Valkey or Redis 7.2) when pinning at M1 |
| Nginx | BSD-2-Clause | Permissive |
| Prometheus / Grafana | Apache-2.0 / AGPL-3.0 (Grafana) | Grafana AGPL is fine for self-hosted internal use; note if distributing |

The project license is Apache License 2.0 ([`LICENSE`](../LICENSE)). Contributions are accepted under the individual or corporate terms in [`CLA.md`](../CLA.md).
