# RELEASE AND DEPLOYMENT GUIDE — ALAM

> **Status:** **Planned process.** No release exists; repository has no application code yet. Deployment artifacts (`deployment/nginx/`, `deployment/systemd/`, scripts) will be created in Milestones 1, 6 and 7. This guide defines the process so every release from `v0.1.0` onward is repeatable, reversible, and safe.
> Related: `DEVELOPMENT_ROADMAP.md` M7, `INSTALLATION_GUIDE.md`, `BACKUP_AND_RECOVERY.md`, `SECURITY_CHECKLIST.md`.

---

## 1. Versioning

- **Semantic Versioning** `MAJOR.MINOR.PATCH` with tags `vX.Y.Z` on `main`.
  - MAJOR: incompatible API/schema/config changes requiring manual migration.
  - MINOR: backward-compatible features (new endpoint, new playbook, new milestone).
  - PATCH: backward-compatible fixes/security patches.
- Pre-releases: `v0.1.0-rc.1` (release candidates tested on a fresh VM before final tag).
- `v0.1.0` is the first release after all M1–M7 milestones, when the D-01 first-use flow is complete through the automated installer.
- Before `v1.0.0`, minor versions may contain breaking changes but **must** document them in `CHANGELOG.md` under `### Changed` / `### Removed` with migration notes.
- Every release keeps `CHANGELOG.md` updated (Keep a Changelog format; `CHANGELOG.md` in this repo).

## 2. Environments

| Environment | Purpose | Notes |
|---|---|---|
| Local dev | Feature development | Django runserver + Vite dev server, SQLite optional or local PostgreSQL 16, Redis 7; see `DEVELOPMENT_SETUP.md` |
| Lab / Staging | Playbook and deployment verification | Ubuntu 24.04 + one RHEL-family VM; disposable; no production credentials; `ALAM_ALLOW_HOST_KEY_MISMATCH=false` |
| Production | Real use | Ubuntu Server 24.04 LTS Master, HTTPS only, backups enabled, monitoring (optional Prometheus/Grafana) |

## 3. Release checklist (maintainer)

1. **Freeze:** `main` is green in CI (backend + frontend + ansible-lint once present); no open P0 issues.
2. **Changelog:** move `Unreleased` entries into the new version section with date; list breaking changes and migration steps.
3. **Version bump:** update version in code (`backend` version constant / `package.json` / docs) consistently.
4. **Security sign-off:** `SECURITY_CHECKLIST.md` items for the scope are checked with evidence; dependency audit has no unmitigated high/critical.
5. **Docs sync:** every implemented feature shows `Implemented` status; `Not Yet Verified` items still labeled honestly.
6. **Tag:** annotated tag `vX.Y.Z` on the release commit; push tag; create release notes (GitHub Releases) from changelog.
7. **Deploy to staging/lab:** run section 4 end-to-end on a fresh VM; complete smoke tests (section 6).
8. **Promote:** deploy same tag to production (build once, promote the tagged commit — avoid rebuilding different artifacts).

## 4. Deployment procedure (planned — Ubuntu 24.04 LTS Master)

> Artifacts to be created in M1/M5/M7: `deployment/nginx/alam.conf` (including the terminal WebSocket route), `deployment/systemd/alam-api.service`, `alam-terminal.service`, `alam-worker.service`, `alam-beat.service`, and the installer-generated `run.sh`/release scripts. Until then this describes the intended approach only.

### 4.1 First-time server preparation (once)
1. Provision Ubuntu Server 24.04 LTS; harden per `LINUX_SERVER_MANAGEMENT.md` baseline (SSH keys, non-root sudo user, firewall, updates).
2. Install system packages: Nginx, PostgreSQL 16, Redis 7, Python 3.12+, Node LTS (build agent or build on CI and ship `dist/`), `git`.
3. Create service user `alam` (no login shell), directories `/opt/alam/backend`, `/opt/alam/ansible`, `/etc/alam`, `/var/log/alam` with correct ownership; backed-up persistent dirs (DB, playbooks).
4. Provision PostgreSQL database + least-privilege role; Redis bound to loopback; create `/etc/alam` (`0750`, `root:alam`) and `/etc/alam/alam.env` (`0640`, `root:alam`) from `.env.example` with generated `POSTGRES_*` and other secrets (`ALAM_MASTER_KEY` generated and stored in the backup secret store too — **losing it makes stored SSH credentials undecryptable**). The one-time initial admin password is never written to this file. The supported path for a new deployment is `sudo ./run.sh`, which provisions all of this idempotently; the manual steps are the reference for what it performs.
5. Install Nginx site config with TLS certificate; install systemd units; `systemctl daemon-reload`.

