---
name: alam-ansible-automation
description: >
  Ansible automation guidance for ALAM. Use when writing or reviewing ALAM
  playbooks and roles under ansible/, designing the playbook catalog and
  parameter schemas, building the generated inventory, integrating
  ansible-runner in the execution worker, handling host keys/cancellation/
  timeouts, or verifying playbook idempotency on Linux server lab VMs.
---

# ALAM Ansible Automation

## Purpose
Provide curated, reviewed, and idempotent Ansible playbooks that ALAM can run safely against registered Linux servers, and an execution pipeline that isolates each job, verifies host keys, restricts targets, and captures redacted logs.

## When to use this skill
- Authoring/modifying playbooks in `ansible/playbooks/` (catalog: install_lamp, install_nginx, install_docker, update_system, security_update, create_user, disable_user, configure_ssh, install_git, server_backup, disk_report, system_info).
- Defining playbook parameter schemas (`params_schema.json`) and risk levels (`low|medium|high|critical`).
- Implementing `ExecutionBackend` / `AnsibleRunnerBackend`, inventory generation, or catalog sync.
- Reviewing playbook safety and distro compatibility.
- Verifying playbook behavior and idempotency in the lab.

## Responsibilities
- Keep `ansible/ansible.cfg` conservative: host-key checking, no retry of forced handlers unless needed, callback output, inventory defaults; no secrets in repo.
- Catalog registry: playbooks discovered by `sync_playbooks` from `ALAM_PLAYBOOK_DIR` (canonical path inside repo), versioned by content hash, new entries disabled until an Admin enables them.
- Inventory generation: build hosts from target resolution (node IDs ∪ group IDs, disabled nodes excluded, dedupe), use per-node IP/hostname, port, SSH user, and verified host key; never interpolate raw user text without validation.
- Runner integration: per-job private temp dir (0700), per-job `known_hosts` from verified fingerprints, private key material placed only in private temp and deleted after the run, `--limit` restricted to targets, timeout enforced, cancellation kills the process group.
- Result parsing: map runner events to per-host `JobTarget` status/results and `JobLog` entries; redact secrets before persisting.

## Required knowledge
- Ansible: FQCN modules, `become`, handlers, `when`/facts, roles, `group_vars`/`host_vars`, check mode, `no_log: true`, tags, `meta: flush_handlers`, `ansible-playbook --syntax-check`, `ansible-lint`, `yamllint`.
- ansible-runner Python API: `init_runner`, `run`, event stream (`status`, `runner_on_ok`, `runner_on_failed`, `runner_on_unreachable`), canceling runs, `private_data_dir` layout (`inventory/`, `project/`, `env/`, `artifacts/`).
- Debian/Ubuntu (`apt`) and RHEL-family (`dnf`) package management; systemd service management; idempotency; secret handling (`no_log`, vars files permissions).
- Docs: `ANSIBLE_AUTOMATION.md`, `LINUX_SERVER_MANAGEMENT.md`, `SECURITY_ARCHITECTURE.md`, `DATABASE_DESIGN.md` (PLAYBOOK, EXECUTION_JOB, JOB_TARGET, JOB_LOG).

## Development workflow
1. Pick a catalog playbook, define purpose, supported OS, params (typed, validated, defaults), and risk level.
2. Write the playbook + role/vars; default to safe, non-destructive; require explicit confirm param for SSH-lockout-risk operations (`configure_ssh`).
3. Run `yamllint` and `ansible-lint` locally; syntax check.
4. Verify on disposable lab VMs (Ubuntu 24.04 primary; RHEL-family for supported playbooks); run twice to prove idempotency (`changed=0`).
5. Register with `sync_playbooks`; confirm disabled-by-default; enable in lab; run via ALAM job pipeline end-to-end.
6. Add parameter validation tests and security review notes; update docs status.

## Coding standards
- YAML: `---`, `name:` on every play/task/block, FQCN (`ansible.builtin.apt`, `community.general.*`), 2-space indent, no tabs.
- No `shell`/`command` unless unavoidable; if used, no untrusted interpolation, use `argv`/`creates`/`removes` carefully; never `curl | bash`.
- Always `no_log: true` on tasks touching secrets/passwords/keys; use `ansible.builtin.user` with `password` from validated var only.
- Distro branching via facts (`ansible_facts['os_family'] == 'Debian'` etc.); fail clearly on unsupported OS (`ansible.builtin.fail` with message).
- Task naming describes desired state; use handlers for service restarts; set `changed_when`/`failed_when` deliberately.
- Playbook risk metadata: `low` = read-only info; `medium` = software install/update; `high` = user/SSH/security changes; `critical` = SSH config or anything that can lock out/anonymize access.

## Security requirements
- Host-key checking always enabled in inventory/connection config; per-job `known_hosts` built from node fingerprints; no `StrictHostKeyChecking=no`.
- Scope: `hosts` limited to generated group of resolved targets; pass `--limit` accordingly; never `localhost` implicit.
- Secrets provided via runner env/extra vars at runtime only, never written into project copies or logs.
- `private_data_dir` is private per job (`0700`); remove SSH keys and temp inventory after completion/cancellation; exception-safe cleanup.
- Cancellation terminates runner process group; timeout kills and marks job failed.
- Log redaction before persistence; cap log size (`ALAM_JOB_LOG_MAX_BYTES`).
- No playbook disables SELinux/firewall without explicit documented, confirmed parameter and high/critical risk labeling.
- Playbook source path allow-list only; canonicalize and reject paths outside `ALAM_PLAYBOOK_DIR` and symlinks (SEC-T08).

## Testing requirements
- `ansible-lint` + `yamllint` + `--syntax-check` clean in CI.
- Lab verification matrix: Ubuntu 24.04 and Rocky/AlmaLinux 9 where supported; idempotency run (`changed=0`) recorded.
- Unit tests for parameter schemas (missing/extra/wrong type rejected — SEC-T10), inventory generation escaping/validation (SEC-T09), target limiting (SEC-T11), catalog sync hash/disable-default/path-bound rules.
- Fake execution backend tests for state machine; lab E2E for at least `system_info.yml`, `install_git.yml` before M4 exit.
- Cancellation/timeout tests with a mock/sleep task.

## Common mistakes
- Writing playbooks that are not idempotent or not distro-safe.
- Using `shell` with user-provided params or `curl | bash` installers.
- Enabling newly discovered playbooks automatically.
- Letting canceled runs keep running in background; not killing process group.
- Passing secrets on the command line (visible in `ps`) or in extra vars stored in DB/logs.
- Building `known_hosts` from `ssh-keyscan` without verifying against stored fingerprints.
- Forgetting `no_log: true`; leaking passwords in Ansible verbose output or error messages.
- Assuming `ansible` is installed locally — it must be a pinned dependency of the worker/backend.
- Running the worker as root; sharing one temp dir across concurrent jobs.

## Project-specific instructions
- Canonical catalog and playbook contract: `docs/ANSIBLE_AUTOMATION.md`.
- Planned path: `ansible/playbooks/<name>.yml`, `ansible/roles/`, `ansible/inventory/` (generated at runtime; do not commit real hosts), `ansible/ansible.cfg`.
- Worker integration: `ExecutionBackend` interface in `execution/`; implement `AnsibleRunnerBackend` with `ansible-runner`; tests use a fake backend.
- Job lifecycle states and audit events are in `docs/ANSIBLE_AUTOMATION.md` / `docs/SECURITY_ARCHITECTURE.md`; keep the state machine server-side and atomic.
- Anything not yet run on a real VM is `Not Yet Verified`; never mark a playbook verified without an actual lab run.
