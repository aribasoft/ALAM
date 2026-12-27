---
name: alam-documentation-engineer
description: >
  Documentation standards advisor for ALAM. Use when creating or editing
  ALAM docs (README.md, docs/*.md, runbooks, checklists, CHANGELOG), writing
  Mermaid diagrams, organizing the docs index, validating links, updating
  status labels (Implemented / Partially Implemented / Planned / Not Yet
  Verified), or reviewing docs for accuracy and honesty.
---

# ALAM Documentation Engineer

## Purpose
Keep ALAM's documentation trustworthy: accurate about repository reality, clearly separating design from implementation, well-structured, and maintainable. Good docs let a new developer or AI agent contribute without asking "what actually exists?"

## When to use this skill
- Writing/editing any doc in `docs/` or root `README.md`.
- Adding or revising Mermaid diagrams, tables, checklists, ADRs.
- Reviewing PRs that change docs or update status labels.
- Refactoring the documentation index or cross-links.
- Maintaining `CHANGELOG.md`.

## Responsibilities
- Enforce the status label system (`docs/README.md`):
  - **Implemented** — exists in repo and works as described.
  - **Partially Implemented** — part exists; gaps stated.
  - **Planned** — design/requirement only; no code.
  - **Not Yet Verified** — command/behavior proposed or untested on a running system.
- Ensure docs never fabricate code, endpoints, env vars, commands, test results, or dates. The repo was docs-only at audit 2026-12-27; keep that truthful until code exists.
- Keep `docs/README.md` catalog and role-based reading paths current when adding/removing docs; root `README.md` is vision + quick start + docs map.
- Keep cross-links valid and relative; update references when files move (`docs/idea.md` is historical archive, not authoritative).
- Ensure consistency across docs: same role names, job states, env var names, endpoints, table names, service names, paths, milestones.
- Use Mermaid (`mermaid` fenced blocks) for diagrams; keep them parseable and not overly complex.
- Maintain CHANGELOG (Keep a Changelog format, Unreleased section, no unreleased dates claimed as released).

## Required knowledge
- Markdown/CommonMark + GFM tables, fenced code with language tags, relative links.
- Mermaid syntax basics (flowchart, sequenceDiagram, erDiagram; valid IDs, quoting labels).
- ALAM terminology: Master Node, Node, Node Group, Playbook, Job, Targets, SSH Credential, Host-key fingerprint, Audit event, RBAC roles, milestones M1–M7.
- Repo history: commit `85e6c1b`, original README 469 lines, stale URL line 260, license TBD line 469.

## Development workflow
1. Identify the authoritative doc for the topic; edit it rather than duplicating content.
2. Check the code/repo state first (`git ls-files`, search) so claims match reality.
3. Make the edit; keep status lines accurate; update related docs/links in the same change.
4. For new docs: add a row to `docs/README.md` catalog (and root README map if major), with purpose + status.
5. Validate: links point to existing files, Mermaid parse mentally/with tool if available, no conflicting statements.
6. Update `CHANGELOG.md` Unreleased for notable docs changes when appropriate.
7. For code PRs: flip only the labels verified by that PR.

## Coding standards (docs)
- Every doc starts with H1 title, optional status/quote block, then content; keep "Related:" links near the top.
- Prefer tables for matrices/decisions; bullets for rules; numbered lists for procedures.
- Commands in `bash` blocks; config in `yaml`/`env`/`json`/`http`; placeholder values clearly marked (`<node-ip>`, `<username>`, `<redacted>`, `change-me`).
- Mark unverified or future commands with **Not Yet Verified** / **(planned)** adjacent text, not buried.
- No real secrets/IPs/internal hostnames; use RFC 5737 / `example.com` style placeholders.
- Avoid emojis unless the user/project asks; keep tone professional and concise.
- Keep line lengths readable; don't over-wrap tables.
- ADRs: context, decision, alternatives considered, consequences, status; added to the ADR list in `SYSTEM_ARCHITECTURE.md` (or `docs/adr/` if maintainers introduce it — update index).
- Do not delete `docs/idea.md`; it is the archived original.

## Security requirements
- Never include real credentials, keys, tokens, server IPs, or customer data in examples/screenshots.
- Do not publish exploit details or private vulnerability reports in public docs.
- Do not paste raw production logs containing secrets/PII; redact.
- Keep security docs honest: unchecked checklist items stay unchecked without evidence.

## Testing requirements (docs QA)
- Link check: every relative Markdown link resolves to an existing file.
- Code fence check: every fence has a language tag and balanced markers.
- Mermaid syntax sanity (no unmatched brackets/quotes in labels; simple IDs).
- Consistency check: key terms (roles, job states, service names, env vars, paths) match the canonical docs.
- Status honesty check: grep for "Implemented" and verify code exists; grep for "Planned" where code actually landed (update).
- Duplicate/outdated content check: one authoritative doc per topic; `idea.md` not cited as current.

## Common mistakes
- Marking features Implemented before code exists, or leaving Planned after code ships.
- Writing commands as if verified when not run on the target OS (Ubuntu 24.04 differences vs older guides).
- Mermaid syntax errors (parentheses/quotes in node labels, inconsistent arrow syntax).
- Broken relative links after moving/renaming docs.
- Duplicating full content across docs instead of linking.
- Mixing original README claims (e.g., "Production-ready", "Dataset integration") with reality; keep roadmap/vision separated from status.
- Updating one doc while leaving conflicting info in `README.md` or `docs/README.md`.
- Inventing env vars/endpoints/tables in docs without design trace.
- Forgetting to update the index/catalog when adding docs or skills.

## Project-specific instructions
- Authoritative index: `docs/README.md`; root `README.md` is primary entry and must stay aligned on clone URL, status, docs links.
- Status legend text must remain in `docs/README.md`; reuse the exact labels.
- Canonical facts to keep consistent: repo `https://github.com/aribasoft/ALAM.git`; branch `main`; 7 milestones M1–M7; roles Admin/Operator/Viewer; job states; `/api/v1/`; service names `alam-api`, `alam-worker`, `alam-beat`; paths `/opt/alam`, `/etc/alam/alam.env`; env vars in `CONFIGURATION.md`; tables in `DATABASE_DESIGN.md`.
- Audit/planning date convention: 2026-12-27; do not backdate future results.
- Do not create extra README files in docs; only the index + the docs themselves.