### 4.2 Deploying a release tag
```bash
# Example intended flow on the Master host — exact commands will be validated in M7
sudo -u alam git -C /opt/alam/backend fetch --tags
sudo -u alam git -C /opt/alam/backend checkout vX.Y.Z
# backend
sudo -u alam /opt/alam/backend/.venv/bin/pip install -r requirements.txt
sudo -u alam /opt/alam/backend/.venv/bin/python manage.py migrate --noinput
sudo -u alam /opt/alam/backend/.venv/bin/python manage.py collectstatic --noinput
sudo -u alam /opt/alam/backend/.venv/bin/python manage.py sync_playbooks
# frontend (build artifact from CI or build on host)
# sudo -u alam npm --prefix /opt/alam/frontend ci && sudo -u alam npm --prefix /opt/alam/frontend run build
# restart services
sudo systemctl restart alam-api alam-terminal alam-worker alam-beat
```
> These commands are **not yet verified**; `DEVELOPMENT_ROADMAP.md` M7-T03 requires validating and correcting them on a fresh VM before marking Implemented.

### 4.3 Migration safety rules
- Back up PostgreSQL **before** every deploy that includes migrations (`BACKUP_AND_RECOVERY.md`).
- Migrations must be backward-compatible for rolling windows (expand/contract): add columns nullable/default first, deploy code, remove old fields in a later release.
- Never run destructive migrations without a tested restore point.
- Run `migrate --plan` in staging first; check for unexpected app removals/renames.

### 4.4 Post-deploy smoke tests
- [ ] `/api/v1/health/` 200 and `/api/v1/health/ready/` 200 over HTTPS.
- [ ] Login works; refresh and logout work; audit entry written.
- [ ] Dashboard loads; existing nodes show status.
- [ ] A read-only playbook (`system_info.yml`) succeeds on one lab node.
- [ ] `alam-terminal` health is ready; an authorized user can open and close a terminal WebSocket session to a verified lab node, and an unauthenticated/invalid ticket is rejected.
- [ ] Worker and beat heartbeats visible / logs clean of errors.
- [ ] `alam-worker` consumed the task (queue not backing up).
- [ ] Scheduled health checks running (after M6).
- [ ] Backup timer active (after M7).

## 5. Rollback

- **Code rollback:** check out previous tag `vX.Y.(Z-1)`, reinstall dependencies if changed, restart services. Keep the previous release tag checked out (do not delete it).
- **Database rollback:** restore the pre-deploy backup only if a migration is proven incompatible and forward-fix is impossible; document data loss window. Prefer forward-fix migration with a patch release.
- **Playbook rollback:** playbooks are part of the repo/tag; disabling a bad playbook in UI takes effect immediately (catalog sync preserves enable state).
- **Master key:** never roll back `ALAM_MASTER_KEY` independently of DB restore unless credentials are re-encrypted with the rotation command (M3-T03).

## 6. Changelog and communication

- Publish release notes (GitHub Releases): features, fixes, breaking changes, upgrade steps, security advisories (with CVE references only if applicable and coordinated).
- Record notable operational changes in `CHANGELOG.md` `### Changed` even for docs/CI.
- Maintainers notify operators of breaking changes at least one release ahead in the changelog.

## 7. Hotfix process

1. Branch `fix/hotfix-<short-description>` from the release tag (or `main` if deploying from `main`), minimal targeted change + regression test.
2. Patch bump `PATCH`, changelog entry, security checklist for the touched area.
3. Review + CI; tag `vX.Y.(Z+1)`; deploy via section 4.2.
4. For security hotfixes: coordinate private disclosure per `CONTRIBUTION_GUIDE.md` section 5, publish advisory after fixed release.

## 8. Current status of deployment artifacts

| Artifact | Planned path | Status | Milestone |
|---|---|---|---|
| Nginx site template | `deployment/nginx/alam.conf` | Planned | M1 initial, M6 headers, M7 final |
| systemd API unit | `deployment/systemd/alam-api.service` | Planned | M7-T02 |
| systemd worker/beat units | `deployment/systemd/alam-worker.service`, `alam-beat.service` | Planned | M7-T02 |
| Backup script + timer | `scripts/backup.sh`, `deployment/systemd/alam-backup.*` | Planned | M7-T04 |
| Docker Compose (optional) | `deployment/docker/compose.yml` | Planned (P2) | M7-T07 |
| CI release/version workflow | `.github/workflows/` | Planned | M1-T14 initial |
