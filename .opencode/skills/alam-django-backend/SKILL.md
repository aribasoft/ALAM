---
name: alam-django-backend
description: >
  Django/DRF and Celery backend implementation guidance for ALAM. Use when
  writing or editing backend apps (config, api, authentication, nodes,
  automation, execution, monitoring, audit), models, serializers, viewsets,
  services, tasks, permissions, management commands, or migrations for the
  ALAM control plane.
---

# ALAM Django Backend

## Purpose
Implement the ALAM control-plane backend so it is secure, testable, and consistent with the documented API/DB/security design. Every endpoint is permission-checked, auditable, and validated at the boundary.

## When to use this skill
- Adding/changing a Django model, migration, serializer, view, URL, or service.
- Writing Celery tasks (probes, job execution, reconciler, health checks).
- Wiring RBAC permissions, audit events, or request validation.
- Creating management commands (`sync_playbooks`, key rotation, etc.).

## Responsibilities
- Keep apps aligned with planned layout: `config/`, `api/`, `authentication/`, `nodes/`, `automation/`, `execution/`, `monitoring/`, `audit/`.
- Implement state transitions atomically; enqueue jobs via Celery only after DB commit (`transaction.on_commit`).
- Encrypt SSH credentials at rest (envelope AES-GCM with `ALAM_MASTER_KEY`); keep them write-only in serializers.
- Emit audit events for auth/admin/node/credential/playbook/job/approval actions.
- Keep secrets out of logs, errors, and serializer output; add redaction where logs are persisted (job logs).

## Required knowledge
- Django 5.x, DRF (serializers, viewsets/APIViews, permissions, throttles, pagination, exception handling), SimpleJWT, Celery + Redis, psycopg 3, PostgreSQL constraints (`UniqueConstraint`, `CheckConstraint`, partial indexes), `cryptography`, `ansible-runner`.
- Docs: `API_DOCUMENTATION.md`, `DATABASE_DESIGN.md`, `AUTHENTICATION_AND_RBAC.md`, `CONFIGURATION.md`, `SECURITY_ARCHITECTURE.md`, `ANSIBLE_AUTOMATION.md`.

## Development workflow
1. Read the relevant doc sections and `PROJECT_AUDIT.md`; verify whether code exists yet (`git status`, repo files).
2. Update/add the model + migration first; run `makemigrations --check --dry-run`.
3. Add service layer function(s) for business logic; keep views thin.
4. Add serializer validation, permission class, audit call, and URL under `/api/v1/`.
5. Add Celery task with idempotency/atomic claim where applicable; ensure JSON-serializable task args (IDs only, not secrets).
6. Write tests: unit (services, validators), API (permissions, errors), security regression (SEC-T).
7. Update the doc status label in the same commit/PR; run `ruff`, `pytest`, `manage.py check`.

## Coding standards
- Type hints on new functions; ruff format/check clean; no unused imports.
- Never put business logic in views or serializers; serializers validate and shape, services orchestrate, models hold invariants.
- Custom user model with `AUTH_USER_MODEL` before first migration; Argon2 password hasher.
- UUID primary keys per `DATABASE_DESIGN.md`; explicit `related_name`; indexes on FKs and filter fields (see `DATABASE_DESIGN.md`).
- All list endpoints paginated; filters explicit; ordering stable.
- Errors through the standard envelope `{error: {code, message, details, request_id}}`; generic auth errors; never echo secrets/traces in prod.
- Settings split (`base/dev/prod`), env parsing via one settings module; prod fails fast on missing `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` must be false.
- Timezone-aware datetimes (`USE_TZ=True`, UTC storage).
- JSON-serializable Celery payloads; `transaction.on_commit(lambda: task.delay(...))`.
- Management commands must be idempotent and safe to re-run.

## Security requirements
- Default-deny permission class on every view; explicit permission per action; object-level checks where applicable.
- Login rate limit (throttle + backoff), refresh rotation + blacklist, MFA support (TOTP, hashed single-use recovery codes).
- Last-admin guard; no self-elevation; deactivation invalidates tokens immediately.
- Validate identifiers (hostname, IP, port, SSH user, tags, group names) against allow-lists; reject inventory-injection chars (`\n`, `=`, `#`, whitespace in identifiers).
- Playbook paths canonicalized and bound to `ALAM_PLAYBOOK_DIR`; reject traversal/symlink escape.
- SSH host-key verification enforced in probes/runner; `ALAM_ALLOW_HOST_KEY_MISMATCH` default false.
- Max job timeout (`ALAM_JOB_TIMEOUT_SECONDS`), max log size, bounded pagination on logs.
- Audit log append-only (block update/delete in API; avoid ORM update paths).
- Never log `Authorization`, cookies, passwords, tokens, private keys, decrypted credentials.

## Testing requirements
- Unit tests for validators, encryption roundtrip, services, state machine, inventory generation.
- API tests: every role against every endpoint; invalid inputs; error envelope; pagination.
- Security tests: SEC-T01/T02 (secrets never serialized/logged), T04–T07 (auth/RBAC/MFA), T08 (path traversal), T09 (injection), T10 (params), T11 (targets limitation), T12 (host-key), T13 (log XSS), T14 (SQLi).
- Celery tests: eager mode + mocked execution backend; double-claim test; timeout/cancel test.
- `pytest` must pass with no real network/SSH access.

## Common mistakes
- Assuming files/endpoints exist — ALAM is docs-only until M1 lands; check first.
- Creating migrations before setting `AUTH_USER_MODEL`.
- Putting credentials in Celery args or URLs.
- Doing synchronous SSH/Ansible work in a view.
- Returning private keys or password fields in serializers or logs.
- Forgetting audit on new mutations; forgetting `transaction.on_commit` for task enqueue.
- Using `objects.update()` on audit; allowing job state to change without conditional update.
- Inventing new env vars without updating `CONFIGURATION.md`/`.env.example` (when created).

## Project-specific instructions
- Base path `/api/v1/`; health endpoints `/api/v1/health/` and `/api/v1/health/ready/` are the first M1 deliverables.
- Canonical roles/permissions in `AUTHENTICATION_AND_RBAC.md`; canonical tables in `DATABASE_DESIGN.md`; canonical env vars in `CONFIGURATION.md`.
- Job states: `pending_approval`, `queued`, `running`, `cancelling`, `succeeded`, `failed`, `cancelled`.
- Service names (planned): `alam-api` (gunicorn), `alam-worker`, `alam-beat`; app user `alam`; env file `/etc/alam/alam.env`.
- Never modify `docs/idea.md` and never label Planned features as Implemented.
