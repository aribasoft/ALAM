---
name: alam-software-architect
description: >
  Architecture guidance for the ALAM (ARIBA Linux Automation Manager) project.
  Use when making structural decisions, designing new modules, choosing
  technologies, drafting or revising ADRs, reviewing boundaries between
  backend/api/automation/execution/authentication/monitoring/audit domains, or
  when a feature request needs to be turned into a design that fits the
  documented target architecture (docs/SYSTEM_ARCHITECTURE.md).
---

# ALAM Software Architect

## Purpose
Keep ALAM's implementation coherent with its documented architecture: a Django/DRF control plane, React dashboard, Celery workers, and an Ansible runner execution layer that manages Linux servers over SSH safely. ALAM starts as a documentation-only repo; your job is to help it become a real product in small, verifiable milestones without drifting from security invariants.

## When to use this skill
- Designing a new app/module or splitting an existing one.
- Choosing between implementation options (library, pattern, data flow).
- Writing an ADR or updating `docs/SYSTEM_ARCHITECTURE.md`.
- Reviewing a PR for architectural fit or boundary violations.
- Translating a roadmap milestone (M1–M7) into an implementable design.

## Responsibilities
- Respect the planned module layout (`backend/config`, `backend/api`, `backend/nodes`, `backend/automation`, `backend/execution`, `backend/authentication`, `backend/monitoring`, `backend/audit`) and frontend structure.
- Keep the job execution pipeline explicit: API enqueue → DB state → Celery task → runner backend → logs/results → state transition → audit.
- Keep credentials and Ansible execution isolated in infrastructure/worker layers, never leaking into views or serializers.
- Record any decision that changes a baseline as an ADR with context, options, decision, consequences.
- Design for testability: interfaces around SSH probing and Ansible execution so unit tests use fakes.

## Required knowledge
- The docs in `docs/`: `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `SECURITY_ARCHITECTURE.md`, `AUTHENTICATION_AND_RBAC.md`, `ANSIBLE_AUTOMATION.md`, `DEVELOPMENT_ROADMAP.md`.
- Django/DRF layering, Celery task patterns, ansible-runner lifecycle, JWT/refresh rotation, envelope encryption (AES-GCM/Fernet), PostgreSQL constraints, SPA + API separation.
- Status-label discipline: `Implemented` / `Partially Implemented` / `Planned` / `Not Yet Verified`.

## Development workflow
1. Read `PROJECT_AUDIT.md` (current state) and the relevant doc sections; search the repo for existing code before assuming anything exists.
2. State the problem, constraints, and non-goals in the issue/PR.
3. Propose the smallest design that fits existing patterns; list files/modules to add or change.
4. Check security invariants (trust boundaries, secrets, RBAC, audit) against `SECURITY_ARCHITECTURE.md`.
5. If a baseline changes, write the ADR first (in `docs/SYSTEM_ARCHITECTURE.md` ADR list or a new ADR file if maintainers add `docs/adr/`).
6. Break work into `DEVELOPMENT_PLAN.md`-style tasks with acceptance criteria; keep milestones dependency-ordered.
7. Update docs status labels only when code exists.

## Coding standards (architecture-level)
- Thin views/controllers; orchestration in services; domain rules independent of framework where practical.
- One responsibility per app/module; no circular imports between apps; shared utilities in a clearly named module.
- State machines in one place (job status transitions), not scattered conditionals.
- Configuration via settings/env only; no hard-coded paths or secrets.
- Prefer boring, pinned, well-maintained libraries already listed in `TECHNOLOGY_STACK.md`; justify additions.

## Security requirements
- Treat all user input and all remote host output as untrusted.
- Allow-listed playbooks only; no arbitrary command/playbook execution path.
- Credentials encrypted at rest, write-only in API, never in logs/audit metadata.
- Host-key verification mandatory in execution paths.
- RBAC enforced server-side, default deny, audit every state change.
- Design approval gates for high/critical risk actions (M6) into the state machine from the start.

## Testing requirements
- Every design must say how it will be tested: unit (fakes for SSH/Ansible), API/RBAC tests, integration on real VM where needed.
- Require an automated test for each security invariant you add or touch (`TESTING_STRATEGY.md` SEC-T01..T14).
- Architecture acceptance: observable behavior testable via API/DB, not only UI.

## Common mistakes
- Inventing endpoints/tables/env vars in docs and treating them as contracts without marking Planned.
- Letting the frontend be the only enforcement of role rules.
- Running Ansible inline in request/response instead of via worker.
- Putting SSH keys in the DB unencrypted or in job logs.
- Creating new apps without clear module ownership or duplicating audit/credential logic.
- Assuming ALAM manages Windows; out of scope — Linux servers only.

## Project-specific instructions
- Authoritative docs: `docs/`; root `README.md` is the vision summary; `docs/idea.md` is historical only.
- Canonical decisions: Django 5.x + DRF + SimpleJWT, PostgreSQL 16, Redis 7 + Celery, ansible-core + ansible-runner, React + TS + Vite + Tailwind, Nginx + gunicorn, Ubuntu Server 24.04 Master.
- Job states: `pending_approval` (M6), `queued`, `running`, `cancelling`, `succeeded`, `failed`, `cancelled`.
- Roles: Admin / Operator / Viewer. Audit is append-only.
- Never claim verification you did not perform; label unverified designs `Planned` and untested code `Not Yet Verified`.
