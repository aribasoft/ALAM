# LINUX SERVER MANAGEMENT — ALAM

> **Status:** Planned (Milestone 3 design). No node-management code exists in the repository.
> Based on `README.md:38-46`, `README.md:90-101`, and `README.md:137-162`.

---

## 1. Purpose

This document defines how ALAM represents, connects to, inventories, and collects information from managed Linux servers ("Client Nodes"). It is the functional specification for the `nodes` Django app (planned) and the node-facing playbooks.

---

## 2. Node model (conceptual)

See `DATABASE_DESIGN.md` for columns. A **Node** is a registered Linux server with:

| Field group | Fields (proposed) | Validation rules |
|---|---|---|
| Identity | `name` (unique label), `hostname` (FQDN or short name) | `name` 1–100 chars, unique; `hostname` valid DNS label(s), no whitespace/newlines |
| Network | `ip_address` (IPv4/IPv6), `ssh_port` (default 22) | Valid IP; port 1–65535 |
| OS | `os_family` (`debian`/`rhel`/`unknown`), `os_distribution`, `os_version` | Filled by inventory collection; user can pre-set `os_family` |
| Access | Automation `ssh_user` and purpose-specific encrypted credentials per D-11 | `ssh_user` POSIX username regex `^[a-z_][a-z0-9_-]*$` |
| State | `status` (`unknown`/`online`/`offline`/`unreachable`), `last_seen_at`, `last_error` | Set by health/connection checks |
| Organization | `group` (FK `NodeGroup`, nullable), `tags` (list), `enabled` (bool) | |
| Host key | `host_key_status` and verified `HostKeyRevision` history | Recorded at registration/verification; mismatch → block |

**Inventory safety (critical):** all fields that flow into Ansible inventory must be validated server-side against strict patterns. Newlines, spaces, `=` and `#` are rejected in identifiers to prevent inventory injection.

---

## 3. SSH connectivity

### 3.1 Authentication

- Key-based only (ed25519 recommended; RSA/ECDSA accepted if configured).
- A private key is submitted **once** at node creation/credential update, encrypted at rest with `ALAM_MASTER_KEY`, and is **write-only** over the API (never returned; only a fingerprint/comment is shown).
- Optional per-node passphrase is not supported in MVP (documented limitation) or stored encrypted if added later.

### 3.2 Host-key verification (planned, mandatory)

1. Collect the full host public key without authenticating. An Admin compares its fingerprint against an independent console or provisioning record and confirms the matching candidate.
2. Pin the verified algorithm and public key to the endpoint and port. Generate per-job `known_hosts` from this record and use `StrictHostKeyChecking=yes`.
3. On mismatch: connection is refused, node marked `unreachable`, and an audit event + dashboard alert is raised.

> See D-11 in [Decision Log](DECISION_LOG.md) for rotation and separate terminal credentials.

### 3.3 Connection test flow

```mermaid
sequenceDiagram
    actor O as Operator
    participant API
    participant W as Worker (SSH probe)
    participant N as Node
    O->>API: POST /api/v1/nodes/{id}/test-connection/
    API->>W: enqueue probe (timeout ALAM_SSH_CONNECT_TIMEOUT)
    W->>N: TCP connect + host key check + SSH auth
    N-->>W: banner, fingerprint, auth result
    W->>API: update node status, last_error, last_seen_at
    API-->>O: result {status, latency_ms, error?}
```

Checks performed by the probe:

1. TCP reachability on `ssh_port`.
2. Verify the pinned host key.
3. Authenticate with the scoped automation credential.
4. `python3 --version` present (Ansible requirement) — optional warning.
5. Sudo availability check (e.g., `sudo -n true`) — warning if passwordless sudo unavailable.

---

## 4. Inventory collection

"Collect system info" is implemented as **read-only Ansible playbooks** (`system_info.yml`, `disk_report.yml` — planned in `ansible/playbooks/`), not ad-hoc SSH commands.

