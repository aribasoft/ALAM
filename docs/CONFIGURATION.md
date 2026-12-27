# CONFIGURATION — ALAM

> **Status:** Planned environment-variable contract.
> **Reality check:** no `.env.example`, `settings.py`, `opencode.json`, or config file exists in the repository at commit `85e6c1b`. Every variable below is a **proposal** for Milestone 1. Names may be adjusted when M1 lands; if they are, this document must be updated in the same PR.
> **Security:** never commit real values. `.env` must be git-ignored once `.gitignore` is added at M1.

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

> Alternative: a single `DATABASE_URL` (`postgresql://user:pass@host:5432/alam`). M1 must pick one convention and stick to it.

### 2.3 Redis / Celery

| Variable | Required | Example | Notes |
|---|---|---|---|
| `REDIS_URL` | yes | `redis://127.0.0.1:6379/0` | Broker + cache basis |
| `CELERY_BROKER_URL` | yes | `redis://127.0.0.1:6379/1` | Separate DB index from cache recommended |
| `CELERY_RESULT_BACKEND` | no | `redis://127.0.0.1:6379/2` | Job state is authoritative in PostgreSQL |

### 2.4 ALAM application settings (proposed)

| Variable | Required | Example | Notes |
|---|---|---|---|
| `ALAM_MASTER_KEY` | yes | `base64-or-hex-32-byte-key` | Envelope-encryption key for SSH private keys. **Backup separately from the database.** Rotating it requires re-encryption procedure (`SECURITY_ARCHITECTURE.md`). |
| `ALAM_PLAYBOOK_DIR` | yes | `/opt/alam/ansible/playbooks` | Absolute path to the server-side playbook registry root; API must never accept arbitrary paths |
| `ALAM_INVENTORY_DIR` | no | `/opt/alam/ansible/run` | Writable only by worker user |
| `ALAM_JOB_TIMEOUT_SECONDS` | no | `900` | Per-job hard timeout |
| `ALAM_JOB_LOG_MAX_BYTES` | no | `1048576` | Cap stored stdout/stderr per job |
| `ALAM_SSH_CONNECT_TIMEOUT` | no | `10` | Seconds |
| `ALAM_ALLOW_HOST_KEY_MISMATCH` | no | `false` | **Must remain false** in production |
| `ALAM_AUDIT_RETENTION_DAYS` | no | `365` | Retention policy |
| `ALAM_APPROVAL_REQUIRED_RISK_LEVELS` | no | `high,critical` | M6 approval workflow |

### 2.5 Auth / tokens (proposed, M2)

| Variable | Required | Example | Notes |
|---|---|---|---|
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | no | `15` | Short-lived |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | no | `7` | Rotated on use |
| `ALAM_AUTH_MODE` | no | `jwt` | `jwt` (proposed default); session mode decision documented in `AUTHENTICATION_AND_RBAC.md` |
| `ALAM_MFA_REQUIRED_FOR_ADMIN` | no | `true` | M2/M5 target |
| `ALAM_LOGIN_RATE_LIMIT` | no | `5/min` | Rate-limit login attempts |

### 2.6 CORS / HTTP (proposed)

| Variable | Required | Example | Notes |
|---|---|---|---|
| `CORS_ALLOWED_ORIGINS` | dev | `http://localhost:5173` | Only needed in split-origin dev; production is same-origin via Nginx |

---

## 3. Frontend environment variables (proposed, M1)

Vite exposes only `VITE_`-prefixed variables to the browser.

| Variable | Required | Example | Notes |
|---|---|---|---|
| `VITE_API_BASE_URL` | yes | `http://127.0.0.1:8000/api/v1` | Dev only; in production the SPA calls same-origin `/api/v1` |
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

## 5. Example `.env.example` (proposed — file does not exist yet)

```dotenv
# --- Django ---
DJANGO_SETTINGS_MODULE=config.settings.dev
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

# --- Database ---
POSTGRES_DB=alam
POSTGRES_USER=alam
POSTGRES_PASSWORD=change-me
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432

# --- Redis / Celery ---
REDIS_URL=redis://127.0.0.1:6379/0
CELERY_BROKER_URL=redis://127.0.0.1:6379/1
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/2

# --- ALAM ---
ALAM_MASTER_KEY=change-me-generate-a-random-key
ALAM_PLAYBOOK_DIR=/opt/alam/ansible/playbooks
ALAM_JOB_TIMEOUT_SECONDS=900
ALAM_SSH_CONNECT_TIMEOUT=10
ALAM_ALLOW_HOST_KEY_MISMATCH=false
```

> **Not Yet Verified:** this template has not been executed because the backend does not exist yet. When M1 lands, `.env.example` must be generated/checked by a test that asserts every variable read by `settings.py` appears in it.

---

## 6. Secret handling rules

| Rule | Detail |
|---|---|
| `.env` is never committed | Add `.env`, `.env.*` (except `.env.example`) to `.gitignore` at M1 |
| Production secrets | Supplied via systemd `EnvironmentFile=` with `0600` permissions owned by root or the service user, or a secret manager |
| `ALAM_MASTER_KEY` backups | Stored separately from database backups; without it, stored SSH keys cannot be decrypted |
| Rotation | `DJANGO_SECRET_KEY` rotation logs out sessions/tokens; `ALAM_MASTER_KEY` rotation needs a re-encrypt command (to be built) |
| Logging | Never log env values; redact `*_KEY`, `*_PASSWORD`, `*_TOKEN`, `*_SECRET` |
