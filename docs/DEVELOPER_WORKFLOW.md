# DEVELOPER WORKFLOW — ALAM

> **Audience:** Developers and AI coding agents working on ALAM.  
> **Current state:** Docs-only repo; commands below that depend on `backend/`/`frontend/` become runnable after Milestone 1. The *process* applies immediately.

---

## 1. Daily loop (summary)

```mermaid
flowchart LR
    A[Pick task from DEVELOPMENT_PLAN] --> B[Create branch from main]
    B --> C[Read docs + load matching OpenCode skill]
    C --> D[Design small change + tests]
    D --> E[Implement]
    E --> F[Run lint/typecheck/tests]
    F --> G{Green?}
    G -- No --> E
    G -- Yes --> H[Update docs status labels]
    H --> I[Commit Conventional Commits]
    I --> J[Rebase on origin/main]
    J --> K[Open PR with task ID]
    K --> L[Review via alam-code-review]
    L --> M[Merge when DoD satisfied]
```

## 2. Setup once

Follow `DEVELOPMENT_SETUP.md` (planned toolchain: Python 3.12+, PostgreSQL 16, Redis 7, Node LTS, Ansible not required locally for backend dev). Copy `.env.example` → `.env` (to be created in M1) and never commit it.

## 3. Branching and commits

- Branch from up-to-date `main`: `feat/M<task>` style, e.g. `feat/M3-node-credentials`.
- Keep PRs small and single-purpose (one `M#-T#` task where possible).
- Conventional Commits: `feat(scope): summary`, `fix(scope): summary`, `docs:`, `security:`, `test:`, `refactor:`, `chore:`. Footer `Refs: M3-T06`.
- No direct pushes to `main`; all changes via PR with green CI (once CI exists).
- Never commit `.env`, keys, tokens, server credentials, or real infrastructure data. Pre-commit/CI secret scan must pass.

## 4. Using the project skills (OpenCode)

Project skills live in `.opencode/skills/<name>/SKILL.md` and are auto-discovered by OpenCode (restart the session after skill changes). Before working in an area, load the matching skill with the Skill tool:

| Work area | Skill |
|---|---|
| Architecture, ADRs, module boundaries | `alam-software-architect` |
| Django models, services, tasks, permissions | `alam-django-backend` |
| React/TS UI, state, API client | `alam-react-frontend` |
| Linux hosts, hardening, server ops | `alam-linux-administration` |
| Playbooks, roles, inventory, ansible-runner | `alam-ansible-automation` |
| REST endpoints, serializers, OpenAPI, errors | `alam-api-engineering` |
| Schema, migrations, queries, indexes | `alam-database-engineering` |
| Nginx, systemd, CI/CD, deployment, backups | `alam-devops-engineering` |
| Threat modeling, auth, secrets, hardening | `alam-security-engineering` |
| Test strategy, fixtures, SEC-T tests, E2E | `alam-testing-qa` |
| Docs, diagrams, status labels, doc quality | `alam-documentation-engineer` |
| Reviewing PRs / self-review | `alam-code-review` |
| Git flow, commits, PR hygiene | `alam-git-contributor` |

Multiple skills may apply (e.g., a new endpoint touching RBAC: `alam-django-backend` + `alam-api-engineering` + `alam-security-engineering`).

## 5. Definition of Done (every task)

1. Code complete and focused on the task.
2. Lint, format, typecheck clean (commands per area in `TESTING_STRATEGY.md` §10 once code exists).
3. Tests added/updated and passing; security regression tests where relevant.
4. Docs updated in the same PR — status labels honest (`Implemented` / `Partially Implemented` / `Planned` / `Not Yet Verified`); no fabricated commands or endpoints.
5. Changelog entry under `Unreleased` for user-visible changes.
6. No secrets, no unrelated diffs, no dead code left behind.
7. PR description includes task ID, summary, how verified, and risk/rollback notes.

## 6. Testing commands (once code exists — planned)

```bash
# backend (from backend/)
ruff check . && ruff format --check .
pytest
python manage.py makemigrations --check --dry-run
python manage.py check

# frontend (from frontend/)
npm run lint && npm run typecheck && npm test && npm run build

# playbooks (once ansible/ exists; requires ansible-lint installed)
ansible-lint ansible/playbooks/ && ansible-playbook --syntax-check ...
```

> These commands are documented as intended targets; `DEVELOPMENT_SETUP.md` marks their verified status. Once M1 lands, update this section with the exact working commands and remove the caveat.

## 7. Working with documentation

- Authoritative docs live in `docs/`; index in `docs/README.md`. Update the existing doc instead of duplicating.
- Use `DOCS TEMPLATE` conventions: title, status line, scope, related links, then content.
- Keep Mermaid diagrams in fenced ```mermaid blocks; validate before pushing.
- Add new docs to the index table in `docs/README.md` in the same PR.
- Status honesty rule: never label something `Implemented` without merged code + passing verification; use `Not Yet Verified` for code that exists but lacks lab verification.

## 8. Review and merge

1. Author opens PR using template (M1-T15); self-review diff first.
2. CI must be green (required checks: backend lint/type/unit, frontend lint/type/test/build, migration check, secret scan).
3. Reviewer uses `alam-code-review` skill checklist; security-sensitive changes require explicit RBAC/secret/validation review.
4. Author addresses comments; approvals required before merge (maintainer enforces via branch protection).
5. Squash-merge with Conventional Commit title including task reference; delete branch.
6. After merge: verify deploy/staging only via `RELEASE_AND_DEPLOYMENT.md`; do not hot-edit production.

## 9. Handling bugs found mid-task

- Reproduce with a failing test first when feasible (`alam-testing-qa`).
- If unrelated to the task: open a separate issue and do not scope-creep the PR.
- If a security vulnerability: stop, avoid public details, notify maintainer privately (`CONTRIBUTION_GUIDE.md` §5), add regression test with the fix.

## 10. Agent-specific rules (AI assistants)

- Read `AGENTS.md`/this file and the relevant skill **before** touching code.
- Never invent endpoints, env vars, file paths, or verification results; search the repo and docs; if something is Planned, label it so.
- Prefer minimal, surgical edits; preserve existing style; no unsolicited refactors or comment noise.
- Run available checks before claiming completion; state what was and wasn't verified.
- Do not commit, push, or create PRs unless the human explicitly asks.
- Never print or commit secret values; redact in examples (`<redacted>`, `change-me`).
