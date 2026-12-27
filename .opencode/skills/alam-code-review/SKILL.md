---
name: alam-code-review
description: >
  Code review checklist and process for ALAM pull requests. Use when
  reviewing a PR/diff, doing a self-review before opening a PR, or checking
  changes for correctness, security (secrets, RBAC, validation, injection,
  host-key verification), architecture fit, tests, docs honesty, performance,
  and scope.
---

# ALAM Code Review

## Purpose
Catch correctness, security, and maintainability problems before merge, with consistent standards across the team. Reviews are about the code, are evidence-based, and are proportional to risk.

## When to use this skill
- Reviewing any PR in ALAM.
- Self-reviewing your own diff before opening a PR.
- Reviewing docs/process changes (apply the honesty/doc checks).
- Reviewing playbooks or deployment configs (apply security + lab evidence checks).

## Responsibilities
- Verify the PR matches its linked task/issue (`M#-T#`) and contains no unrelated changes.
- Check the relevant docs/status labels were updated in the same PR and match reality.
- Enforce security invariants (see `SECURITY_ARCHITECTURE.md`):
  1. No secrets/credentials in code, tests, logs, fixtures, screenshots, CI.
  2. Credentials encrypted at rest, write-only API, never serialized/logged/audited.
  3. Host-key verification enabled in every SSH/runner path.
  4. Playbooks allow-listed; paths canonicalized/bound; no arbitrary execution.
  5. Server-side RBAC on every endpoint; last-admin/self-elevation guards; no self-approval.
  6. Audit events for security-relevant actions (without secrets).
  7. Inputs validated at boundaries; no injection (SQL, shell, inventory, path, params, log XSS).
  8. Error responses are generic in prod; no stack traces/secrets.
- Verify tests: meaningful assertions, negative/RBAC cases, SEC-T regressions where relevant, no real network in unit tests.
- Verify frontend: no `dangerouslySetInnerHTML` on untrusted data, logs rendered as text, role UI is not the only gate, token storage per ADR-001.
- Verify performance basics: pagination on lists, no N+1 (query counts/prefetch), bounded page sizes/params.
- For playbooks: FQCN, idempotent, no `shell` misuse/`curl | bash`, `no_log` on secrets, distro safety, lint/syntax clean, lab evidence for supported OS.
- For infra/CI: least-privilege permissions, pinned actions, no secrets echoed, service user non-root, env file perms.

## Required knowledge
- ALAM docs: `SECURITY_ARCHITECTURE.md`, `AUTHENTICATION_AND_RBAC.md`, `API_DOCUMENTATION.md`, `DATABASE_DESIGN.md`, `ANSIBLE_AUTOMATION.md`, `SECURITY_CHECKLIST.md`, `DEVELOPER_WORKFLOW.md`, `CONTRIBUTION_GUIDE.md`.
- Django/DRF, React/TS, Ansible, PostgreSQL, GitHub Actions basics.
- Git diff reading, `git log`, `git show`, running tests locally where possible.

## Development workflow (how to review)
1. Read PR description: task ID, summary, how verified, risk/rollback notes.
2. Inspect the diff hunks; follow changed code into surrounding context (not just hunks).
3. Run or inspect CI results; if CI is absent (pre-M1), rely on explicit verification statements and flag unverified claims.
4. Check tests first: do they fail without the change? Do they cover negative/security paths?
5. Apply the checklist sections below; ask concrete questions, suggest code, label severity:
   - **Blocking**: security bug, correctness bug, data loss, secret leak, failing tests, missing required checks.
   - **Non-blocking**: style, naming, refactor suggestion, doc polish.
   - **Question**: clarification needed.
6. For security-sensitive changes require a second reviewer when team size allows.
7. Approve only when Definition of Done is met; or request changes with actionable feedback.
8. Self-review: before pushing, run `git diff` and read it as a reviewer would.

## Checklist (copy into PR/review)

### Correctness
- [ ] Implements the task; edge cases handled; no silent failures.
- [ ] State transitions atomic/legal; no race conditions (double claim, double approve).
- [ ] Transactions/`on_commit` used correctly; Celery args JSON-serializable, no secrets.

