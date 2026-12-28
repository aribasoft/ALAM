# BACKUP AND RECOVERY — ALAM

> **Status:** Planned / **Not Yet Verified**. No backup script or configuration exists in the repository.
> Scope: Master Node state that ALAM depends on: PostgreSQL database, `ALAM_MASTER_KEY`, environment/secrets, application configuration (Nginx/systemd/env), and the playbook repository. Client node data is **out of scope** (ALAM does not back up managed servers in the MVP; `server_backup.yml` is a playbook for server configuration backups — see §7).

---

## 1. What must be backed up

| Asset | Contains | Criticality | RPO target (proposal) | Where |
|---|---|---|---|---|
| PostgreSQL database `alam` | users, nodes, encrypted credentials, playbooks metadata, jobs, logs, audit | Critical | 24 h (daily) / 1 h (WAL archive optional) | Master Node + offsite copy |
| `ALAM_MASTER_KEY` | key that decrypts SSH credentials and MFA secrets | **Critical** | On change | Secret manager / sealed offline copy — **NOT in the same backup as the DB** |
| `.env` / environment file | Django secret, DB/Redis passwords, JWT key | Critical | On change | Secure secret store |
| `ansible/` playbook directory | registered playbooks (usually also in git) | High | On change | git + Master Node copy |
| Nginx / systemd unit files, `/etc/alam/` config | deployment configuration | Medium | On change | git (`deployment/`) + Master Node backup |
| Prometheus/Grafana config & dashboards (M6+) | monitoring config | Medium | On change | git (`deployment/`) |

> **Rule:** a database dump without `ALAM_MASTER_KEY` cannot decrypt stored SSH private keys. Backups of the DB and the key must be stored separately (different location/credentials) so compromise of one does not expose both, while both must be restorable together.

---

## 2. Backup schedule (proposal)

| Frequency | What | Method |
|---|---|---|
| Daily (e.g., 02:00 UTC) | `pg_dump` custom format of `alam` database | `pg_dump -Fc -U alam -h 127.0.0.1 alam > alam_YYYYMMDD.dump` |
| Weekly | Copy of `/etc/alam/`, Nginx sites, systemd units, playbook dir | tar/rsync |
| On change | `ALAM_MASTER_KEY` and `.env` update → sealed secure backup | Secret manager / password manager |
| Optional | WAL archiving / PITR (PostgreSQL) | Only if RPO < 24 h becomes a requirement |
| Retention | Daily: 14 days; weekly: 8 weeks; monthly: 6–12 months | Offsite copy required (different host/provider) |

**Encryption:** backups contain encrypted credentials already, but still contain PII/audit data and password hashes — encrypt backups at rest (`age`/GPG) and restrict access.

> **Not Yet Verified:** the exact commands and paths above assume the M1 database name `alam`; adapt after M1. A systemd timer or cron job to run backups is a Milestone 7 deliverable (`scripts/`).

---

## 3. Backup verification

A backup that has never been restored is not a backup.

- **Monthly restore drill** into a disposable VM:
  1. Provision fresh Ubuntu 24.04 VM.
  2. Install the same ALAM release version.
  3. Restore the database dump and place the matching `ALAM_MASTER_KEY`/env.
  4. Run `python manage.py migrate` (should be a no-op or applied), verify login, node list, job history.
  5. Verify at least one stored node credential decrypts (e.g., run a connection test from the restored instance to a lab node).
  6. Record the drill result and time-to-restore (RTO measurement).
- **Automated check:** weekly script that restores the latest dump into a temporary database and runs `pg_restore --list` + a smoke query.

---

## 4. Restore procedure (planned)

### 4.1 Full restore to a new Master Node

```bash
# 1. Provision Ubuntu 24.04 + install ALAM release version (see RELEASE_AND_DEPLOYMENT.md)
# 2. Stop application services
sudo systemctl stop alam-api alam-terminal alam-worker alam-beat 2>/dev/null || true

# 3. Restore the environment file (from secret backup)
sudo install -d -m 750 -o root -g alam /etc/alam
sudo install -m 640 -o root -g alam /secure/alam.env /etc/alam/alam.env

# 4. Create role/db and restore the dump
sudo -u postgres createuser alam
sudo -u postgres createdb -O alam alam
sudo -u postgres pg_restore --clean --if-exists -d alam /backups/alam_YYYYMMDD.dump

# 5. Run migrations if restoring across versions (restore first, then migrate to current):
cd /opt/alam/backend && .venv/bin/python manage.py migrate

# 6. Restore deployment config (/etc/nginx/sites-enabled/alam.conf, systemd units, /opt/alam/ansible/)
# 7. Start services
sudo systemctl start alam-api alam-terminal alam-worker alam-beat
```

> **Status:** Planned / Not Yet Verified. Service names (`alam-api`, `alam-terminal`, `alam-worker`, `alam-beat`), paths (`/opt/alam`), and env file `/etc/alam/alam.env` follow D-06/D-07/D-10 but are not implemented; commands must be validated in a restore drill.

### 4.2 Restore checklist

- [ ] `ALAM_MASTER_KEY` matches the key used to encrypt stored credentials (probe: connection test succeeds).
- [ ] Database schema matches release (migrations applied).
- [ ] Redis started; queued jobs either re-queued by reconciler or documented loss window (jobs in transit during backup may be lost; audit shows their last state).
- [ ] Login works for an Admin; audit log contains pre-restore history.
- [ ] Nginx/TLS works; workers registered (`celery inspect ping`).
- [ ] Stale `running` jobs reconciled by beat.

---

## 5. Disaster scenarios

| Scenario | Recovery strategy |
|---|---|
| Database corruption | Restore latest dump; accept RPO loss; reconcile jobs |
| Master Node disk loss | Full restore to new VM (§4.1) |
| `ALAM_MASTER_KEY` lost | **Unrecoverable SSH keys** → re-enter credentials per node manually; plan key backup |
| `ALAM_MASTER_KEY` leaked | Rotate master key immediately (re-encrypt all credentials via management command, to be built in M3); rotate all client SSH keys; review audit |
| Accidental node/job deletion | Restore from DB backup or rely on audit; nodes can be re-registered |
| Playbook bug damages a client | Restore client from its own backup/snapshot (`server_backup.yml` does configuration backup, not full image) |

---

## 6. Security of backup artifacts

- Encrypt backup files; store offsite copies with restricted access (separate credentials from the Master Node).
- Never print `ALAM_MASTER_KEY` or `.env` contents into logs or chat.
- Backup host/account compromise should not immediately yield live client access: keep `ALAM_MASTER_KEY` in a separate secret store from the DB backups.
- Audit backup runs (`backup.started`, `backup.completed` events planned).

---

## 7. Client node backup scope

- ALAM does **not** back up managed servers in the MVP.
- `server_backup.yml` (planned, `README.md:62`) backs up **server configuration files** on a target (e.g., `/etc` archives, service configs) to a configured `backup_dir` with `retention_days`; it is a playbook feature, not a platform backup mechanism.
- For full server disaster recovery operators must use their own VM snapshot/backup solution.
