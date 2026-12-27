# TESTING STRATEGY — ALAM

> **Status:** Planned. There are **zero tests** in the repository today (no `tests/` directory, no test config). This document defines the test strategy and tooling to be introduced from Milestone 1 onward.

---

## 1. Principles

1. **Security invariants are tested like features** — private keys never serialized, RBAC enforced, path traversal rejected, inventory injection blocked.
2. **Test behavior at the boundary** — API contract tests built on DRF's `APIClient`, service/unit tests for pure logic, integration tests with real PostgreSQL and Redis.
3. **External systems are faked at the edges** — Ansible Runner and SSH are wrapped behind interfaces and mocked in unit tests; real-VM tests are an explicit, separate tier.
4. **Every bug fix gets a regression test.**
5. **CI gates merges** — lint, typecheck, tests, migration check, and secret scan must pass (once CI exists).

---

## 2. Test pyramid (target)

```mermaid
flowchart TB
    E2E["E2E / UI tests (Playwright) — few, happy paths + critical flows"]
    INT["Integration tests — API + PostgreSQL + Redis + Celery eager, Ansible runner faked"]
    UNIT["Unit tests — models/validators/serializers/services/permissions — fast, many"]
    PLAY["Playbook tests — ansible-lint, syntax-check, lab VM verification (M4/M5)"]
    UNIT --> INT --> E2E
    PLAY --> INT
```

---

## 3. Tooling (proposal, pinned at M1)

| Layer | Tool | Config (planned) |
|---|---|---|
| Python tests | `pytest`, `pytest-django` | `pyproject.toml` / `pytest.ini` |
| Coverage | `coverage` / `pytest-cov` | CI report |
| Factories | `factory_boy` (optional) | `tests/factories.py` |
| Python lint/format | `ruff` | `pyproject.toml` |
| Python types | `mypy` or `pyright` | `pyproject.toml` |
| Frontend unit/component | `vitest` + `@testing-library/react` | `frontend/vitest.config.*` |
| Frontend lint/types | `eslint`, `tsc --noEmit` | `frontend/` |
| E2E | Playwright (M4+) | `frontend/playwright.config.*` |
| Playbook lint | `ansible-lint`, `yamllint` | `ansible/` |
| API schema | `drf-spectacular` schema generation check | CI |
| Secrets | `gitleaks`/`trufflehog` | CI |
| Dependencies | `pip-audit`, `npm audit` | CI |

---

## 4. Test tiers

### 4.1 Backend unit tests

- Models: validation, constraints, state transition helpers.
- Serializers: field validation, read-only/write-only behavior (e.g., `private_key` never in output).
- Permission/RBAC: each role against each permission (parametrized).
- Services: credential encryption/decryption roundtrip, inventory generation, path canonicalization, log redaction.

### 4.2 Backend integration tests

- API endpoints with DRF `APIClient`: status codes, response envelope, pagination, filters.
- Auth flow: login, refresh rotation, blacklist, logout, rate limit, MFA.
- Job lifecycle: create → queued → running → succeeded/failed with faked runner; cancellation; stale-job reconciliation.
- Database: migrations apply on fresh DB; `makemigrations --check` clean.
- Real PostgreSQL + Redis via service containers in CI (not SQLite — behavior differs).

### 4.3 Ansible Runner / SSH boundary tests

- Define an interface (e.g., `ExecutionBackend.run(...)`) and fake it in tests.
- Unit tests assert: only registered playbook paths passed; limit exactly the job targets; validated params only; timeout set; private temp dir permissions; keys removed after run.
- **Real-VM lab tests** (manual or scheduled, not every PR): create a disposable Ubuntu 24.04 VM (+ one Rocky/AlmaLinux when M5 lands); register via API; run `system_info`/`install_git`/`install_nginx`; verify idempotency (second run `changed=0`).

### 4.4 Frontend tests

- Vitest unit tests for utilities/hooks (API client, auth context, role-based rendering guards).
- Component tests: login form, node form validation, job status badge mapping.
- Playwright E2E (M4+): login → create node → run playbook (against lab) → view job result; viewer cannot see/execute mutating controls.

### 4.5 Playbook tests

