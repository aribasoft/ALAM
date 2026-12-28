# ALAM local development

**M3 implemented locally.** Manage accounts and Linux clients. General job execution and production installation remain planned. Use a disposable development database.

## 1. Developer prerequisites

Use Python 3.12–3.14 with uv, Node.js 22.13+ with npm, Git and Docker Compose v2. The local checks used Python 3.13, Node 22, PostgreSQL 16 and Redis 7. The locked dependencies are in [uv.lock](../backend/uv.lock) and [package-lock.json](../frontend/package-lock.json).

## 2. Clone

```sh
git clone https://github.com/aribasoft/ALAM.git
cd ALAM
```

Use a checkout containing the M3 changes. Run each block from the repository root.

## 3. Configure development

```sh
scripts/init-dev
scripts/dev-services up -d --wait
```

Run init-dev once. It creates a private root .env with random Django, PostgreSQL and MFA encryption keys and refuses to overwrite an existing file. The Compose stack binds PostgreSQL on loopback port 15432 and Redis on 16379. Keep the same database credentials across restarts. Use `scripts/dev-services stop` to stop the containers without deleting data. To use existing services instead, set the PostgreSQL and Redis variables in .env and skip Compose.

## 4. Backend

```sh
cd backend
uv sync --locked
uv run python manage.py migrate
# Empty installation only. Copy the displayed code privately.
uv run python manage.py registration_code
uv run python manage.py runserver 127.0.0.1:8000
```

Check [liveness](http://127.0.0.1:8000/api/v1/health/) and [readiness](http://127.0.0.1:8000/api/v1/health/ready/). Readiness requires PostgreSQL and Redis. The metadata and schema endpoints require authentication. The code expires after 30 minutes. Run the command again to replace an unused code. It refuses to run after the first account exists. Use a private server terminal. Keep codes out of logs and chat. For an older development .env with an empty ALAM_MASTER_KEY, generate 32 random bytes encoded as 64 hex characters and store them in that private file before MFA enrollment. Preserve existing keys. Use `uv run python manage.py spectacular --validate` for the local schema.

## 5. Frontend

In a second terminal run

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5197
```

On a fresh database open [Register the first Admin](http://127.0.0.1:5197/register). Supply the code, username, recovery email, and a password of at least 12 characters. Registration closes on success and the browser opens [Sign in](http://127.0.0.1:5197/login). Sign in with the username and password. Later users receive a temporary password and role from **Users → Add user**. They must change that password at first login.

 On the Account page, scan the QR code using your authenticator, verify a fresh code and store the eight single-use recovery codes privately. Admins can create users, change roles, deactivate accounts and reset passwords under Users. A reset requires a password change before other protected actions. View security events under Audit log.

Keep the browser on the same loopback hostname. Refresh cookies require a secure context. Use HTTPS outside local development.
Vite proxies /api/ to the local Django server. The status view reads both checks on load and on manual retry. This HTTP setup is for loopback development. The HTTPS lab checkpoint is still pending.

### Password recovery

Run the email worker in another terminal from the repository root.

```sh
cd backend
DJANGO_SETTINGS_MODULE=config.settings.dev uv run celery -A config worker -P solo -c 1
```

Open [Forgot password](http://127.0.0.1:5197/forgot-password) and enter the account email. When EMAIL_HOST is unset in development, read the latest private message under `~/.local/state/alam/mail/` on the worker machine. The file contains a live reset link. Keep it private and remove test mail after use. Set ALAM_PUBLIC_URL to the URL printed by Vite if the port changes. Use [SMTP settings](CONFIGURATION.md) for real delivery. Accounts created before email support can add a recovery address under **Account → Change recovery email**.

## 6. Verification

```sh
(cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy .)
(cd backend && uv run python manage.py check && uv run python manage.py makemigrations --check --dry-run)
(cd backend && uv run pytest --cov=api --cov=config --cov=authentication --cov=nodes --cov=automation)
(cd backend && uv run python ../docs/tools/render_api.py --check && uv run python ../docs/tools/check_api.py)
tests/worker-smoke.sh
(cd frontend && npm run lint && npm run typecheck && npm test && npm run build)
```

The database account needs permission to create a test database. The worker check starts and stops a temporary Celery worker on a dedicated queue. For a long-running development worker use `cd backend && DJANGO_SETTINGS_MODULE=config.settings.dev uv run celery -A config worker`.

For M1-T15, a repository administrator must require the backend, frontend and secrets checks on main after their first successful GitHub Actions run. Require maintainer approval as described in the [workflow](DEVELOPER_WORKFLOW.md).

## 7. Ansible development setup [M3+]

Install the OpenSSH client on the Master. Backend uv sync installs Paramiko, Ansible Core and Runner. Run migrations and keep a worker running from backend with `DJANGO_SETTINGS_MODULE=config.settings.dev uv run celery -A config worker -P solo -c 1`. Open /nodes after login. See [trust setup and lab checks](LINUX_SERVER_MANAGEMENT.md#local-verification).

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
