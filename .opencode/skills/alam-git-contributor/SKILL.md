---
name: alam-git-contributor
description: >
  Git and open-source contribution workflow guidance for ALAM (developed and
  maintained by Ariba Soft). Use when creating branches, writing commit
  messages, rebasing, opening or updating pull requests, contributing via a
  GitHub fork, collaborating internationally, splitting commits, handling the
  docs-only starting state, or ensuring git hygiene (no stray files, no
  secrets, correct commit format for this repo).
---

# ALAM Git Contributor

## Purpose
Make changes to ALAM in clean, reviewable, traceable increments following the repository's adopted workflow (`docs/DEVELOPER_WORKFLOW.md`, `docs/CONTRIBUTION_GUIDE.md`) — without committing unless the human explicitly asks. Support both maintainers with write access and external contributors using GitHub forks, so engineers anywhere can contribute to this open-source project safely.

## When to use this skill
- Starting a new task/branch in the ALAM repo.
- Writing a commit message or splitting work into commits.
- Syncing with `main`, rebasing, or resolving conflicts.
- Preparing/updating a PR description.
- Contributing from a fork (external/international contributor) or reviewing fork PRs.
- Checking repo hygiene before pushing.

## Responsibilities
- Branch naming: `feat/`, `fix/`, `docs/`, `security/`, `refactor/`, `test/`, `chore/` + short description; branch from up-to-date `main`; include task reference where natural (`feat/M3-node-credentials`).
- External contributors: fork `aribasoft/ALAM`, add `upstream`, branch from `upstream/main`, push the topic branch to your fork, and open a PR against `aribasoft/ALAM:main`; never request or wait for write access, and never open a PR from your fork's `main` to `upstream/main` after other changes.
- International collaboration: use English in commits, branches, issues, PR descriptions, code comments, and docs; use neutral, inclusive language; avoid local absolute paths, private domains/IPs, or region-only examples in shared files.
- Attribution and licensing: ALAM is developed and maintained by Ariba Soft; credit contributors via git history/release notes and do not claim maintainer affiliation. The maintainer must publish a `LICENSE` before external contributions are accepted; do not assume or claim a license before then.
- Commit format: Conventional Commits — `<type>(<scope>): <imperative summary>`; types `feat fix docs style refactor test chore security perf build ci`; optional body explains why; footer `Refs: M3-T06`; breaking change: `type!:` + `BREAKING CHANGE:`.
- Scope focus: one logical change per commit; one task per PR where practical; no unrelated formatting churn.
- Repo hygiene: never commit `.env`, keys, tokens, credentials, local artifacts, editor/OS files, `__pycache__`, `node_modules`, build output, Ansible temp artifacts; ensure `.gitignore` covers them once created (M1-T01).
- Never force-push shared branches (`main`); rebase only your topic branch; never commit directly to `main` (after branch protection, PRs required).
- Never rewrite history that has been pushed to shared remote without explicit coordination.
- Do not commit, push, or open PRs unless the user explicitly asks. Before committing, inspect `git status`, `git diff --staged`, and recent `git log --oneline`.

## Required knowledge
- Git basics: staging (`git add -p`), `git diff`, `git stash`, `git rebase origin/main`, `git log --oneline -10`, `git status`, `git show`.
- Conventional Commits; Keep a Changelog (for changelog entries).
- ALAM's adopted process docs and task IDs (`DEVELOPMENT_PLAN.md`).
- Repo facts: remote `origin https://github.com/aribasoft/ALAM.git`; default branch `main`; historical baseline commit `85e6c1b "Create README.md"`; `docs/idea.md` is archived original and should not be edited as current docs.
- `gh` CLI is not guaranteed installed and an API token may be unavailable; use git/SSH push plus the GitHub compare/PR URL, or ask the user for PR creation when automation cannot authenticate.
- Refs: `git push -o` is not supported by GitHub for PR creation; opening a PR requires GitHub web/API/CLI authentication. Do not print credentials or tokens while checking auth.
- Fork flow commands: `git remote add upstream https://github.com/aribasoft/ALAM.git`; `git fetch upstream`; `git checkout main && git merge --ff-only upstream/main`; `git rebase upstream/main`; `git push -u origin <branch>`.

