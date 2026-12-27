# CONTRIBUTION GUIDE — ALAM

> **Current state:** Documentation only. No application code exists yet, so contribution steps that mention `backend/`, `frontend/`, or tests become executable after Milestone 1 (`DEVELOPMENT_ROADMAP.md`). Process and standards below apply from the first code commit onward.
>
> **Maintainer:** ALAM is developed and maintained by **Ariba Soft** ("ARIBA"). Contributions from engineers worldwide are welcome under this guide.
>
> **License and CLA:** ALAM is licensed under the Apache License, Version 2.0 ([`LICENSE`](../LICENSE)). Before a first Contribution can be merged, the contributor must agree to the Contributor License Agreement ([`CLA.md`](../CLA.md)): an individual signs Part A; a company signs Part B and lists its Covered Contributors. The CLA lets contributors keep copyright while granting the project the rights needed to distribute their work. Ask the maintainer for signing instructions.

---

## 1. Before you contribute

1. Read `CODE_OF_CONDUCT` expectations: be professional, review the code not the person, no harassment, keep security reports private (`SECURITY.md` / `SECURITY_CHECKLIST.md`).
2. Read `PROJECT_OVERVIEW.md`, `SYSTEM_ARCHITECTURE.md`, and the relevant domain doc for the area you want to touch.
3. Check `DEVELOPMENT_ROADMAP.md` and `DEVELOPMENT_PLAN.md` for the milestone and task (`M<m>-T<n>`) your change belongs to.
4. Open or claim an issue (or comment on an existing one) before starting non-trivial work to avoid duplicate effort.
5. Complete the applicable part of the [`CLA.md`](../CLA.md) (Part A as an individual, Part B as a company) and ask the maintainer for signing instructions. A first Contribution cannot be merged until the signed CLA is on file.
6. Use the OpenCode skills in `.opencode/skills/` for the area you work in (`alam-django-backend`, `alam-react-frontend`, `alam-ansible-automation`, etc.).

### External and international contributors

Contributors outside the maintainer team use GitHub's fork-and-pull-request model; you do not need write access to `aribasoft/ALAM`:

```bash
# 1. Fork github.com/aribasoft/ALAM on GitHub, then clone your fork
git clone git@github.com:<your-username>/ALAM.git
cd ALAM
git remote add upstream https://github.com/aribasoft/ALAM.git

# 2. Keep your fork's main in sync and branch from upstream main
git fetch upstream
git checkout main && git merge --ff-only upstream/main
git checkout -b docs/update-readme

# 3. Commit with Conventional Commits, rebase, and push to your fork
git fetch upstream && git rebase upstream/main
git push -u origin docs/update-readme
```

Then open a Pull Request from `<your-username>:docs/update-readme` against `aribasoft/ALAM:main` using the checklist in section 3.

- **Language:** use English for commits, issues, PR descriptions, code comments, and project documentation so maintainers and contributors worldwide can review and search them.
- **Respectful global collaboration:** review the code, not the person; be patient across time zones and language backgrounds; avoid region-specific assumptions or local absolute paths in shared files.
- **Attribution:** ALAM is developed and maintained by Ariba Soft. Contributors are credited through git history and release notes; do not claim project affiliation or maintainer status without being added to `CODEOWNERS` or a maintainer list.
- **CLA requirement:** external contributions are accepted under Apache-2.0. Before a first Contribution is merged, sign the applicable part of [`CLA.md`](../CLA.md) and follow the maintainer's signing instructions; corporate contributors sign Part B and identify Covered Contributors.
- **PR ownership:** maintainers may ask for changes, squash-merge the PR, and edit the final commit message for consistency; contributors keep credit via the squashed commit and release notes.

## 2. Contribution workflow (summary)

Detailed day-to-day flow: `DEVELOPER_WORKFLOW.md`.

```bash
# 1. Update main and create a topic branch from it
git checkout main && git pull --ff-only
git checkout -b feat/M3-node-connectivity-test

# 2. Make small, focused commits (Conventional Commits)
git commit -m "feat(nodes): add SSH connectivity probe task"

# 3. Rebase on latest main before opening the PR
git fetch origin && git rebase origin/main

# 4. Push and open a Pull Request against main
git push -u origin feat/M3-node-connectivity-test
```

### Branch naming

| Prefix | Use for |
|---|---|
| `feat/` | New feature or capability |
| `fix/` | Bug fix |
| `docs/` | Documentation only |
| `security/` | Security hardening or fix (never include exploit details in public branches/PRs — coordinate privately first) |
| `refactor/` | Behavior-preserving code change |
| `test/` | Test additions/changes only |
| `chore/` | Tooling, dependencies, CI |

### Commit messages — Conventional Commits

