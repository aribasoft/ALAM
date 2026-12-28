# CONFIGURATION — ALAM

> **M1 and M2 partially implemented.** Use the [development setup](DEVELOPMENT_SETUP.md) and [environment template](../.env.example). Development reads the root .env file. Production reads process variables and requires a 32-byte hex master key. Job execution and approvals remain planned.

---

## 1. Configuration principles

1. **12-factor:** all environment-specific values come from environment variables; no secrets in code or defaults in production.
2. **Fail fast:** the backend must refuse to start in production if a required secret is missing or still the development default.
3. **Separate settings modules:** `config/settings/base.py`, `dev.py`, `prod.py` (planned) selected by `DJANGO_SETTINGS_MODULE`.
4. **Frontend only gets public values** (`VITE_*`); never put secrets in frontend env.

---

## 2. Backend environment variables (proposed, M1)

### 2.1 Django core

| Variable | Required | Example | Notes |
|---|---|---|---|
| `DJANGO_SETTINGS_MODULE` | yes | `config.settings.dev` / `config.settings.prod` | Required in prod |
| `DJANGO_SECRET_KEY` | yes (prod) | `change-me-long-random-string` | No default in prod; generate with `python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `DJANGO_DEBUG` | yes | `false` | Must be `false` in production |
| `DJANGO_ALLOWED_HOSTS` | yes (prod) | `alam.example.com,127.0.0.1` | Comma-separated |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | prod | `https://alam.example.com` | Required behind HTTPS proxy |
| `DJANGO_LOG_LEVEL` | no | `INFO` | `DEBUG` never in prod |

### 2.2 Database

| Variable | Required | Example | Notes |
|---|---|---|---|
| `POSTGRES_DB` | yes | `alam` | |
| `POSTGRES_USER` | yes | `alam` | |
| `POSTGRES_PASSWORD` | yes | `change-me` | Secret |
| `POSTGRES_HOST` | yes | `127.0.0.1` | |
| `POSTGRES_PORT` | no | `5432` | |

D-10 selects separate PostgreSQL variables.

### 2.3 Redis / Celery

| Variable | Required | Example | Notes |
|---|---|---|---|
| `REDIS_URL` | yes | `redis://127.0.0.1:6379/0` | Broker + cache basis |
| `CELERY_BROKER_URL` | yes | `redis://127.0.0.1:6379/1` | Separate DB index from cache recommended |
| `CELERY_RESULT_BACKEND` | no | `redis://127.0.0.1:6379/2` | Job state is authoritative in PostgreSQL |

### 2.4 ALAM application settings (proposed)

| Variable | Required | Example | Notes |
|---|---|---|---|
| `ALAM_MASTER_KEY` | yes | `64 hexadecimal characters` | Envelope-encryption key for SSH private keys. **Backup separately from the database.** Rotating it requires re-encryption procedure (`SECURITY_ARCHITECTURE.md`). |
| `ALAM_PLAYBOOK_DIR` | yes | `/opt/alam/ansible/playbooks` | Absolute path to the server-side playbook registry root; API must never accept arbitrary paths |
| `ALAM_INVENTORY_DIR` | no | `/opt/alam/ansible/run` | Writable only by worker user |
| `ALAM_JOB_TIMEOUT_SECONDS` | no | `900` | Per-job hard timeout |
| `ALAM_JOB_LOG_MAX_BYTES` | no | `1048576` | Cap stored stdout/stderr per job |
| `ALAM_SSH_CONNECT_TIMEOUT` | no | `10` | Seconds |
| `ALAM_ALLOW_HOST_KEY_MISMATCH` | no | `false` | **Must remain false** in production |
| `ALAM_AUDIT_RETENTION_DAYS` | no | `365` | Retention policy |
| `ALAM_APPROVAL_REQUIRED_RISK_LEVELS` | no | `high,critical` | M6 approval workflow. D-13 requires both values and permits additional levels |

### 2.5 Auth / tokens (M2)

| Variable | Required | Example | Notes |
|---|---|---|---|
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | no | `15` | Short-lived |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | no | `7` | Rotated on use |
| `ALAM_AUTH_MODE` | no | `jwt` | `jwt` (proposed default); session mode decision documented in `AUTHENTICATION_AND_RBAC.md` |
| `ALAM_MFA_REQUIRED_FOR_ADMIN` | no | `false` | Set true to require enrollment before Admin actions and block disabling MFA. |
| `ALAM_LOGIN_RATE_LIMIT` | no | `5/min` | Fixed per IP and username in M2. Configurable rate planned |

### Password reset email

Configure the same environment for the API and Celery worker. Restart both after edits.

| Variable | Production value |
|---|---|
| `ALAM_PUBLIC_URL` | HTTPS dashboard origin without path or query, for example `https://alam.example.com` |
| `DEFAULT_FROM_EMAIL` | Sender authorized by your mail provider |
| `EMAIL_HOST`, `EMAIL_PORT` | SMTP server and STARTTLS port, typically 587 |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | SMTP credentials if required by the relay |
| `EMAIL_USE_TLS` | `true` for STARTTLS |

Production startup requires the public HTTPS origin, SMTP host, STARTTLS and a configured sender. A running Celery worker delivers recovery emails. Development alone uses a private file mailbox when EMAIL_HOST is empty. Set the dashboard hostname in DJANGO_ALLOWED_HOSTS and its HTTPS origin in DJANGO_CSRF_TRUSTED_ORIGINS.

### 2.6 CORS / HTTP (proposed)

| Variable | Required | Example | Notes |
|---|---|---|---|
| `CORS_ALLOWED_ORIGINS` | dev | `http://localhost:5173` | Only needed in split-origin dev; production is same-origin via Nginx |

---

## 3. Frontend environment variables (proposed, M1)

Vite exposes only `VITE_`-prefixed variables to the browser.

| Variable | Required | Example | Notes |
|---|---|---|---|
| `VITE_API_BASE_URL` | yes | `/api/v1` | Same origin through Vite or Nginx |
| `VITE_APP_NAME` | no | `ARIBA Control Center` | Display only |

**Never** put tokens, secrets, or credentials in `VITE_*` variables.

---

## 4. OpenCode / project AI skills configuration (planned)

OpenCode auto-discovers project skills at `.opencode/skills/<name>/SKILL.md` (no `opencode.json` needed; verified against OpenCode 1.19.6). If a future `opencode.json` is added, it must start with:

```json
{ "$schema": "https://opencode.ai/config.json" }
```

Restart OpenCode after skill changes.

---

## 5. Environment template

Use `scripts/init-dev` once from the repository root. It creates .env with generated local secrets. Vite uses the same file for public VITE_ variables. The example coverage test is in [test_platform.py](../backend/tests/test_platform.py). Local container ports are 15432 and 16379. Use the standard service ports only for separately configured services.

## 6. Secret handling rules

| Rule | Detail |
|---|---|
| `.env` is never committed | Add `.env`, `.env.*` (except `.env.example`) to `.gitignore` at M1 |
| Production secrets | Supplied via systemd `EnvironmentFile=/etc/alam/alam.env`, owned `root:alam` with mode `0640` (`/etc/alam` mode `0750`), or a secret manager. The first registration code is never placed in this file. |
| `ALAM_MASTER_KEY` backups | Stored separately from database backups; without it, stored SSH keys cannot be decrypted |
| Rotation | `DJANGO_SECRET_KEY` rotation logs out sessions/tokens; `ALAM_MASTER_KEY` rotation needs a re-encrypt command (to be built) |
| Logging | Never log env values; redact `*_KEY`, `*_PASSWORD`, `*_TOKEN`, `*_SECRET` |
