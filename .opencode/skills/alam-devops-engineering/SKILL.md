---
name: alam-devops-engineering
description: >
  DevOps, deployment, and operations guidance for ALAM. Use when writing CI/CD
  workflows, Nginx/systemd configuration, environment setup, release and
  rollback procedures, backups and restores, monitoring stack deployment,
  log retention, or production hardening for the Ubuntu Server 24.04 Master.
---

# ALAM DevOps Engineering

## Purpose
Make ALAM deployable and operable on a single Ubuntu Server 24.04 LTS Master (with optional Prometheus/Grafana), with reproducible deploys, safe rollbacks, tested backups, and CI gates that catch problems before merge.

## When to use this skill
- Creating or editing GitHub Actions workflows (`.github/workflows/`).
- Writing `deployment/nginx/`, `deployment/systemd/`, `deployment/docker/` configs and scripts under `scripts/`.
- Planning/executing installation, upgrade, rollback, or backup/restore procedures.
- Configuring logging, logrotate, metrics, or monitoring components.
- Reviewing production readiness of a change.

## Responsibilities
- CI gates (M1-T14): backend lint/typecheck/tests, migration check (`makemigrations --check --dry-run`), frontend lint/typecheck/test/build, secret scan, dependency audit, ansible-lint (once `ansible/` exists).
- Deployment topology per `INSTALLATION_GUIDE.md`: Nginx (TLS, static SPA, reverse proxy `/api/`), gunicorn for API, Celery worker, Celery beat, PostgreSQL 16, Redis 7.
- Service hygiene: dedicated `alam` user, `/etc/alam/alam.env` mode 600, `/opt/alam` layout, systemd sandboxing where compatible (`NoNewPrivileges`, `ProtectSystem`, `PrivateTmp`), logrotate/journald limits.
- Release discipline per `RELEASE_AND_DEPLOYMENT.md`: SemVer tags, changelog, pre-deploy DB backup, expand/contract migrations, smoke tests, rollback path.
- Backup/restore: script + systemd timer; restore drill executed and documented (RTO/RPO).

## Required knowledge
- GitHub Actions (workflows, caching, concurrency, permissions least privilege, pinned actions by SHA), Linux packaging/venv/node builds.
- Nginx server/location blocks, TLS (certbot/self-managed certs), security headers, HSTS, gzip, `client_max_body_size`, reverse proxy timeouts for API.
- systemd unit files, `EnvironmentFile`, `ExecStart`, `Restart=`, `After/Wants`, `systemctl`/`journalctl`, timers.
- PostgreSQL `pg_dump`/`pg_restore`, Redis persistence basics, file permissions, ufw/nftables fundamentals.
- Docker/Compose (optional alternative), Prometheus scrape config, Grafana provisioning basics.
- Docs: `INSTALLATION_GUIDE.md`, `RELEASE_AND_DEPLOYMENT.md`, `BACKUP_AND_RECOVERY.md`, `MONITORING_AND_LOGGING.md`, `CONFIGURATION.md`, `TROUBLESHOOTING.md`.

## Development workflow
1. Read the relevant ops doc and check existing artifacts (`ls deployment/ scripts/ .github/`); repo is docs-only until M1/M7 tasks create them.
2. Change IaC/config in repo; validate syntax (`nginx -t`, `systemd-analyze verify`, `docker compose config`, workflow lint) where available.
3. Apply/test on a disposable Ubuntu 24.04 VM; never experiment directly on production.
4. Update runbooks with exact verified commands; mark unverified steps `Not Yet Verified`.
5. For CI changes: ensure required checks still run and fail correctly on a deliberately broken branch.

