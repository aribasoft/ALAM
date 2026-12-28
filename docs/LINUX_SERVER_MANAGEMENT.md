# LINUX SERVER MANAGEMENT — ALAM

> **Status:** M3 implemented locally and awaiting review. See [verification](#local-verification).
> Based on `README.md:38-46`, `README.md:90-101`, and `README.md:137-162`.

---

## 1. Purpose

This document defines how ALAM represents, connects to, inventories, and collects information from managed Linux servers ("Client Nodes"). It is the functional specification for the `nodes` [Django app](../backend/nodes/) and the node-facing playbooks.

---

## 2. Node model (conceptual)

See `DATABASE_DESIGN.md` for columns. A **Node** is a registered Linux server with:

| Field group | Fields (proposed) | Validation rules |
|---|---|---|
| Identity | `name` (unique label), `hostname` (FQDN or short name) | `name` 1–100 chars, unique; `hostname` valid DNS label(s), no whitespace/newlines |
| Network | `ip_address` (IPv4/IPv6), `ssh_port` (default 22) | Valid IP; port 1–65535 |
| OS | `os_family` (`debian`/`rhel`/`unknown`), `os_distribution`, `os_version` | Filled by inventory collection; family is derived from collected facts |
| Access | Automation `ssh_user` and purpose-specific encrypted credentials per D-11 | `ssh_user` POSIX username regex `^[a-z_][a-z0-9_-]*$` |
| State | `status` (`unknown`/`online`/`offline`/`unreachable`), `last_seen_at`, `last_error` | Set by health/connection checks |
| Organization | `group` (FK `NodeGroup`, nullable), `tags` (list), `enabled` (bool) | |
| Host key | `host_key_status` and verified `HostKeyRevision` history | Recorded at registration/verification; mismatch → block |

**Inventory safety (critical):** all fields that flow into Ansible inventory must be validated server-side against strict patterns. Newlines, spaces, `=` and `#` are rejected in identifiers to prevent inventory injection.

---

## 3. SSH connectivity

### 3.1 Authentication

- Key-based only (unencrypted Ed25519 in OpenSSH format).
- A private key is submitted **once** at node creation/credential update, encrypted at rest with `ALAM_MASTER_KEY`, and is **write-only** over the API (never returned; only a fingerprint/comment is shown).
- Optional per-node passphrase is not supported in MVP (documented limitation) or stored encrypted if added later.

### 3.2 Host-key verification (mandatory)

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
    API-->>O: 202 probe_id
    O->>API: GET /api/v1/probes/{id}/
```

Checks performed by the probe:

1. TCP reachability on `ssh_port`.
2. Verify the pinned host key.
3. Authenticate with the scoped automation credential.
4. `python3 --version` present (Ansible requirement) — optional warning.
5. Sudo availability check (e.g., `sudo -n true`) — warning if passwordless sudo unavailable.

---

## 4. Inventory collection

"Collect system info" is implemented as **read-only Ansible playbooks** (`system_info.yml`, `disk_report.yml` in `ansible/playbooks/`), not ad-hoc SSH commands.

| Fact | Source (Ansible) | Stored in |
|---|---|---|
| OS family / distribution / version | `ansible_facts['distribution']`, `distribution_version`, `ansible_os_family` | `Node` + latest inventory snapshot |
| Kernel, architecture | `ansible_kernel`, `ansible_architecture` | snapshot |
| CPU cores / model | `ansible_processor_vcpus`, processor facts | snapshot |
| Memory total/available | `ansible_memtotal_mb`, `ansible_memfree_mb` | snapshot |
| Disk usage | `shutil.disk_usage` (`disk_report.yml`) | snapshot |
| Uptime | `ansible_facts['uptime_seconds']` or `ansible_uptime_seconds` | snapshot |
| Network interfaces / addresses | `ansible_interfaces`, `ansible_default_ipv4` | snapshot |
| Running services | `systemd`/`service_facts` | snapshot (M3/M6) |

> Each successful collection writes a NodeSnapshot. CPU measures two /proc/stat samples 500 ms apart. Memory uses MemAvailable and MemTotal from /proc/meminfo. Disk measures used bytes divided by total bytes on the root filesystem. Service discovery depends on the client service manager.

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

- [x] Operator can create, edit, disable, delete a node; API rejects invalid IP/hostname/port with clear errors.
- [x] Private key is never present in any API response or log (verified by test).
- [x] Connection test returns success/failure with latency and a useful error message within the configured timeout.
- [x] Host-key mismatch blocks the connection and is audited.
- [x] Inventory collection stores OS, CPU, RAM, disk, uptime for Ubuntu and at least one RHEL-family host.
- [x] Groups/tags can be assigned and used to resolve targets.
- [x] Dashboard shows accurate total/online/offline counts from stored state.

Testing detail: `TESTING_STRATEGY.md`.


## Local verification

On 2026-12-28 the [backend tests](../backend/tests/test_nodes.py) used two disposable Docker clients with loopback-only OpenSSH ports, a dedicated unprivileged account, independent console fingerprints and a temporary Ed25519 key. Each target passed authentication and two read-only runs with zero reported changes. Each run created a distinct stored snapshot. The tests invoked the Celery task in process against the test database. Dispatch after commit and a real worker smoke test are separate checks.

| Container | Operation ID | UTC | CPU | Memory | Root disk | Uptime (s) |
|---|---|---|---|---|---|---|
| Ubuntu 24.04 | 8652aaf3-2bce-444d-84be-8be721cd6f83 | 09:48:50 | 55.67% | 80.24% | 71.86% | 16818 |
| Ubuntu 24.04 | 81158b30-4dd4-4622-80bf-5fe5b17822d9 | 09:48:59 | 55.1% | 75.98% | 71.86% | 16827 |
| Rocky Linux 10.3 | e2e524f7-9300-4ceb-b2fd-9e058b89b31c | 09:49:07 | 43.81% | 76.53% | 71.86% | 16836 |
| Rocky Linux 10.3 | bf4cc75c-cb58-4119-99e8-3283c8dc6e20 | 09:49:14 | 19.07% | 74.49% | 71.86% | 16842 |

These containers share a kernel and underlying storage. CPU, memory and uptime reflect the exposed proc filesystem. Full VM and production behavior remain unverified. To repeat the optional lab cases, supply M3_LAB_KEY as a disposable private key path, M3_PORT_ubuntu and M3_PORT_rocky as loopback ports, and M3_FP_ubuntu and M3_FP_rocky from independent console records. Use the alam account and run `uv run pytest tests/test_nodes.py` from backend. The lab cases skip when M3_LAB_KEY is absent.

The [Servers page](../frontend/src/Nodes.tsx) was checked at 390, 1024 and 1440 px with mocked API data. [Component tests](../frontend/src/Nodes.test.tsx) cover keyboard focus, form constraints, key handling, zero and missing data, stale readings and disabled status. Automated tests also cover permission denial, duplicate submissions, failed trust checks before authentication, encryption, rotation, endpoint changes and preserving the previous snapshot on failure.

### Operator workflow

Open Servers and select Add server. Use the client IP for the SSH connection. Supply a dedicated account and key whose public half is installed on the client. An Admin selects Discover host key and enters the SHA256 fingerprint from an independent console. Each discovery replaces the previous candidate and expires after ten minutes. Test connection, then select Collect system info. The worker executes only the bundled system_info playbook including disk_report. No privilege escalation is requested for collection. The separate probe checks passwordless sudo availability.

Server details poll collection_status during a refresh. A sample is stale after 15 minutes or a failed refresh. A host change hides samples from the previous endpoint. A missing service list means the service manager supplied no data. The API reserves idempotency keys for 24 hours and blocks concurrent operations on the same node. Collection runs as a job, and a server with an active job cannot be deleted. Browser terminal access remains deferred to M5.

### Offline master key rotation

Stop API and workers, back up the database and retain the existing key for rollback. Supply the current ALAM_MASTER_KEY and a fresh ALAM_NEW_MASTER_KEY through the secret environment, each encoded as 64 hexadecimal characters. From backend run `uv run python manage.py rotate_master_key`. This transaction verifies and rewraps SSH and MFA data keys together. On success switch all services to the new ALAM_MASTER_KEY, remove ALAM_NEW_MASTER_KEY and restart. On error the database rolls back and services continue to require the original key.