## Development workflow
1. `git status` and `git fetch origin`; confirm you are on the intended branch; `git checkout main && git pull --ff-only` before branching. External contributors sync from `upstream` instead of pulling `origin/main`.
2. Create branch: `git checkout -b feat/M<task>-<slug>` (or docs/ etc.).
3. Make changes; check `git diff`; stage intentionally (`git add -p` or files listed explicitly).
4. Commit with Conventional Commit message + task reference. Prefer multiple small commits for distinct steps when it helps review, else one coherent commit.
5. Before pushing: `git fetch origin && git rebase origin/main` (fork: `git fetch upstream && git rebase upstream/main`); run available checks; re-read diff.
6. Push: `git push -u origin <branch>`. For this workspace, if the HTTPS remote lacks stored credentials but SSH works, push via the SSH URL without changing the configured remote (`git -c url."git@github.com:".insteadOf="https://github.com/" push -u origin <branch>`), then record the branch/PR URL.
7. PR description: task ID, what changed, why, how verified (commands/results), risk/rollback, docs/status updated, checklist from `CONTRIBUTION_GUIDE.md` §3. If `gh`/API is unavailable, construct the GitHub compare URL `https://github.com/aribasoft/ALAM/compare/main...<branch>?expand=1` and report it to the user for final PR submission.

## Coding standards (git-specific)
- Commit subject ≤ ~72 chars, imperative mood ("add", not "added"); body wrapped ~72.
- One concern per commit; separate mechanical moves/formatting from behavior changes.
- Don't commit generated artifacts/large binaries; handle docs assets intentionally.
- Use `git mv` for renames to preserve history; don't rewrite others' commits.
- Resolve conflicts carefully; re-run tests after rebase.
- Keep `.gitignore` in sync as tooling arrives (Python/Node/Ansible/env/IDE).

## Security requirements
- Never stage secrets accidentally: inspect staged diff; if a secret was committed, stop, rotate it, and coordinate history cleanup privately — deleting in a new commit is not enough for exposure.
- No real server IPs/credentials in docs, tests, fixtures, or screenshots.
- Security fixes may need private coordination; avoid detailed exploit info in public branch/PR titles.
- Use signed/verified commits only if maintainer configures it; do not alter git config or hooks without being asked.

## Testing requirements (before commit/push)
- Run the checks relevant to the change (once code exists: backend tests/lint/type, frontend tests/lint/build, ansible-lint). If not runnable, state so in PR.
- Docs changes: link check/catalog updated; status labels accurate.
- CI must pass before merge; fix failures in new commits (do not amend a failed shared commit).
- For commits touching migrations: `makemigrations --check --dry-run`.

## Common mistakes
- Committing without asking (don't — only when the human explicitly asks).
- Mixing docs, refactor, and behavior in one huge commit/PR.
- Committing `.env`/secrets/keys/local paths (`/Users/...`, `/home/...` absolute paths in configs).
- Force-pushing `main` or rewriting shared history.
- Vague commit messages ("update", "fix stuff"); missing task reference.
- External PR opened from the fork's `main` branch or from a stale base; missing upstream sync.
- Non-English-only commit/PR/doc text that maintainers and international contributors cannot review; region-specific paths or private infrastructure data.
- Assuming an open-source license before `LICENSE` is published, or implying Ariba Soft endorsement/affiliation without being a listed maintainer.
- Not rebasing before push, causing merge commits/noisy PRs.
- Leaving stray files (`.DS_Store`, temp scripts, screenshots with secrets).
- Amending a pushed commit; force-pushing a topic branch others are reviewing without warning.
- Claiming verification not performed.
- Editing `docs/idea.md` instead of current docs; reintroducing the stale clone URL (`https://github.com/boniyeamincse/ariba-linux-automation-manager.git`) — canonical is `https://github.com/aribasoft/ALAM.git`.

## Project-specific instructions
- Current repo baseline: initial commit `85e6c1b "Create README.md"`; documentation, module reconciliation, and the 13 OpenCode skills were added on 2026-12-27 (check `git log --oneline -10` and `git status` for the exact branch/PR state).
- Do not commit, push, or create PRs unless explicitly requested by the human; report the branch pushed and the PR URL (or compare URL if only SSH push is possible).
- Remote: `origin https://github.com/aribasoft/ALAM.git` (public reads work over HTTPS; SSH auth is available in this workspace as `git@github.com:boniyeamincse`; use URL mapping for push if no HTTPS credential is stored).
- PR template/issue templates are planned in M1-T15; until then use `CONTRIBUTION_GUIDE.md` §3 checklist.
- License is TBD (`README.md` "To be determined") — maintainer decision before external contributions.
- Maintainer attribution: **Ariba Soft** (ARIBA); author: Boni Yeamin. Keep contributor credit in commit history and release notes.