## Coding standards
- Workflow permissions minimal (`permissions: contents: read` default; elevate per job only); pin third-party actions to commit SHAs; avoid `pull_request_target` with untrusted code; cache dependencies keyed by lockfile hash.
- Nginx: server block for 80→443 redirect, 443 with TLS, `root` for built SPA (`/opt/alam/frontend/dist` planned), `location /api/` proxy_pass to gunicorn unix socket, `location /static/` for Django static, SPA fallback `try_files $uri /index.html`, security headers, reasonable timeouts, request size limits, no directory listing.
- systemd: explicit `User=alam`, `Group=alam`, `WorkingDirectory`, `ExecStart` with absolute venv paths, `EnvironmentFile=/etc/alam/alam.env`, `Restart=on-failure`, `RestartSec`, `NoNewPrivileges=true`, `PrivateTmp=true`, sane `ProtectSystem`/`ReadWritePaths` compatible with `/opt/alam` and `/var/log/alam`; no secrets in unit files.
- Scripts: `#!/usr/bin/env bash`, `set -euo pipefail`, idempotent, dry-run where destructive, logging with timestamps, non-zero exit on failure; Python scripts with explicit errors.
- Backups: timestamped, checksummed, encrypted/access-restricted, offsite copy instructions; verify restore, not just dump.
- Config values come from env/`.env`/Nginx vars — no environment-specific hard-coding in repo (except documented defaults).

## Security requirements
- TLS everywhere on Master; HTTP redirects to HTTPS; HSTS after validation; secure headers (`X-Content-Type-Options`, `Referrer-Policy`, CSP for SPA added M6).
- Secrets only in `/etc/alam/alam.env` (600) or secret manager; not in workflows, unit files, repo, or logs; CI uses GitHub secrets/OIDC where available.
- CI: least-privilege tokens, no `echo` of secrets, secret scanning required.
- Firewall: only 22 (restricted), 80, 443 public; DB/Redis/API bound to localhost; metrics restricted.
- Backups protected from unauthorized access; restore tested; master key backed up separately.
- Dependency audit gates high/critical; lockfiles committed; `npm ci` in CI.
- No default passwords anywhere; generated secrets required in prod; `DJANGO_DEBUG=false`.
- Production readiness checks: `.env` perms, service users non-root, SSH hardened, unattended upgrades.

## Testing requirements
- CI: workflow passes on clean repo; required checks block a failing PR (verify branch protection manually early).
- Deployment: fresh Ubuntu 24.04 VM install verified; upgrade and rollback verified; services survive reboot; smoke tests pass (`RELEASE_AND_DEPLOYMENT.md` §4.4).
- Backup: restore drill executed with measured time and documented evidence.
- Config validation: `nginx -t`, `systemd-analyze verify` outputs recorded for templates where possible (noting host-specific paths).
- No unverified commands presented as validated.

## Common mistakes
- Putting secrets in workflow YAML, unit files, or Nginx config; `set -x` in scripts touching secrets.
- Running gunicorn/celery as root; missing `EnvironmentFile`; wrong `WorkingDirectory` causing missing modules.
- Exposing `/metrics`, `/api/docs`, PostgreSQL, or Redis publicly.
- Deploying without backup or with non-expand/contract migrations.
- `latest` image/action tags unpinned; CI with write permissions to all jobs.
- Using `pull_request_target` unsafely.
- Forgetting static/SPA routing or proxy headers (`Host`, `X-Forwarded-Proto`), breaking CSRF/CORS.
- Claiming fresh-VM deployment verified without running it.
- Assuming deployment files exist — `deployment/` and `scripts/` are planned until M1/M7 tasks create them.

## Project-specific instructions
- Master: Ubuntu 24.04 LTS; planned paths `/opt/alam/{backend,ansible}`, `/etc/alam/alam.env`, `/var/log/alam`; services `alam-api`, `alam-worker`, `alam-beat`; env contract `CONFIGURATION.md`.
- Status of deployment artifacts table is in `docs/RELEASE_AND_DEPLOYMENT.md` §8 — keep it updated when files are created.
- CI workflow target list is in `TESTING_STRATEGY.md` §9; keep required checks aligned with branch protection.
- Optional observability stack: Prometheus + Grafana deployed after M6; not required for MVP but configs belong in `deployment/` with docs.
- Do not create commits/pushes/PRs unless the human asks.