| Fact | Source (Ansible) | Stored in |
|---|---|---|
| OS family / distribution / version | `ansible_facts['distribution']`, `distribution_version`, `ansible_os_family` | `Node` + latest inventory snapshot |
| Kernel, architecture | `ansible_kernel`, `ansible_architecture` | snapshot |
| CPU cores / model | `ansible_processor_vcpus`, processor facts | snapshot |
| Memory total/available | `ansible_memtotal_mb`, `ansible_memfree_mb` | snapshot |
| Disk usage | `ansible_mounts` (`disk_report.yml`) | snapshot |
| Uptime | `ansible_facts['uptime_seconds']` or `ansible_uptime_seconds` | snapshot |
| Network interfaces / addresses | `ansible_interfaces`, `ansible_default_ipv4` | snapshot |
| Running services | `systemd`/`service_facts` | snapshot (M3/M6) |

> **Status:** Planned. Fact names are standard Ansible facts; verify availability per distribution during M3. Result storage: a `NodeInventorySnapshot` JSON record (or `Node.metrics` JSONB) is proposed in `DATABASE_DESIGN.md`.

**Refresh triggers:**
- On demand ("Refresh info" button → job).
- Periodic Celery beat schedule (e.g., every 5–15 minutes by default; configurable) — M6.

---

## 5. Node lifecycle

```mermaid
stateDiagram-v2
    [*] --> registered: create node
    registered --> verified: connection test OK + host key confirmed
    registered --> unreachable: connection test fails
    verified --> online: health check OK
    online --> offline: health check fails > threshold
    offline --> online: health check OK
    unreachable --> verified: test OK
    online --> disabled: operator disables
    verified --> disabled: operator disables
    disabled --> verified: operator enables
    online --> [*]: delete (blocked if running jobs)
```

- **Delete** is blocked while a job referencing the node is `queued`/`running`.
- **Disable** removes the node from selectable targets; does not delete history (audit retention).

---

## 6. Groups and tags

- **NodeGroup:** named, unique; used for targeting multi-node jobs (`group:web`). Flat (no nesting) in MVP; nesting is a later extension.
- **Tags:** free-form labels for filtering; validated (`^[a-z0-9][a-z0-9._-]*$`).
- **Target resolution for a job:** explicit node IDs ∪ nodes in selected groups; disabled nodes are excluded; deduplicated.

---

## 7. Health & metrics (M3 minimal, M6 extended)

| Signal | How (planned) | Interval |
|---|---|---|
| Reachability | SSH probe via worker | On demand; periodic in M6 |
| CPU / RAM / disk | `system_info.yml` / `disk_report.yml` facts | On demand; periodic in M6 |
| Uptime, OS | Facts | On demand; periodic in M6 |
| Service status | `service_facts` playbook | On demand (M6) |

Dashboard widgets (`README.md:31-36`): total nodes, online/offline counts, CPU/RAM/disk utilization, recent jobs, success/fail stats — all computed from DB state.

---

## 8. Security requirements for node management

1. **No plaintext SSH keys** in DB, logs, API responses, or job output.
2. **Key material write-only** through the API; replacement supports rotation without deleting the node.
3. **Host-key verification** mandatory (see §3.2).
4. **Least privilege** on nodes: dedicated `alam` user + scoped sudo (see `SECURITY_CHECKLIST.md`).
5. **Input validation** for every field that reaches inventory generation.
6. **Audit** every create/update/delete/test/collect action.
7. **No shell command execution** from node fields (hostname/IP are data, never concatenated into local shell strings).

---

## 9. Acceptance criteria (Milestone 3)

- [ ] Operator can create, edit, disable, delete a node; API rejects invalid IP/hostname/port with clear errors.
- [ ] Private key is never present in any API response or log (verified by test).
- [ ] Connection test returns success/failure with latency and a useful error message within the configured timeout.
- [ ] Host-key mismatch blocks the connection and is audited.
- [ ] Inventory collection stores OS, CPU, RAM, disk, uptime for Ubuntu and at least one RHEL-family host.
- [ ] Groups/tags can be assigned and used to resolve targets.
- [ ] Dashboard shows accurate total/online/offline counts from stored state.

Testing detail: `TESTING_STRATEGY.md`.
