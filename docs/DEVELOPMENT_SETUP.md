# ALAM local development

**M1 in progress.** Run the web shell and platform checks locally. Login, client management, playbooks and production installation belong to later milestones. Use a disposable development database.

## 1. Developer prerequisites

Use Python 3.12–3.14 with uv, Node.js 22.13+ with npm, Git and Docker Compose v2. The local checks used Python 3.13, Node 22, PostgreSQL 16 and Redis 7. The locked dependencies are in [uv.lock](../backend/uv.lock) and [package-lock.json](../frontend/package-lock.json).

## 2. Clone

```sh
git clone https://github.com/aribasoft/ALAM.git
cd ALAM
```

Use a checkout containing the M1 changes. Run each block from the repository root.

## 3. Configure development

```sh
scripts/init-dev
scripts/dev-services up -d --wait
```

Run init-dev once. It creates a private root .env with random Django and PostgreSQL credentials and refuses to overwrite an existing file. The Compose stack binds PostgreSQL on loopback port 15432 and Redis on 16379. Keep the same database credentials across restarts. Use `scripts/dev-services stop` to stop the containers without deleting data. To use existing services instead, set the PostgreSQL and Redis variables in .env and skip Compose.

## 4. Backend

```sh
cd backend
uv sync --locked
uv run python manage.py migrate
uv run python manage.py runserver 127.0.0.1:8000
```

Check [liveness](http://127.0.0.1:8000/api/v1/health/) and [readiness](http://127.0.0.1:8000/api/v1/health/ready/). Readiness requires PostgreSQL and Redis. The metadata and schema endpoints require authentication. M1 validates JWTs but does not issue them. Use `uv run python manage.py spectacular --validate` for the local schema.

## 5. Frontend

In a second terminal run

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5197
```

Open the URL Vite prints. Vite proxies /api/ to the local Django server. The status view reads both checks on load and on manual retry. This HTTP setup is for loopback development. The HTTPS lab checkpoint is still pending.

## 6. Verification

```sh
(cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy .)
(cd backend && uv run python manage.py check && uv run python manage.py makemigrations --check --dry-run)
(cd backend && uv run pytest --cov=api --cov=config --cov=authentication)
(cd backend && uv run python ../docs/tools/render_api.py --check && uv run python ../docs/tools/check_api.py)
tests/worker-smoke.sh
(cd frontend && npm run lint && npm run typecheck && npm test && npm run build)
```

The database account needs permission to create a test database. The worker check starts and stops a temporary Celery worker on a dedicated queue. For a long-running development worker use `cd backend && DJANGO_SETTINGS_MODULE=config.settings.dev uv run celery -A config worker`.

For M1-T15, a repository administrator must require the backend, frontend and secrets checks on main after their first successful GitHub Actions run. Require maintainer approval as described in the [workflow](DEVELOPER_WORKFLOW.md).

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
