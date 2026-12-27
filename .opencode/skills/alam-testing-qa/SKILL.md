---
name: alam-testing-qa
description: >
  Testing and QA guidance for ALAM. Use when writing or reviewing backend
  tests (pytest/pytest-django), frontend tests (Vitest/Testing Library),
  end-to-end tests (Playwright), Ansible lab verification, security
  regression tests, CI test gates, fixtures/fakes, or when defining test
  coverage and acceptance criteria for a milestone.
---

# ALAM Testing & QA

## Purpose
Ensure ALAM's control plane, runner pipeline, and playbooks are verified by automated tests and lab checks before being labeled Implemented. Tests are part of every task's Definition of Done, not an afterthought.

## When to use this skill
- Adding/changing backend, frontend, or playbook code.
- Turning a bug report into a failing test and fixing it.
- Writing acceptance tests for a milestone (`DEVELOPMENT_ROADMAP.md`).
- Reviewing a PR for test quality/coverage.
- Planning lab verification and E2E flows.

## Responsibilities
- Follow the test pyramid in `TESTING_STRATEGY.md`: many unit tests (services, validators, state machine), focused API tests (permissions, validation, envelopes), integration tests (runner with fakes; DB constraints), fewer E2E/lab tests.
- Maintain deterministic tests: no real network/SSH/Ansible execution in unit/API tests; fixed time/fixtures; factories; fakes for `ExecutionBackend` and SSH probe.
- Implement SEC-T01..T14 security tests from `TESTING_STRATEGY.md` as features land.
- Keep CI gates meaningful: tests must fail on regressions; migration check; lint/typecheck; ansible-lint.
- Record lab verification evidence (distro, playbook, first/second run `changed=` counts) for playbooks and deployments.

## Required knowledge
- Backend: pytest, pytest-django, DRF `APIClient`/`APITestCase`, factory_boy/model factories, mocking/time freeze, Celery eager mode, transaction tests, query count assertions (`django_assert_num_queries`).
- Frontend: Vitest, Testing Library, MSW (or fetch mocking), user-event, component + route tests.
- E2E: Playwright (login, node registration, job launch/status, role restrictions).
- Ansible/lab: ansible-lint, syntax check, disposable Ubuntu 24.04 / Rocky 9 VMs, idempotency runs.
- Docs: `TESTING_STRATEGY.md`, `DEVELOPMENT_ROADMAP.md`, `DEVELOPMENT_PLAN.md`, `SECURITY_CHECKLIST.md`.

## Development workflow
1. Read the task's acceptance criteria and the relevant SEC-T tests.
2. For a bug: write a failing test that reproduces the smallest behavior.
3. For a feature: write unit tests for services/validators first, then API tests (roles, errors, limits), then frontend component tests when UI changes.
4. Use fakes/mocks for SSH/Ansible/Redis blackbox; never hit real servers in CI.
5. Add security regression tests for the invariants touched.
6. Run full local suite + lint/type; fix failures; ensure no warnings that indicate flakiness.
7. For playbooks: run lab verification and record evidence in docs.
8. Update test docs/CI config if new command/test category added.

## Coding standards (tests)
- Test names describe behavior: `test_viewer_cannot_create_node`, `test_job_double_claim_rejected`, `test_ssh_key_never_serialized`.
- Arrange-Act-Assert; one behavior per test; no shared mutable state between tests.
- Fixtures minimal and explicit; factories for models; no real secrets — generate ephemeral keys marked test-only.
- Mock at boundaries (execution backend, probe interface, clock), not implementation details.
- Assert on observable behavior (HTTP response, DB state via service, audit row), not private methods.
- Keep tests fast; mark slow/lab/E2E with markers and separate CI jobs.
- Avoid brittle snapshot tests for dynamic UI; prefer role/text assertions; escape tests for logs must be explicit.
- No `time.sleep` for synchronization; use deterministic hooks/fakes.

## Security requirements
- Include negative tests for every security control (RBAC 403 matrix, secret redaction, path traversal, injection, host-key mismatch, log XSS, rate limits).
- Never approximate security tests — assert the actual blocked behavior and audit side effects.
- Test fixtures must not contain real keys/credentials/IPs; use RFC 5737 test IPs (`192.0.2.0/24`) and `example.com`-style hosts.
- Secret-scan test config exceptions documented and reviewed.

## Testing requirements (minimum per change)
- New endpoint: success + validation error + 401 + 403 per role + envelope shape + pagination bounds.
- New service/state transition: legal/illegal transitions, audit created, idempotency.
- New model/constraint: DB constraint violations tested.
- New frontend page: renders loading/empty/error/forbidden, form validation, no untrusted HTML rendering.
- New playbook: lint/syntax + lab run + idempotency evidence.
- Fix: regression test that failed before the fix.

## Common mistakes
- Testing only the happy path; skipping Viewer/Operator forbidden tests.
- Hitting real SSH servers, real Redis, or running actual Ansible inside unit tests.
- Asserting implementation details or brittle DOM snapshots.
- Using `sleep` and creating flaky timing tests.
- Marking features verified without running lab/deployment checks.
- Leaving `Not Yet Verified` labels after actual verification or removing them without verification.
- Real secrets in fixtures; test IPs colliding with real infrastructure.
- Ignoring test warnings/order dependence; tests passing only in one order.
- No test for the security regression that was fixed.

## Project-specific instructions
- Backend planned commands: `pytest`, `ruff check .`, `python manage.py check`, `python manage.py makemigrations --check --dry-run`.
- Frontend planned: `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`.
- Playbooks: `ansible-lint ansible/playbooks/`, `ansible-playbook --syntax-check`.
- SEC-T list lives in `docs/TESTING_STRATEGY.md`; reference test names in PRs.
- Milestone exit gates require the acceptance criteria in `DEVELOPMENT_ROADMAP.md`; do not declare exit without them.
- Repo is docs-only until M1; do not claim test commands run until the code/tooling exists — verify and report honestly.
