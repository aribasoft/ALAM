# CHANGELOG — ALAM

All notable changes to this project will be documented in this file.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/). Versions are released via git tags `vX.Y.Z` (see `docs/RELEASE_AND_DEPLOYMENT.md`).

> **Unreleased.** M4 Ansible automation is available locally.

## [Unreleased]

### M4 Ansible automation

- Added the reviewed playbook catalog, job execution through Ansible Runner, cancellation, timeouts, stale job recovery and per-server results. See [lab results](ANSIBLE_AUTOMATION.md#11-local-verification).
- Added the Playbooks and Jobs pages, and recent jobs under Servers.
- Rejected launches are now audited when the playbook is unknown or the input is invalid.

### M3 Linux server management

- Added Servers, inventory groups, trust verification, encrypted automation keys, SSH probes, read-only fact collection, snapshots and scoped dashboard totals. See [lab results](LINUX_SERVER_MANAGEMENT.md#local-verification).

### M2 authentication and administration

- Added one-time first Admin registration, temporary user passwords, recovery email management, email reset links, MFA code replacement, disabling and optional Admin enforcement.

- Added JWT rotation, server-side revocation, TOTP, recovery codes, RBAC, account administration and append-only audit events.
- Added the first Admin command, login, account security, user management and audit pages. Run migrations before starting the updated API.

### M1 foundation

- Added the Django API, custom user migration, PostgreSQL and Redis development stack, Celery smoke task and React platform status page.
- Added local tests, dependency locks, GitHub Actions configuration and [development instructions](DEVELOPMENT_SETUP.md).

### Added
- Open-source licensing (2026-12-27): added the Apache License, Version 2.0 (`LICENSE`) and a Contributor License Agreement (`CLA.md`) with individual and corporate parts; resolved D-09 and updated the README, contribution guide, technology stack, feature matrix, roadmap, plan, and decision log.
- International open-source contribution guidance (2026-12-27): `docs/CONTRIBUTION_GUIDE.md` now documents the GitHub fork/upstream workflow, English collaboration convention, contributor attribution, maintainer role (Ariba Soft), and license/CLA requirements; `alam-git-contributor` skill covers external fork contributors and push/PR authentication fallbacks.
- Module reconciliation (2026-12-27): `docs/FEATURE_MATRIX.md` (seven established modules MOD-1..MOD-7 with feature status, ownership rules, and gaps) and `docs/MODULE_ARCHITECTURE.md` (module boundaries, communication contracts, data ownership, multi-server targeting flow, security invariants). Documentation/design only; no code or features added.
- Repository audit and planning documentation (2026-12-27): `docs/PROJECT_AUDIT.md`, `docs/PROJECT_OVERVIEW.md`, `docs/SYSTEM_ARCHITECTURE.md`, `docs/TECHNOLOGY_STACK.md`.
- Setup and operations documentation (2026-12-27): `docs/INSTALLATION_GUIDE.md`, `docs/DEVELOPMENT_SETUP.md`, `docs/CONFIGURATION.md`, `docs/LINUX_SERVER_MANAGEMENT.md`, `docs/ANSIBLE_AUTOMATION.md`, `docs/API_DOCUMENTATION.md`, `docs/DATABASE_DESIGN.md`, `docs/SECURITY_ARCHITECTURE.md`, `docs/AUTHENTICATION_AND_RBAC.md`, `docs/MONITORING_AND_LOGGING.md`, `docs/BACKUP_AND_RECOVERY.md`, `docs/TESTING_STRATEGY.md`, `docs/TROUBLESHOOTING.md`.
- Delivery and contributor documentation (2026-12-27): `docs/DEVELOPMENT_ROADMAP.md`, `docs/DEVELOPMENT_PLAN.md`, `docs/CONTRIBUTION_GUIDE.md`, `docs/RELEASE_AND_DEPLOYMENT.md`, `docs/DEVELOPER_WORKFLOW.md`, `docs/SECURITY_CHECKLIST.md`, `docs/GETTING_STARTED.md`.
- Documentation index: `docs/README.md`.
- OpenCode project skills in `.opencode/skills/` (13 ALAM skills), planned 2026-12-27.
- Completion report: `docs/PROJECT_COMPLETION_REPORT.md` (2026-12-27).
- Browser terminal planning (2026-12-27): SSH/PTY browser terminal scope, RBAC/MFA/timeout/audit requirements, terminal API/model additions, and M5 task plan.
- Live node metrics planning (2026-12-27): CPU, RAM, disk, uptime, OS, network, process, and service snapshot scope for Node Detail and M6 monitoring.
- Automated installation planning (2026-12-27): `run.sh` interactive/unattended install, upgrade, repair, status, and uninstall requirements; M7 implementation tasks and secret handling.

### Changed
- `README.md` and `docs/CONTRIBUTION_GUIDE.md` attribute ALAM to Ariba Soft and point international contributors to the fork-based contribution workflow; `docs/README.md` skill table updated for the expanded git-contributor focus (2026-12-27).
- `docs/DEVELOPMENT_ROADMAP.md` now maps milestones and deferred items to the seven established modules (MOD-1..MOD-7) without changing milestone order or content (2026-12-27).
- `docs/README.md` uses the canonical status labels (IMPLEMENTED, PARTIALLY IMPLEMENTED, DOCUMENTED / NOT IMPLEMENTED, PLANNED, NOT VERIFIED) with a legacy-label mapping note, adds the two module documents to the catalog, and updates the architect/reviewer reading path. Root `README.md` documentation map links the two new documents.
- Root `README.md` updated with current repository status, corrected clone URL (`https://github.com/aribasoft/ALAM.git`), documentation map, and honest implementation-status labels (2026-12-27). *(Verify exact wording in final report.)*
- Original version preserved as `docs/idea.md` (archival copy, 2026-12-27).

### Fixed
- Stale clone URL reference in the original README (line 260, `boniyeamincse/ariba-linux-automation-manager.git`) replaced by the canonical repository URL.

### Security
- No code exists yet; security baseline, threat model and checklist documented in `docs/SECURITY_ARCHITECTURE.md`, `docs/SECURITY_CHECKLIST.md`, `docs/PROJECT_AUDIT.md` (SEC-01..SEC-16).

## [0.0.0] - 2026-05-14 (recommendation: verify exact initial commit date)

### Added
- Initial commit: `README.md` project vision by ARIBA (469 lines) plus untracked `docs/idea.md` duplicate.

> The date above reflects the initial repository commit metadata; confirm with `git log --format=%ci` before publishing. No tagged release has ever been made.

---

## Upcoming release plan (not yet released)

| Version | Milestone | Highlights (planned) |
|---|---|---|
| `v0.1.0` | M1–M4 | Bootable foundation, auth/RBAC/MFA, node management with encrypted credentials, Ansible job execution (`DEVELOPMENT_ROADMAP.md`) |

Update this table when tags are created; keep release notes in GitHub Releases per `RELEASE_AND_DEPLOYMENT.md` §6.