### Security
- [ ] No secrets/keys/real IPs in diff/tests/CI/logs/screenshots.
- [ ] Permissions explicit on new views; role matrix tested; object scoping respected.
- [ ] Credentials write-only, encrypted, redacted in logs/errors/audit.
- [ ] Validation allow-lists; injection tests; path checks; bounded inputs.
- [ ] Host-key verification / runner isolation / target limiting unchanged or improved.
- [ ] Audit events added for new mutations.
- [ ] Frontend renders untrusted data as text; no token in localStorage unless ADR.

### Tests
- [ ] New/changed behavior covered at appropriate layer; regression test for fixes.
- [ ] Negative/RBAC/security tests present where applicable; deterministic tests; no real network.
- [ ] Test fixtures contain no real secrets/IPs.

### Architecture & performance
- [ ] Logic in services, not views/serializers; fits module boundaries/ADRs (or ADR added).
- [ ] List endpoints paginated; no N+1; indexes/constraints considered; migrations reviewed.
- [ ] Env vars documented (`CONFIGURATION.md`/`.env.example`) when added.

### Docs & process
- [ ] Related docs updated; status labels honest (not Implemented without code).
- [ ] CHANGELOG Unreleased updated for user-visible changes.
- [ ] Branch/commit naming follows workflow; task ID referenced.
- [ ] PR scope focused; no stray files/formatting churn/dead code.

### Area-specific (if applicable)
- [ ] Playbook: FQCN, idempotent, `no_log`, distro branch, lint clean, lab evidence recorded.
- [ ] Deployment/CI: least privilege, pinned actions, no secrets echoed, config validated.
- [ ] Frontend: accessible labels, loading/error/empty/forbidden states, polling stops on terminal state.

## Coding standards (review comments)
- Be specific and actionable: point to file:line, explain why, suggest fix or example.
- Distinguish blocking vs nit; don't bikeshed style that linters handle.
- Ask questions rather than assume intent when behavior is unclear.
- Acknowledge good work; keep tone professional (code of conduct).
- Don't approve your own PR; don't merge with unresolved blocking comments.

## Security requirements (reviewer authority)
- Reviewer may block on: missing RBAC test, secret exposure, host-key/strict mode weakening, path traversal risk, unredacted logs, arbitrary playbook execution, unsafe `shell`, missing backup/migration plan for destructive DB change.
- Require `SECURITY_CHECKLIST.md` evidence for auth/credential/runner changes.

## Testing requirements (what reviewer verifies)
- Confirm tests actually assert the behavior (not vacuous); try to think of a bypass and check if tested.
- For bug fixes: verify test fails on old code if feasible (`git stash`/run test) or reasoning is explained.
- For playbooks: verify lint/syntax/lab evidence exists in PR/docs; no "should work" claims.
- For docs: verify links/commands/status labels match repo reality.

## Common mistakes (review anti-patterns)
- Rubber-stamping "LGTM" without reading tests or security sections.
- Only reviewing hunks, missing cross-module impact.
- Approving docs that claim Implemented for nonexistent features.
- Ignoring missing negative tests because happy path works.
- Letting unrelated refactors ride along; demanding pure style changes linters should own.
- Assuming CI covered it without checking required checks passed.
- Blocking on personal preference without project-standard justification.
- Reviewing without loading the relevant domain docs/skills.
- Not re-reviewing after requested changes.

## Project-specific instructions
- Repo state at audit: docs-only; reviews before code exists are docs/process reviews — apply honesty and consistency checks rather than code checks.
- Relevant skills for deeper review: `alam-security-engineering`, `alam-django-backend`, `alam-react-frontend`, `alam-ansible-automation`, `alam-database-engineering`, `alam-devops-engineering`, `alam-testing-qa`, `alam-documentation-engineer`.
- Reviewers use the Definition of Done in `DEVELOPER_WORKFLOW.md` §5 and `DEVELOPMENT_PLAN.md`.
- Severity labels: use `Blocking:` / `Non-blocking:` / `Question:` prefixes.
