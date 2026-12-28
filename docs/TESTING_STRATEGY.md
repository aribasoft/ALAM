# TESTING STRATEGY — ALAM

> M1 includes [backend tests](../backend/tests/test_platform.py), [frontend tests](../frontend/src/App.test.tsx) and a [worker check](../tests/worker-smoke.sh). Later test tiers remain planned.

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
| SEC-T15 | D-11 rejects stale candidate IDs and key mismatch before client authentication. Rotation invalidates old sessions and jobs. |
| SEC-T16 | Deny automation identity reuse, missing terminal grants, cross-user input and stale MFA. Check expiry at 301 seconds. |
| SEC-T17 | Deny wrong Origin, replay, expired and wrong-session tickets. Concurrent redemption opens at most one PTY. Verify logout and idle closure. |
| SEC-T18 | Fail gated submission with no independent Admin. Deny self-approval. Race approve/reject and verify one decision and at most one enqueue. |
| SEC-T19 | Change a reviewed playbook, credential or endpoint before claim. Verify audited failure and no execution. Group additions cannot expand targets. |

---

## 6. CI gates (planned, M1)

```yaml
# CI stages and future extensions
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

## 9. Running tests

Follow [local verification](DEVELOPMENT_SETUP.md#6-verification) with dedicated PostgreSQL and Redis services. Playbook linting and lab checks start with playbook development.

## API contract checks

These offline checks validate the planning artifacts. Use Python with PyYAML, openapi-spec-validator and jsonschema. Supply a local copy of the [Postman collection 2.1 schema](https://schema.getpostman.com/json/collection/v2.1.0/collection.json) as the final argument to also validate its file format.

```sh
python docs/tools/render_api.py --check
python docs/tools/check_api.py
python docs/tools/check_api.py /path/to/postman-collection-2.1.schema.json
```

For every implementation milestone, compare generated routes, statuses, grants and payloads with the implemented subset. Exercise the following once runtime services exist.

- Submit the same job twice concurrently and repeat after a simulated lost response. Verify one dispatch, one persisted request and a conflict for changed input.
- Verify cookie rotation, CSRF rejection, cross-node denials, throttling and Retry-After. Scan audit and logs for submitted secret markers.
- Run SEC-T15 through SEC-T19, including one-use terminal tickets. Test sequence gaps and revoked access before enabling job streams.
- For OPS features verify that the shortcut, scheduled and direct job paths enforce the same trust, maintenance and approval policies. Confirm future routes stay disabled until explicitly released.
