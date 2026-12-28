# TROUBLESHOOTING — ALAM

> **Status:** Reference guide / **Not Yet Verified**.
> ALAM application code does not exist yet; the application-level sections describe expected failures for the planned design and become testable from Milestone 1. Generic Linux/SSH/Ansible/PostgreSQL/Redis diagnostics are valid today.

---

## 1. How to diagnose systematically

1. **Identify the layer:** browser/SPA → Nginx → API (gunicorn) → PostgreSQL/Redis → Celery worker → Ansible Runner → SSH → client node.
2. **Check health endpoints** (planned M1): `curl -s http://127.0.0.1:8000/api/v1/health/` and `/api/v1/health/ready/`.
3. **Check service state:** `systemctl status <service>`, `journalctl -u <service> -n 100 --no-pager`.
4. **Correlate with `request_id`** from the API error response in backend logs.
5. **Check the job record** for per-host result message before diving into raw logs.
6. **Reproduce in the lab**, not on production.

---

## 2. Current repository issues (today)

| Symptom | Cause | Fix |
|---|---|---|
| `git clone https://github.com/boniyeamincse/ariba-linux-automation-manager.git` → 404 | Old README URL (stale) | Use `https://github.com/aribasoft/ALAM.git` (README corrected in this pass) |
| Commands like `ansible-playbook ansible/playbooks/install_lamp.yml` fail: file not found | Playbooks are not implemented yet | See `ANSIBLE_AUTOMATION.md`; playbooks land in M4/M5 |
| `backend/`, `frontend/`, `.env.example` missing | Not implemented yet | Milestone 1 (`DEVELOPMENT_ROADMAP.md`) |
| Skills not visible in OpenCode after adding `.opencode/skills/` | OpenCode loads config at startup | Restart OpenCode |
| `docs/idea.md` differs from README only by newline | It is the archived original | No action; README is canonical |

---

## 3. SSH problems (relevant today for lab, later for ALAM probes)

| Symptom | Likely cause | Diagnosis | Fix |
|---|---|---|---|
| `Permission denied (publickey)` | Wrong user/key, key not in `authorized_keys`, wrong permissions | `ssh -vvv -i key -o IdentitiesOnly=yes alam@IP` | Copy key (`ssh-copy-id`), fix `~/.ssh` (700) and `authorized_keys` (600) ownership/permissions |
| `Host key verification failed` | Host key changed or unknown | `ssh-keygen -F IP` / compare fingerprint | Confirm legitimate change with host owner; update stored fingerprint in ALAM (M3 flow); do **not** disable verification |
| Connection timeout | Firewall, wrong port/IP, sshd down | `nc -vz IP 22`, `systemctl status ssh` on client | Open port, fix address, start sshd |
| `sudo: a password is required` | Missing NOPASSWD sudo for `alam` | On client: `sudo -n true` | Add scoped sudoers entry (`INSTALLATION_GUIDE.md` §6.2) |
| `python3: command not found` on RHEL-family | Minimal install | `ssh alam@IP python3 --version` | Install `python3` on client |

---

## 4. Ansible problems

| Symptom | Likely cause | Fix |
|---|---|---|
| `UNREACHABLE` | SSH/network/host-key issue | Work through §3 first |
| `No module named ...` / Python interpreter warning | Wrong/missing Python on client | Ensure `python3` installed; set `ansible_python_interpreter` in `group_vars/all.yml` if needed |
| `Missing sudo password` | `become: true` without NOPASSWD sudo | Scope sudoers |
| Playbook partially succeeds | One host failed; Ansible continues by default | Read per-host results in the job detail; fix host; re-run (playbooks are idempotent) |
| `ansible-lint` failures in CI | Rule violations | Run `ansible-lint ansible/` locally and fix; FQCN modules, no shell where possible |
| Job stuck `running` | Worker crashed or runner hung | Check worker logs; beat reconciler (M4) marks stale jobs failed; verify timeout setting |

---

## 5. Backend / Django problems (from M1)

