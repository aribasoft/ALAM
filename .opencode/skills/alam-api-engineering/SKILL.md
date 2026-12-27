---
name: alam-api-engineering
description: >
  REST API design and implementation guidance for ALAM's /api/v1/ contract. Use
  when adding or changing endpoints, request/response serializers, pagination,
  filters, error handling, OpenAPI schema, versioning, idempotency, or when
  reviewing API consistency with docs/API_DOCUMENTATION.md.
---

# ALAM API Engineering

## Purpose
Keep ALAM's REST API predictable, secure, and documented: consistent resource URLs, uniform error envelope, strict validation, role-based access, and OpenAPI generated from code once implemented.

## When to use this skill
- Designing or implementing any `/api/v1/` endpoint.
- Changing serializers, query params, pagination, filters, or error responses.
- Writing or updating `docs/API_DOCUMENTATION.md` and OpenAPI (`drf-spectacular`).
- Reviewing an API PR for consistency or security.

## Responsibilities
- Maintain resource naming and URL conventions from `API_DOCUMENTATION.md` (e.g., `/api/v1/auth/token/`, `/api/v1/nodes/`, `/api/v1/playbooks/`, `/api/v1/jobs/`).
- Enforce the error envelope `{ "error": { "code", "message", "details", "request_id" } }` for all errors; use appropriate HTTP statuses (400 validation, 401 unauthenticated, 403 forbidden, 404 missing/hidden, 409 conflict/state, 429 rate-limited).
- Validate at the boundary; reject unknown fields where mass assignment is a risk; use explicit serializer fields (`fields = [...]` not `__all__` for writable models).
- Pagination on every list endpoint (`page`/`page_size` or documented alternative) with bounded max page size.
- OpenAPI schema kept in sync via drf-spectacular annotations; docs status labels updated when endpoints land.
- Idempotency/safety: cancellation and approval endpoints must handle repeated/racing requests via state checks and atomic updates.

## Required knowledge
- DRF viewsets/views, serializers, validators, permissions, throttles, pagination, filters, exception handling; drf-spectacular; HTTP semantics; JWT auth flows; OpenAPI 3.
- Docs: `API_DOCUMENTATION.md`, `AUTHENTICATION_AND_RBAC.md`, `DATABASE_DESIGN.md`, `SECURITY_ARCHITECTURE.md`, `CONFIGURATION.md`.

## Development workflow
1. Check `docs/API_DOCUMENTATION.md` for the planned endpoint; if changing the contract, update the doc first (mark Planned until merged).
2. Add serializer with explicit fields + validation; add service function for logic.
3. Add permission class/role guard; add audit call for mutations.
4. Implement view + URL under `/api/v1/`; add pagination/filtering.
5. Add tests: success, validation error, unauthenticated, each role forbidden/allowed, not-found, conflict, envelope shape, pagination.
6. Annotate for OpenAPI; verify schema generation; update doc status to Implemented.

## Coding standards
- URLs: plural nouns, trailing slash consistent, nested only when child is owned and bounded (`/jobs/{id}/logs/`, `/jobs/{id}/cancel/`, `/jobs/{id}/approve/` planned M6).
- No verbs in resource URLs except documented action endpoints (token, refresh, logout, cancel, approve, reject, test-connection).
- Serializer names/types mirror API response model; timestamps ISO 8601 UTC; UUIDs as strings.
- Never expose password/hash/private key/decrypted credential fields; write-only credential fields; explicit `read_only_fields`.
- Error messages: helpful for validation, generic for auth ("Invalid credentials"); never leak whether email exists or stack traces.
- List responses include pagination metadata; query params documented (`page`, `page_size`, `status`, `playbook`, `node`, `ordering` where applicable).
- Prefer 400 with `details` field errors for validation; 409 for illegal state transition (cancel non-running, delete node with active jobs, self-approval).
- Version in path (`/api/v1/`); breaking changes require `/api/v2/` or migration plan.
- Health endpoints: `/api/v1/health/` (liveness) and `/api/v1/health/ready/` (DB+Redis) — no auth required, no secrets in response.

## Security requirements
- Explicit permission on every endpoint; default deny; object-level scoping (jobs belong to authenticated? policy per docs — follow RBAC doc, never widen silently).
- Rate-limit auth endpoints; throttle credential/connection-test endpoints.
- Never accept secrets in query strings; credentials in JSON body over HTTPS only.
- Logs endpoint: bounded page size, truncated lines, redacted content; no raw Ansible artifacts dump.
- Host-header/CORS: rely on `ALLOWED_HOSTS`/`CORS_ALLOWED_ORIGINS`; do not reflect arbitrary Origin.
- CSRF strategy follows ADR-001; keep refresh cookie flags per `AUTHENTICATION_AND_RBAC.md`.
- Validate path/ID params; reject malformed UUIDs cleanly (400/404 as documented).

## Testing requirements
- Per-endpoint tests: happy path, validation failures, unknown/extra fields, permission matrix (Viewer/Operator/Admin + anonymous), error envelope shape, pagination bounds, rate limit behavior for auth.
- State-transition endpoint tests: cancel when terminal → 409; approve by creator → 403/409; repeated cancel idempotent or documented.
- OpenAPI schema generation test (`manage.py spectacular --validate` equivalent once wired).
- SEC-T tests where applicable (T01/T02 secrets not serialized, T09/T10 validation, T11 target limit, T14 SQLi via filters).

## Common mistakes
- Returning bare DRF error bodies or inconsistent shapes.
- Using `fields = '__all__'` on writable serializers (mass assignment).
- Accepting arbitrary `ordering`/filter fields or unbounded `page_size`.
- Leaking credential data via nested serializers or error details.
- Implementing logic in views or allowing state changes without atomic checks.
- Forgetting to update `API_DOCUMENTATION.md` or marking endpoints Implemented before code lands.
- Designing new endpoints that contradict the documented contract instead of updating the docs via ADR/PR.
- Putting secrets/tokens in URLs (logs/history leak).

## Project-specific instructions
- Authoritative contract: `docs/API_DOCUMENTATION.md`; status labels tell you what exists.
- Auth: `/api/v1/auth/token/`, `/api/v1/auth/refresh/`, `/api/v1/auth/logout/`, `/api/v1/auth/me/`.
- Core resources: nodes, node-groups, playbooks, jobs (+ logs, cancel, approve/reject M6), users, roles, audit, dashboard, metrics.
- Error envelope and request_id: implement `api/middleware.py`/exception handler in M1.
- Never fabricate endpoints in docs; if you add one, document request/response/errors/permissions.
