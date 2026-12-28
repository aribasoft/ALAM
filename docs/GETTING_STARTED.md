# GETTING STARTED — ALAM

> **Welcome.** This guide is for a developer, operator, or AI assistant joining the ALAM project. It tells you what ALAM is, what state the repository is actually in, what to read first, and how to make your first contribution safely.
>
> **M1 in progress.** Use [local development setup](DEVELOPMENT_SETUP.md) for the running app. The [offline preview](ALAM.html) uses sample data.

---

## 1. What is ALAM?

**ARIBA Linux Automation Manager** — a web-based control plane for managing Linux servers: register servers via SSH, run curated Ansible playbooks (install software, update systems, manage users, configure SSH, backups, reporting), and track every execution with logs, status, audit trails, and role-based access. Full vision: `README.md` and `PROJECT_OVERVIEW.md`.

**Product boundaries (MVP):**
- Linux servers only (Ubuntu 24.04 LTS primary; RHEL-family distros as supported for catalog playbooks).
- Playbook catalog is allow-listed and reviewed — no arbitrary code execution through the UI.
- Human-approved job execution; approval workflow for high/critical risk actions (M6).
- The future AI assistant is proposal-only and must never bypass approvals, path allow-lists, or host-key verification.

## 2. Who is it for?

| Role | Uses ALAM to |
|---|---|
| **Admin** | Manage users/roles, register servers and credentials, review/enable playbooks, approve high-risk jobs, configure system, review audit log |
| **Operator** | Run enabled playbooks on registered servers, monitor jobs, respond to alerts |
| **Viewer** | Read dashboards, server inventory, job history and logs |

## 3. What exists today (honest inventory)

| Item | Status |
|---|---|
| `README.md` (original vision, updated with status) | Present |
| [Offline preview](ALAM.html) and [lab scope](PROTOTYPE.md) | Interactive sample data only |
| Documentation set in `docs/` (this folder) | Present (2026-12-27) |
| OpenCode project skills in `.opencode/skills/` (13) | Present (2026-12-27) |
| Django/DRF, React, tests, local services | Implemented for M1 platform checks |
| Ansible and deployment | Layout and Nginx template available. Playbooks and production installer planned. |
| GitHub Actions | Workflow added. Hosted checks pending. |

## 4. Your first 40 minutes: reading path

Pick your role; skim the rest.

**Everyone (15 min)**
1. `PROJECT_OVERVIEW.md` — what/why, goals, feature overview.
2. `PROJECT_AUDIT.md` — current state and risks; internalize the status-label rule.
3. `DEVELOPER_WORKFLOW.md` — branch/commit/PR flow and AI-agent rules.

**Backend developer (next 25 min)**
4. `SYSTEM_ARCHITECTURE.md` (components, job lifecycle, ADRs) → `TECHNOLOGY_STACK.md` → `DATABASE_DESIGN.md` → `API_DOCUMENTATION.md` → `AUTHENTICATION_AND_RBAC.md` → `SECURITY_ARCHITECTURE.md`.

**Frontend developer (next 25 min)**
4. `SYSTEM_ARCHITECTURE.md` → `API_DOCUMENTATION.md` → `AUTHENTICATION_AND_RBAC.md` → `DEVELOPMENT_SETUP.md` §frontend.

**Automation/Ansible engineer (next 25 min)**
4. `ANSIBLE_AUTOMATION.md` → `LINUX_SERVER_MANAGEMENT.md` → `SECURITY_ARCHITECTURE.md` §Ansible → `DEVELOPMENT_ROADMAP.md` M5.

**DevOps/operator (next 25 min)**
4. `INSTALLATION_GUIDE.md` → `CONFIGURATION.md` → `LINUX_SERVER_MANAGEMENT.md` → `RELEASE_AND_DEPLOYMENT.md` → `BACKUP_AND_RECOVERY.md` → `MONITORING_AND_LOGGING.md` → `TROUBLESHOOTING.md`.