- `ansible-playbook --syntax-check` on all playbooks in CI.
- `ansible-lint` in CI (production profile when adopted).
- Idempotency check on lab VM (`changed=0` on second run) recorded per release for high-risk playbooks.
- Check mode (`--check`) where modules support it.

---

## 5. Security test cases (must-have)

| ID | Test |
|---|---|
| SEC-T01 | Creating/reading/updating node never returns `private_key`; DB stores ciphertext only |
| SEC-T02 | Credential encryption roundtrip works; wrong master key fails closed |
| SEC-T03 | Private key / password / token values never appear in logs (capture logs in test) |
| SEC-T04 | Viewer receives 403 on all mutating endpoints; Operator receives 403 on user/playbook management |
| SEC-T05 | Deactivated user's valid-format token is rejected |
| SEC-T06 | Refresh token reuse after rotation is rejected and audited |
| SEC-T07 | Login rate limiting triggers after N failures |
| SEC-T08 | Playbook `relative_path` with `../` or absolute path is rejected |
| SEC-T09 | Inventory injection values (newline, `=`, `#`, space) rejected in node fields |
| SEC-T10 | Unknown/extra playbook params rejected per schema |
| SEC-T11 | Job target limit equals resolved targets only |
| SEC-T12 | Host-key fingerprint mismatch blocks connection and audits |
| SEC-T13 | Log viewer output is escaped/text-rendered (no stored XSS via job output) |
| SEC-T14 | Secret scanner in CI flags a committed test secret and fails the build |

---

## 6. CI gates (planned, M1)

```yaml
# Target CI stages (GitHub Actions — file does not exist yet)
# 1. lint-backend      ruff check / ruff format --check / mypy
# 2. test-backend      pytest with PostgreSQL + Redis services; coverage report
# 3. migrations-check  makemigrations --check --dry-run
# 4. lint-frontend     eslint / tsc --noEmit / prettier check
# 5. test-frontend     vitest run
# 6. lint-ansible      ansible-lint, yamllint (once ansible/ exists)
# 7. secret-scan       gitleaks
# 8. dependency-audit  pip-audit, npm audit --omit=dev
```

- Required checks on `main`: backend tests, frontend tests, lints, secret scan.
- Coverage targets (proposal): backend ≥ 80% on new code, critical security modules ~100% branch coverage for listed security cases; frontend ≥ 60% overall initially.

---

## 7. Test data & isolation

- Tests run against a disposable PostgreSQL database per run (CI service or Docker) — never shared dev/prod DB.
- No real credentials in tests: generate ephemeral SSH keys in fixtures (`cryptography`/`ssh-keygen -t ed25519` in test setup) and a known test `ALAM_MASTER_KEY` from test env.
- Time-dependent behavior (JWT expiry, retries, schedules) tested with time freezing (`time-machine`/`freezegun`).
- Network calls: mocked; real network only in the explicit lab tier.

---

## 8. Milestone test requirements

| Milestone | Required before merge |
|---|---|
| M1 | Backend + frontend test harness running in CI; health endpoint test; lint/typecheck; secret scan |
| M2 | Auth/RBAC/audit tests (SEC-T04..T07), rate-limit, MFA unit test |
| M3 | Credential encryption tests (T01–T03), validation/injection tests (T09), SSH probe faked tests, host-key test (T12), lab connectivity verified |
| M4 | Playbook allow-list/path tests (T08), param schema tests (T10), runner-limit tests (T11), job state machine tests, reconciler test, log redaction tests |
| M5 | Every playbook passes `ansible-lint` + syntax check; lab VM verification on Ubuntu 24.04 and Rocky/AlmaLinux 9 for at least install_lamp, install_nginx, install_docker, update_system |
| M6 | Approval workflow tests (self-approval blocked, dual control), monitoring endpoint test |
| M7 | Backup restore drill executed and recorded; E2E Playwright suite green in CI |

---

## 9. Running tests (target commands)

```bash
# Backend (once M1 exists)
cd backend
pytest --cov=.

# Frontend (once M1 exists)
cd frontend
npm test
npm run lint
npm run typecheck

# Playbooks (once ansible/ exists)
ansible-lint ansible/
yamllint ansible/
ansible-playbook --syntax-check ansible/playbooks/*.yml
```

> **Not Yet Verified:** none of these commands run today because the corresponding projects/files do not exist. Update this section when M1 lands.