| Symptom | Likely cause | Diagnosis | Fix |
|---|---|---|---|
| `connection refused`/`could not connect to server` (PostgreSQL) | PG not running, wrong host/port/creds | `pg_isready`, `journalctl -u postgresql` | Start PostgreSQL; check `POSTGRES_*` env |
| `peer authentication failed` | Local socket auth mismatch | Check `pg_hba.conf` | Connect via `127.0.0.1` with password (`POSTGRES_HOST=127.0.0.1`) or adjust `pg_hba.conf` |
| `Redis connection refused` | Redis down | `redis-cli ping` | `sudo systemctl start redis-server` |
| `DJANGO_SECRET_KEY missing` on startup | Env not loaded | `journalctl -u alam-api` | Load `/etc/alam/alam.env` (`root:alam`, 0640); copy `.env.example` → `.env` for dev |
| `DisallowedHost` | `DJANGO_ALLOWED_HOSTS` missing host | API response/log | Add hostname to `DJANGO_ALLOWED_HOSTS` |
| 403 CSRF | CSRF config behind proxy | Check `DJANGO_CSRF_TRUSTED_ORIGINS` | Add `https://<master>` |
| `makemigrations` shows pending changes | Model changed without migration | `python manage.py makemigrations --check --dry-run` | Create migration, commit it |
| Port 8000 in use (dev) | Another process | `ss -ltnp | grep 8000` | Stop it or use another port |

---

## 6. Celery / jobs problems (from M4)

| Symptom | Likely cause | Fix |
|---|---|---|
| Jobs stay `queued` | No worker consuming, wrong broker URL | `celery -A config inspect ping`; check `CELERY_BROKER_URL`; start worker |
| Job fails immediately with `validation error` | Playbook disabled or params invalid | Check job error; enable playbook or fix params |
| `cancelling` never becomes `cancelled` | Runner process not terminated | Worker must kill process group; check worker logs; reconciler marks stale |
| Log empty | Playbook used `no_log` (expected) or runner capture failed | Check runner artifacts; verify worker permissions on `ALAM_INVENTORY_DIR` |
| `Permission denied` writing inventory | Worker user lacks write access to `ALAM_INVENTORY_DIR` | Fix ownership to worker user, mode 700 |

---

## 7. Frontend problems (from M1)

| Symptom | Likely cause | Fix |
|---|---|---|
| 401 every request | Expired/missing token, clock skew | Re-login; check expiration, NTP on Master |
| CORS error in dev | `CORS_ALLOWED_ORIGINS` missing dev origin | Add `http://localhost:5173` |
| Blank page after build | Wrong base path / asset issue | Check Nginx `root` → `frontend/dist`; browser console |
| API calls go to wrong host | `VITE_API_BASE_URL` not set/incorrect | Set in `frontend/.env.local` for dev; same-origin `/api/v1` in prod |

---

## 8. Nginx / TLS problems (from M7)

| Symptom | Likely cause | Fix |
|---|---|---|
| 502 Bad Gateway | gunicorn not running / wrong socket path | `systemctl status alam-api`; check Nginx `proxy_pass` |
| 413 Request Entity Too Large | Upload/body size limit | Adjust `client_max_body_size` (credential payloads are small; keep sane limit) |
| Mixed content / HTTPS redirect loop | Proxy headers not set | `proxy_set_header X-Forwarded-Proto https;` and `SECURE_PROXY_SSL_HEADER` in Django settings |
| Certbot/ACME failure | Port 80 blocked / DNS not pointing | Check DNS A record, port 80 reachability |

---

## 9. Skill / documentation tooling

| Symptom | Fix |
|---|---|
| OpenCode skill not loaded | Confirm `.opencode/skills/<name>/SKILL.md`; `name` matches directory; frontmatter has `description`; restart OpenCode |
| Broken documentation link | Run the link check in `PROJECT_COMPLETION_REPORT.md` §Validation; fix relative path |
| Mermaid not rendering | Validate fences with `mermaid` language tag and balanced brackets |

---

## 10. Where to get help

- Open an issue at https://github.com/aribasoft/ALAM/issues with: layer, exact error, `request_id` (if API), job id (if job-related), relevant log excerpt **with secrets removed**.
- For security vulnerabilities, do **not** open a public issue — see `SECURITY_ARCHITECTURE.md` §11 and the planned `SECURITY.md`.
