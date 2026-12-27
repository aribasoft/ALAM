# DEVELOPMENT SETUP — ALAM

> **Status:** Planned / **Not Yet Verified**.
> **Current repository reality:** only `README.md` and `docs/` exist. `backend/` and `frontend/` will be created in Milestone 1. Commands below marked **[M1+]** cannot run until then; commands marked **[today]** work on the current repository.

---

## 1. Developer prerequisites

| Tool | Version | Why |
|---|---|---|
| Git | any current | version control |
| Python | 3.12+ (target) | Django backend |
| Node.js + npm | Node 20/22 LTS | React frontend |
| PostgreSQL | 16.x | database |
| Redis | 7.x | Celery broker |
| Ansible | `ansible-core` (pinned at M1) | playbook development |
| OpenCode | 1.19.x (validated on 1.19.6) | AI skills in `.opencode/skills/` |

Optional: Docker/Podman if you prefer containerized PostgreSQL/Redis locally.

---

## 2. Clone [today]

```bash
git clone https://github.com/aribasoft/ALAM.git
cd ALAM
git status
```

---

## 3. Repository layout you should expect after Milestone 1

```text
ALAM/
├── backend/          # Django project (planned M1)
├── frontend/         # React + TS + Vite (planned M1)
├── ansible/          # inventory/, playbooks/, roles/, group_vars/, ansible.cfg (planned M3–M5)
├── deployment/       # nginx/, docker/ (planned M1/M7)
├── docs/             # this documentation system (exists)
├── scripts/          # dev/ops helper scripts (planned)
├── tests/            # cross-cutting/integration tests (planned)
├── .opencode/skills/ # project AI skills (exists)
├── .env.example      # env template (planned M1)
└── README.md
```

Until M1 lands, do not create ad-hoc backend/frontend folders in a PR that is not the M1 scaffolding PR — coordinate in an issue first (see `DEVELOPER_WORKFLOW.md`).

---

## 4. Quick local services with containers [optional, today]

```yaml
# docker-compose.dev.yml (example only — NOT in repo)
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: alam
      POSTGRES_USER: alam
      POSTGRES_PASSWORD: alam_dev_only
    ports: ["5432:5432"]
  redis:
    image: redis:7
    ports: ["6379:6379"]
```

> **Not Yet Verified:** no compose file exists in the repository. If you use one locally, keep it out of commits unless the team decides to adopt it (would be `deployment/docker/`).

---

## 5. Backend development setup [M1+]

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../.env.example ../.env
# edit ../.env with local DB/Redis values
python manage.py migrate
python manage.py runserver
```

Workers:

```bash
celery -A config worker -l info
```

Tests/lint (target commands, confirmed when config files land):

```bash
ruff check .
ruff format --check .
pytest
```

> **Not Yet Verified:** module path `config`, requirements filenames, and lint configuration are proposed; confirm against the M1 commit.

---

## 6. Frontend development setup [M1+]

```bash
cd frontend
npm ci
npm run dev
```

The dev server needs the API base URL. The exact env var name (e.g. `VITE_API_BASE_URL`) is proposed in `CONFIGURATION.md` and must be confirmed at M1.

Checks:

```bash
npm run lint
npm run typecheck
npm test
```

---

## 7. Ansible development setup [M3+]

- Playbooks live in `ansible/playbooks/`.
- Shared roles in `ansible/roles/`.
- Variables in `ansible/group_vars/`.
- `ansible/ansible.cfg` sets safe defaults (host key checking, timeout, SSH pipelining as decided).

Lint (once config exists):

```bash
ansible-lint ansible/
yamllint ansible/
```

Test against throwaway VMs (Multipass/Vagrant/Proxmox) — never against production hosts from a dev workstation.

---

## 8. Working with OpenCode skills [today]

Project skills are in `.opencode/skills/<skill-name>/SKILL.md`. OpenCode auto-discovers them from the project root. **Restart OpenCode** after adding or editing a skill. Validate frontmatter with:

```bash
for f in .opencode/skills/*/SKILL.md; do
  echo "== $f"; sed -n '1,5p' "$f"
done
```

Skill inventory and responsibilities: `docs/README.md` and each skill's `SKILL.md`.

---

## 9. Definition of a healthy local environment

| Check | Expected |
|---|---|
| `git status` | clean or only intended changes |
| `python manage.py check` [M1+] | no issues |
| `pytest` [M1+] | all tests pass |
| `npm run lint && npm run typecheck && npm test` [M1+] | pass |
| `curl http://127.0.0.1:8000/api/v1/health/` [M1+] | 200 with status JSON |
| Redis/Postgres running | `redis-cli ping` → `PONG`; `pg_isready` → accepting |

---

## 10. Common local issues

See `TROUBLESHOOTING.md`. Typical first-run issues: PostgreSQL auth (`peer` vs `md5`/`scram`), Redis not running, `.env` missing, port 8000 already in use.