Then: `DEVELOPMENT_PLAN.md` to see available tasks (starts at M1), and `CONTRIBUTION_GUIDE.md` before your first PR.

## 5. Prerequisites (to build once M1 exists)

- Python 3.12+, Node.js LTS (20/22), PostgreSQL 16, Redis 7, git; Docker optional; Ansible not required to run backend unit tests, required for playbook lab verification (`ansible-core` 2.17+ on a lab VM or WSL).
- An OS for lab testing: Ubuntu 24.04 VM and optionally Rocky/AlmaLinux 9 VM (disposable; no production creds).
- Local environment details and current verified/unverified status: `DEVELOPMENT_SETUP.md` and `INSTALLATION_GUIDE.md`.

## 6. Key concepts to know

- **Master** — the ALAM host (Ubuntu 24.04) running API, worker, beat, frontend static files, PostgreSQL, Redis, Nginx.
- **Node** — a managed Linux server registered in ALAM; grouped; enabled/disabled.
- **Playbook** — a registered, reviewed Ansible YAML from `ansible/playbooks/`, versioned by hash, disabled by default. **Job** — one execution of a playbook with parameters against selected targets (node IDs and/or group IDs, resolved and deduplicated). States: `pending_approval` (M6), `queued`, `running`, `cancelling`, `succeeded`, `failed`, `cancelled`.
- **Targets** — explicit node IDs and/or node group IDs; disabled nodes excluded.
- **Credential** — SSH key or password stored encrypted at rest (AES-GCM envelope with `ALAM_MASTER_KEY`), write-only through the API.
- **Host-key fingerprint** — must be confirmed/verified before connecting; mismatch is a blocking failure.
- **Audit event** — append-only record of security-relevant actions.
- **Status labels** — `Implemented`, `Partially Implemented`, `Planned`, `Not Yet Verified` (defined in `docs/README.md`). Never misrepresent planned features as done.

## 7. How to make your first change

1. Claim a task from `DEVELOPMENT_PLAN.md` (M1 tasks are first) in an issue, read the [Apache-2.0 license](../LICENSE), and complete the applicable [CLA](../CLA.md) part before a first Contribution is merged; confirm the maintainer has created the remaining repo files (M1-T01/T02).
2. Follow `DEVELOPER_WORKFLOW.md`: branch → implement with matching OpenCode skill → tests → docs status update → PR with task ID.
3. If you are an AI assistant: load the relevant skill, read before editing, never fabricate commands/endpoints/verification, don't commit or push unless asked, never expose secrets.

## 8. Ground rules (non-negotiables)

- Security first: least privilege, default deny, encrypted credentials, host-key verification, audit everything, no secrets in repo/logs.
- Server-side enforcement: UI restrictions are convenience only.
- Honest documentation: update status labels in the same PR as the code; no invented results.
- Small PRs, Conventional Commits, tests with features.
- Linux-only scope; Ansible FQCN and idempotency; no `curl | bash`.

## 9. Where to look when stuck

| Question | Read |
|---|---|
| "Why is this folder empty?" | `PROJECT_AUDIT.md`; roadmap says code starts at M1 |
| "How do I run backend/frontend?" | `DEVELOPMENT_SETUP.md` (planned commands clearly marked) |
| "What should I build next?" | `DEVELOPMENT_PLAN.md` |
| "Is feature X done?" | The feature doc's status line + `PROJECT_AUDIT.md` feature matrix |
| "Something is failing in deployment" | `TROUBLESHOOTING.md`, `INSTALLATION_GUIDE.md` |
| "How do I report a security issue?" | Privately to the maintainer until `SECURITY.md` exists (`CONTRIBUTION_GUIDE.md` §5) |
| "Which skill do I load?" | Table in `DEVELOPER_WORKFLOW.md` §4 |

**Next step:** open `DEVELOPMENT_PLAN.md`, pick `M1-T01`, and start building — the plan is ready, the code is waiting.