`<type>(<scope>): <imperative summary>` — types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `security`, `perf`, `build`, `ci`. Optional body explains *why*; footer references `Refs: M3-T06`. Breaking changes: `feat!:` + `BREAKING CHANGE:` footer.

## 3. What a Pull Request must contain

- [ ] Focused on one task/issue; unrelated edits split out.
- [ ] Linked issue/task ID in description (e.g., `Refs: M3-T06`).
- [ ] Implementation follows the relevant coding standards (section 4).
- [ ] Tests added or updated; all checks green (when tests exist — M1+).
- [ ] Documentation updated in the same PR, **including honest status labels** (`IMPLEMENTED`, `PARTIALLY IMPLEMENTED`, `DOCUMENTED / NOT IMPLEMENTED`, `PLANNED`, `NOT VERIFIED`; see `README.md` §Status legend).
- [ ] No secrets, private keys, tokens, real server IPs, or customer data in code, tests, fixtures, screenshots, or logs.
- [ ] Security impact considered; RBAC and audit touched where the change performs state changes.
- [ ] Backward-compatibility/migration notes where relevant.

PR reviews: at least one approving review from a maintainer; security-sensitive changes (auth, RBAC, credential storage, job execution, playbooks) require a second reviewer when the team size allows, and the `SECURITY_CHECKLIST.md` relevant items must be checked.

## 4. Coding standards (summary)

| Area | Rules | Full detail |
|---|---|---|
| Python/Django | Type hints on new code; ruff + format clean; no business logic in views/serializers; services for orchestration; explicit transactions; no `eval`/`pickle`/shell with user input; secrets only from env/settings | `alam-django-backend` skill, `TECHNOLOGY_STACK.md` |
| API | `/api/v1/`, consistent error envelope, permission class on every view, pagination on lists, validate at boundaries | `alam-api-engineering` skill, `API_DOCUMENTATION.md` |
| React/TS | Strict TS, no `any` without justification, server state via TanStack Query, no `dangerouslySetInnerHTML` for untrusted data, role-based UI is convenience only (server enforces) | `alam-react-frontend` skill |
| Database | Migrations reviewed; indexed FKs and query patterns; constraints at DB level; no raw SQL with interpolation; UUID PKs per `DATABASE_DESIGN.md` | `alam-database-engineering` skill |
| Ansible | FQCN, idempotent, `no_log` for secrets, no `shell`/`curl \| bash`, safe defaults, distro branching, ansible-lint clean | `alam-ansible-automation` skill, `ANSIBLE_AUTOMATION.md` |
| Security | Central RBAC, host-key verification, allow-listed paths, untrusted cell content redacted, audit all mutations | `alam-security-engineering` skill, `SECURITY_CHECKLIST.md` |
| Tests | Behavior-focused, deterministic, no real network in unit tests, SEC-T tests from `TESTING_STRATEGY.md` | `alam-testing-qa` skill, `TESTING_STRATEGY.md` |
| Docs | Evidence-based, status labels, no fabricated commands | `alam-documentation-engineer` skill |

## 5. Security contributions

- **Do not** open a public issue for vulnerabilities. The repository currently has no `SECURITY.md`; until the maintainer publishes a private reporting channel, contact the maintainer directly and privately.
- Never commit test secrets that match real patterns; use CI secret scanner exceptions only via documented, reviewed config.
- Never include private keys or server credentials in fixtures — use generated ephemeral test keys clearly marked as test-only.
- A fix for a security issue should include a regression test where feasible.

## 6. Documentation contributions

- Update the authoritative doc rather than creating a duplicate.
- Keep the status legend honest: if you add code, flip the relevant doc line to `IMPLEMENTED` **with the PR that adds the code**.
- Mermaid diagrams must parse (`mermaid` fenced blocks); check links before pushing.
- Do not remove the "Current Repository State" warnings in `docs/README.md` or `README.md` until the corresponding features actually exist.

## 7. Reviewing PRs

Use the `alam-code-review` skill. Reviewers check: correctness, security (secrets, RBAC, validation, injection), tests, docs honesty, scope, and adherence to architecture decisions (ADRs in `SYSTEM_ARCHITECTURE.md`). Use "Request changes" with actionable comments; approve only when the Definition of Done (`DEVELOPMENT_PLAN.md`) is satisfied.

## 8. Getting help

- Architecture questions → `SYSTEM_ARCHITECTURE.md` / ADRs.
- Process questions → `DEVELOPER_WORKFLOW.md`, `DEVELOPMENT_SETUP.md`.
- Open an issue with the appropriate template once templates exist (M1-T15); before that, use a clear `Question:` issue.
- OpenCode users can load the `alam-git-contributor` skill for branch, commit, fork, and PR hygiene.

Thanks for helping build ALAM responsibly.
