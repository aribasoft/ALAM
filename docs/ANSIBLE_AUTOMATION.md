# ANSIBLE AUTOMATION — ALAM

> **Status:** M4 is in review with `install_git`, `system_info` and `disk_report`. See [local verification](#11-local-verification). Nine more playbooks are planned for M5.
> Based on `README.md:47-88`, `README.md:210-216`, and `README.md:320-328`.

---

## 1. Purpose

This is the functional and safety specification for how ALAM turns a user's "one-click" request into an Ansible execution, and how results flow back to the dashboard. It defines the playbook catalog, the execution pipeline, and the security invariants the implementation must uphold.

---

## 2. Design rules (non-negotiable)

1. **Registered playbooks only.** Execution requests reference a `Playbook` record (UUID/id), never a filesystem path, never raw YAML, never a shell command.
2. **Parameter schemas.** Each registered playbook declares typed parameters. The API rejects unknown or invalid parameters.
3. **Inventory is generated.** Per-run inventory is produced from validated DB node fields into a private temp file. Hand-edited inventories are not used by the application.
4. **Host scoping.** Runner is invoked with a limit matching the job's resolved targets only.
5. **No arbitrary commands.** The API exposes no shell endpoint; playbooks must not contain `shell`/`command` tasks with untrusted interpolation.
6. **Isolation & timeout.** Each job runs in a dedicated process/working directory as an unprivileged worker user with a hard timeout and cancellable process group.
7. **Secrets never in CLI args or logs.** Passwords/secrets for playbooks (if ever needed) go through Ansible vault/`extra_vars` in a private file, marked `no_log`, never via command-line `-e` strings that appear in `ps`.
8. **Everything is audited and recorded.** Job state, per-host results, stdout/stderr (capped), actor, and timestamps.

---

## 3. Playbook library (three implemented, nine planned)

From `README.md:51-64` (names and descriptions are project intent; `install_git`, `system_info` and `disk_report` are implemented and the rest are **Planned**):

| Playbook file | Description | Risk | Proposed parameters |
|---|---|---|---|
| `install_lamp.yml` | Install Apache, MariaDB, PHP | High | `php_version?`, `mariadb_root_password` (secret, vaulted) |
| `install_nginx.yml` | Install and configure Nginx | Medium | `server_name?`, `tls_enabled?` |
| `install_docker.yml` | Install Docker Engine | Medium | `docker_users?` (list of existing users) |
| `update_system.yml` | Update Linux packages | Medium | none |
| `security_update.yml` | Apply security updates | Medium | none |
| `create_user.yml` | Create Linux users | High | `username`, `groups?`, `ssh_public_key?` |
| `disable_user.yml` | Disable Linux users | High | `username` |
| `configure_ssh.yml` | Configure SSH security | Critical (lockout risk) | `port?`, `permit_root_login: false`, `password_auth: false` |
| `install_git.yml` | Install Git | Low | none |
| `server_backup.yml` | Backup server configurations | Low/Medium | `backup_dir?`, `retention_days?` |
| `disk_report.yml` | Generate disk usage reports | Low | none |
| `system_info.yml` | Collect system information | Low | none |

**Risk levels** drive approval requirements (M6): `critical` and `high` playbooks require an approval step before execution.

### 3.1 Playbook layout (target)

```text
ansible/
├── ansible.cfg
├── inventory/            # dev-only examples; app generates per-run inventories
├── group_vars/
│   └── all.yml           # safe defaults (e.g., ansible_python_interpreter)
├── roles/                # shared reusable roles (e.g., common, nginx)
└── playbooks/
    ├── install_lamp.yml
    ├── install_nginx.yml
    ├── install_docker.yml
    ├── update_system.yml
    ├── security_update.yml
    ├── create_user.yml
    ├── disable_user.yml
    ├── configure_ssh.yml
    ├── install_git.yml
    ├── server_backup.yml
    ├── disk_report.yml
    └── system_info.yml
```

### 3.2 Playbook authoring standards (apply to every playbook)

- Start with `---`, descriptive `name`, target `hosts: all` (scoping is done by Runner limit, not by playbook host patterns).
- `become: true` only where required; default to least privilege.
- Use FQCN for modules (`ansible.builtin.apt`, `ansible.builtin.dnf`, `ansible.builtin.service`, `ansible.builtin.user`).
- Handle Debian and RHEL families explicitly (`when: ansible_os_family == 'Debian'` etc.) or fail with a clear message on unsupported distros.
- No `shell:`/`command:` unless unavoidable; then use `args.creates`/`chdir`, `changed_when`, and never interpolate untrusted variables into the command string.
- Mark tasks handling secrets with `no_log: true`.
- Idempotent: running twice must not break or duplicate configuration.
- `meta: end_play`/`fail` with clear messages on preconditions (e.g., unsupported OS).
- No internet `curl | bash` installers; use distro packages or official repositories with signed keys.
- Declare tags (`install`, `configure`, `verify`) consistently.
- Validate with `ansible-lint` and `yamllint` in CI (once configured).

### 3.3 Example skeleton (illustrative only — file does not exist)

```yaml
---
- name: Install Git
  hosts: all
  become: true
  gather_facts: true

  tasks:
    - name: Install git (Debian family)
      ansible.builtin.apt:
        name: git
        state: present
        update_cache: true
      when: ansible_os_family == 'Debian'

    - name: Install git (RHEL family)
      ansible.builtin.dnf:
        name: git
        state: present
      when: ansible_os_family == 'RedHat'

    - name: Verify git version
      ansible.builtin.command: git --version
      register: git_version
      changed_when: false

    - name: Show git version
      ansible.builtin.debug:
        var: git_version.stdout
```

---

## 4. Playbook registry (M4)

A `Playbook` record (see `DATABASE_DESIGN.md`) stores:

| Field | Notes |
|---|---|
| `slug` | Stable identifier, e.g. `install_git`; unique |
| `name`, `description` | Displayed in the dashboard |
| `relative_path` | Path **under** `ALAM_PLAYBOOK_DIR` only; validated to stay inside the root (no `..`, no absolute path) |
| `version` | Semantic/incremental version of the playbook file |
| `risk_level` | `low` / `medium` / `high` / `critical` |
| `parameter_schema` | JSON Schema (or typed field list) for accepted `extra_vars` |
| `enabled` | Admin toggle; disabled playbooks cannot run |
| `supports_os` | Optional list (`debian`, `rhel`) |

**Catalog sync:** a management command scans `ALAM_PLAYBOOK_DIR` and creates/updates `Playbook` rows; it never enables a newly discovered playbook automatically (admin reviews and enables). Removing a file disables the record but keeps historical jobs intact.

---

## 5. Execution pipeline

```mermaid
flowchart LR
    A["API: POST /api/v1/jobs/"] --> B{"RBAC: job:create?<br/>Playbook enabled?<br/>Params valid?"}
    B -- no --> B1["4xx error + audit"]
    B -- yes --> C["Resolve targets<br/>reject empty/disabled"]
    C --> P{"D-13 approval required?"}
    P -- no --> D["Commit queued job"]
    P -- yes --> A1["Require eligible independent Admin"]
    A1 --> A2["pending_approval"]
    A2 -- approved --> D
    A2 -- rejected --> X["rejected"]
    D --> E["Enqueue Celery task"]
    E --> F["Worker claims job<br/>queued → running"]
    F --> G["Build per-run inventory<br/>(0600 temp file)"]
    G --> H["Decrypt SSH keys to<br/>private temp dir"]
    H --> I["ansible-runner execute<br/>playbook + limit + timeout"]
    I --> J["Collect events, stdout, stderr<br/>per-host status"]
    J --> K["Persist logs (capped), status<br/>succ/failed/cancelled"]
    K --> L["Write audit event"]
```

### 5.1 Job state machine

```mermaid
stateDiagram-v2
    [*] --> queued: ungated
    [*] --> pending_approval: gated
    pending_approval --> queued: approved
    pending_approval --> rejected: denied
    pending_approval --> failed: invalidated
    pending_approval --> cancelled: withdrawn
    rejected --> [*]
    queued --> running: worker claims
    queued --> cancelled: cancel before start
    queued --> failed: validation/target error in worker
    running --> succeeded: all hosts ok
    running --> failed: any host failed / runner error
    running --> cancelling: cancel requested
    cancelling --> cancelled: process group terminated
    running --> failed: timeout exceeded
    succeeded --> [*]
    failed --> [*]
    cancelled --> [*]
```

- Follow [D-13](DECISION_LOG.md) for frozen requests and independent approval. Gated submissions are disabled until M6.
- All transitions are written with the actor/source (API, worker, beat reconciler) for auditability.
- Only one actor can move `queued` → `running` (atomic conditional update / `select_for_update`).

### 5.2 Ansible Runner invocation (target shape)

Implementation must call `ansible_runner.run(...)` as a Python API (not `os.system`), conceptually:

```python
# Illustrative target design — NOT implemented
result = ansible_runner.run(
    private_data_dir=job_private_dir,      # 0700, per-job
    playbook=playbook.relative_path,        # validated inside ALAM_PLAYBOOK_DIR
    inventory=generated_inventory_path,     # 0600, per-job
    limit=",".join(target_hostnames),       # resolved from DB
    extravars=validated_params,             # schema-checked
    timeout=settings.ALAM_JOB_TIMEOUT_SECONDS,
    quiet=True,
    rotate_artifacts=5,
)
```

- `extra_vars` are passed via a file option (`--extra-vars @file`) or Runner `extravars`, never through an interactive CLI string.
- Cancellation: monitor a cancellation flag stored in DB/Redis; terminate the runner process group; persist `cancelled`.
- Per-host results are derived from runner events (`runner_on_ok`, `runner_on_failed`, `runner_on_unreachable`, etc.) and stored on `JobTarget`.

---

## 6. Logs and results

| Data | Storage | Retention |
|---|---|---|
| Job summary (status, timestamps, actor, playbook, params sans secrets) | `ExecutionJob` | Default long (configurable) |
| Per-host status and changed/failed counts | `JobTarget` | Same |
| Raw stdout/stderr | `JobLog` rows or artifact files, capped at `ALAM_JOB_LOG_MAX_BYTES` | Default 30–90 days (proposal; decide in M4) |
| Structured events | `JobLog` JSON lines (optional) | Same |

**Redaction:** before persisting, run a redaction pass over captured output for configured secret patterns and known sensitive variable values; mark secret-using tasks `no_log` in playbooks as first line of defense.

---

## 7. Multi-node execution

- A job has 1..N `JobTarget` rows.
- Ansible executes across all targets in one run (`limit` = all targets), preserving per-host results.
- Default failure semantics: Ansible's default (continue to other hosts on failure); job final status `failed` if any target failed or unreachable.
- Dangerous operations (`configure_ssh.yml`, `disable_user.yml`) should default to sequential execution (`serial: 1` in playbook or Runner option) to limit blast radius — documented decision at M4.

---

## 8. Scheduled automation (M6+)

- `Schedule` model (planned) with cron-like schedule, playbook, targets, params, enabled, last_run, next_run.
- Celery beat enqueues executions; all safety rules and audit apply identically.
- Unique lock: one active job per `(schedule, target)` to avoid overlap.

---

## 9. Testing playbooks safely

- Develop and test against disposable VMs (Multipass/Vagrant) matching the supported OS matrix.
- `ansible-playbook --syntax-check` and `ansible-lint` in CI.
- Use `--check` (dry-run) where supported by the modules, understanding that some tasks cannot run in check mode.
- Molecule (optional, later) for role testing.
- Never point a developer workstation's test run at production inventory.

---

## 10. Acceptance criteria (M4/M5)

**M4 — Automation**
- [ ] Playbook catalog sync creates/updates records; path traversal is impossible by test.
- [ ] Executing a disabled/unknown playbook is rejected and audited.
- [ ] Invalid params are rejected per schema; secret params never appear in logs/API.
- [ ] Job lifecycle transitions are correct under worker crash (reconciler) and cancellation.
- [ ] Per-host stdout/stderr captured with size cap; job marked failed on any host failure.
- [ ] Ansible runs as an unprivileged OS user with timeout enforced.

**M5 — Software installation**
- [ ] `install_lamp.yml`, `install_nginx.yml`, `install_docker.yml`, `update_system.yml`, `security_update.yml`, `install_git.yml` implemented, idempotent, pass `ansible-lint`.
- [ ] Each verified on at least Ubuntu 24.04 and Rocky/AlmaLinux 9 (or explicit unsupported-distro failure).
- [ ] `create_user.yml`, `disable_user.yml`, `configure_ssh.yml`, `system_info.yml`, `disk_report.yml`, `server_backup.yml` implemented and verified.

---

## 11. Local verification

On 2026-12-28 the [automation tests](../backend/tests/test_automation.py) ran `install_git` twice against a disposable Ubuntu 24.04 container without Git. The first run reported one change and the second reported none. `system_info` and `disk_report` then ran with zero changes. The container listened only on loopback, and its host fingerprint came from the container console.

| Playbook | Job ID | Changed |
|---|---|---|
| install_git | 9dd83087-8c69-44a0-9826-405318ad73f7 | 1 |
| install_git | 32f35a00-d034-4a1f-a262-2769fb0fe88c | 0 |
| system_info | 7e6f6d5d-1ffb-483c-b5c4-a3ce872c1047 | 0 |
| disk_report | db0e4f4a-ed2e-4a87-93a3-1ad04cbd9e44 | 0 |

A separate browser run used the API, a Celery worker and the same container. An Admin registered the server, synced the catalog and enabled Install Git. An Operator launched it, watched it finish, then cancelled a second run. A Viewer could read jobs at 390 px but had no launch, cancel or catalog controls.

Automated tests cover path traversal and symlinks (SEC-T08), parameter rejection (SEC-T10), target limits (SEC-T11), log output shown as text (SEC-T13), and changes to the playbook, endpoint, credential, server or user before a job starts (SEC-T19). They also cover competing workers, partial failure, stale jobs, queue failure and the log size cap. Cancellation and timeout run real Ansible against an unresponsive server and confirm that no process or private file remains.

**Current limits**

- Job logs contain status changes and per-server totals. Raw Ansible output is not stored, which keeps secrets out of logs but means a failed task must be diagnosed on the server or by rerunning it.
- High and critical playbooks cannot run until M6 adds approvals.
- Stale job recovery needs Celery beat. Run `uv run celery -A config beat` from backend beside the worker.
- `install_git` does not refresh the package index. A server with no index needs `apt-get update` first.
- `install_git` is not yet verified on Rocky Linux or on a full VM.

To repeat the lab test, set M4_LAB_KEY to a disposable private key path, M4_PORT to the loopback SSH port and M3_FP_ubuntu to the console fingerprint. The client needs an alam account with passwordless sudo. Run `uv run pytest tests/test_automation.py -k install_lab` from backend. It is skipped when M4_LAB_KEY is absent.
