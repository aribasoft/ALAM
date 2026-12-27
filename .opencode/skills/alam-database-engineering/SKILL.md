---
name: alam-database-engineering
description: >
  PostgreSQL data modeling guidance for ALAM. Use when designing or changing
  models, migrations, constraints, indexes, queries, transactions, or data
  retention; when working on tables such as USER, NODE, SSH_CREDENTIAL,
  PLAYBOOK, EXECUTION_JOB, JOB_TARGET, JOB_LOG, AUDIT_EVENT, NODE_SNAPSHOT,
  NODE_GROUP, JOB_APPROVAL; or when investigating N+1 queries and pagination.
---

# ALAM Database Engineering

## Purpose
Keep ALAM's PostgreSQL schema and access patterns consistent with `docs/DATABASE_DESIGN.md`: safe encrypted credential storage, durable job state machine, append-only audit, and performant list queries.

## When to use this skill
- Creating or altering Django models and migrations.
- Adding constraints/indexes or fixing slow/N+1 queries.
- Designing transaction boundaries and atomic job claiming.
- Writing raw SQL (only when justified and parameterized).
- Planning backup, retention, or data cleanup at the schema level.

## Responsibilities
- Follow the documented entities and relationships (`DATABASE_DESIGN.md`): USER, ROLE, NODE_GROUP, NODE, SSH_CREDENTIAL, PLAYBOOK, EXECUTION_JOB, JOB_TARGET, JOB_LOG, JOB_APPROVAL (M6), NODE_SNAPSHOT, AUDIT_EVENT.
- Enforce invariants at DB level where feasible: unique hostname/name where required, FK `on_delete` chosen deliberately, status `CheckConstraint`, `UNIQUE(job, node)` for targets, append-only audit guard (no ORM update/delete paths; consider privileges).
- Credentials: store ciphertext + metadata (algo/key version, nonce) only; never plaintext; never decrypted in query results exposed to serializers.
- Transactions: atomic jobs claim via conditional UPDATE; state transitions only from allowed previous states; use `select_for_update` when needed.
- Indexes for real queries: FK columns, status+created_at on jobs, node status, audit (timestamp, actor, action), job log (job, seq).
- Migrations: expand/contract safe; no data loss without backup; review generated SQL; data migrations separate where possible.

## Required knowledge
- PostgreSQL 16: constraints, partial/unique indexes, `EXPLAIN ANALYZE`, transactions/isolation, `jsonb`, `SELECT ... FOR UPDATE SKIP LOCKED`, `timestamptz`.
- Django ORM: `ForeignKey`/`OneToOne`/`ManyToMany`, `related_name`, `UniqueConstraint`, `CheckConstraint`, `Index`, `Q`, `select_related`/`prefetch_related`, `F()` expressions, `transaction.atomic`, `on_commit`, migrations.
- Encryption basics: AES-GCM envelope, nonce management, key versioning.
- Docs: `DATABASE_DESIGN.md`, `ANSIBLE_AUTOMATION.md` (job/log models), `BACKUP_AND_RECOVERY.md`, `SECURITY_ARCHITECTURE.md`.

## Development workflow
1. Read `DATABASE_DESIGN.md` for the entity and planned fields; update the doc if the design changes (mark design change in PR).
2. Write the model with explicit constraints, ordering, indexes, and safe `on_delete`.
3. Generate migration; inspect SQL (`sqlmigrate`); run `makemigrations --check --dry-run` in CI.
4. Add tests for constraints (DB-level) and service-level state transitions.
5. If query-heavy: write/verify a query-count test or `EXPLAIN`; add missing index only with evidence.
6. Update docs status; never apply destructive migration to production without backup & plan (`RELEASE_AND_DEPLOYMENT.md`).

## Coding standards
- UUID primary keys for domain tables (see `DATABASE_DESIGN.md`); explicit `db_table` if documented; timezone-aware timestamps (`created_at`, `updated_at` auto).
- Nullable fields explicit; default enum/status values explicit; status values centralized constants (shared with services).
- JSONB only for schemaless metadata (e.g., playbook params, audit metadata, host facts summary); keep core fields typed.
- `on_delete`: `PROTECT` for referenced credentials/nodes where deletion would corrupt history; `CASCADE` for owned children (JobLog, JobTarget); `SET_NULL` for optional references (playbook reference if history must survive deletion — document choice).
- Audit rows created via service only; no bulk update/delete.
- Avoid storing secrets in audit metadata or job params; redact before persisting.
- Raw SQL: parameterized only, justified in comment/PR, tested.
- Keep migrations one logical concern; name descriptively.

## Security requirements
- SSH credential material encrypted with AES-GCM using `ALAM_MASTER_KEY`; store nonce/key version alongside ciphertext; wrong key fails closed (test).
- Never log or serialize decrypted credentials; DB privileges least-privilege app role; DB not network-exposed.
- Backups include schema + data and are encrypted/controlled; master key backed up separately (`BACKUP_AND_RECOVERY.md`).
- Retention: audit according to `ALAM_AUDIT_RETENTION_DAYS` via controlled documented purge; job logs subject to size retention policy.
- SQL injection prevention: ORM or parameterized queries; reject unsafe ordering/filter inputs (SEC-T14).
- Row-level protections via permissions/service layer; no unrestricted admin SQL path in API.

## Testing requirements
- Constraint tests: duplicate target per job rejected; status outside enum rejected (or DB check); last-admin guard at service level.
- Encryption roundtrip + wrong-key failure tests.
- State machine/concurrency tests: two workers cannot claim same job; stale-job reconciler marks failed.
- Query tests: list endpoints have bounded query counts (no N+1 for job targets/playbook/node), pagination stable.
- Migration check in CI; rollback of latest migration verified in dev at least.

## Common mistakes
- Storing private keys plaintext or in job params/logs.
- Deleting nodes/credentials and cascading away job history unexpectedly.
- Allowing arbitrary state changes (`job.status = ...`) without transitions/atomic update.
- Missing indexes then loading 100-job pages with N+1 queries.
- Adding `fields='__all__'` or generic JSON for core fields to avoid migrations.
- Big-bang destructive migrations without backup/rollback plan.
- Using audit table as mutable log (update/delete allowed).
- Assuming tables exist — the repo is docs-only until M1/M2/M3/M4 land; check before writing migrations.
- Treating `idea.md`/`README.md` as schema source instead of `DATABASE_DESIGN.md`.

## Project-specific instructions
- Table naming and fields per `docs/DATABASE_DESIGN.md` (Mermaid ER diagram + table notes).
- Jobs: `EXECUTION_JOB` with state `pending_approval|queued|running|cancelling|succeeded|failed|cancelled`, per-target rows in `JOB_TARGET`, ordered log segments in `JOB_LOG` (redacted, capped).
- `SSH_CREDENTIAL` stores encrypted secret + host-key fingerprint verification data; treat as sensitive.
- Audit events: actor, action, target type/id, metadata (no secrets), IP, timestamp.
- Never create schema before `AUTH_USER_MODEL` is set (M1-T04).
