# DATABASE DESIGN — ALAM

> **Status:** Planned schema proposal. No Django models, migrations, or SQL files exist in the repository.
> Target DBMS: PostgreSQL 16.x. All tables/columns below are design targets for Milestones 1–6.

---

## 1. Principles

1. **PostgreSQL is the source of truth** for users, nodes, playbooks, jobs, and audit records.
2. **No plaintext secrets in the database** — SSH private keys are encrypted (envelope encryption) before storage.
3. **Referential integrity** enforced by foreign keys; deletion behavior chosen explicitly (`PROTECT` for history-bearing relations).
4. **Migrations only** — schema changes via Django migrations, never manual DDL in production.
5. **Timestamps in UTC** (`created_at`, `updated_at`).
6. **Append-only audit** — audit rows are never updated or deleted by normal application code.
7. **JSONB** for extensible structured data (playbook parameter schemas, metric snapshots, audit metadata) where a fixed schema would be over-engineering.

---

## 2. Entity-relationship diagram

```mermaid
erDiagram
    USER ||--o{ AUDIT_EVENT : performs
    USER ||--o{ EXECUTION_JOB : creates
    ROLE ||--o{ USER : assigned_to

    NODE_GROUP ||--o{ NODE : contains
    SSH_CREDENTIAL ||--o| NODE : authenticates

    NODE ||--o{ JOB_TARGET : targeted_by
    NODE ||--o{ NODE_SNAPSHOT : snapshots

    PLAYBOOK ||--o{ EXECUTION_JOB : executed_as
    EXECUTION_JOB ||--|{ JOB_TARGET : has
    EXECUTION_JOB ||--o{ JOB_LOG : produces
    EXECUTION_JOB ||--o{ JOB_APPROVAL : may_require
    USER ||--o{ JOB_APPROVAL : decides

    USER {
        uuid id PK
        string username UK
        string email
        string password_hash
        string role_id FK
        bool is_active
        bool mfa_enabled
        string mfa_secret_encrypted
        datetime last_login_at
        datetime created_at
    }
    ROLE {
        string id PK
        string name UK
        json permissions
    }
    NODE_GROUP {
        uuid id PK
        string name UK
        string description
        datetime created_at
    }
    NODE {
        uuid id PK
        string name UK
        string hostname
        string ip_address
        int ssh_port
        string ssh_user
        uuid credential_id FK
        uuid group_id FK
        string os_family
        string os_distribution
        string os_version
        string ssh_host_key_fingerprint
        string status
        bool enabled
        jsonb tags
        datetime last_seen_at
        datetime created_at
        datetime updated_at
    }
    SSH_CREDENTIAL {
        uuid id PK
        string type
        bytes encrypted_private_key
        string key_fingerprint
        string key_comment
        int key_version
        datetime created_at
        datetime rotated_at
    }
    PLAYBOOK {
        uuid id PK
        string slug UK
        string name
        text description
        string relative_path
        int version
        string risk_level
        bool enabled
        jsonb parameter_schema
        jsonb supports_os
        datetime created_at
        datetime updated_at
    }
    EXECUTION_JOB {
        uuid id PK
        uuid playbook_id FK
        uuid created_by_id FK
        uuid approved_by_id FK
        string status
        jsonb params_redacted
        datetime created_at
        datetime started_at
        datetime finished_at
        text error_message
    }
    JOB_TARGET {
        uuid id PK
        uuid job_id FK
        uuid node_id FK
        string status
        int changed_count
        int failed_count
        bool unreachable
        text message
        datetime started_at
        datetime finished_at
    }
    JOB_LOG {
        bigint id PK
        uuid job_id FK
        uuid node_id FK
        string stream
        text content
        int sequence
        bool truncated
        datetime created_at
    }
    JOB_APPROVAL {
        uuid id PK
        uuid job_id FK
        uuid decided_by_id FK
        string decision
        text reason
        datetime created_at
    }
    NODE_SNAPSHOT {
        bigint id PK
        uuid node_id FK
        jsonb facts
        datetime collected_at
    }
    AUDIT_EVENT {
        bigint id PK
        uuid actor_id FK
        string action
        string target_type
        string target_id
        jsonb metadata
        string ip_address
        datetime created_at
    }
    NODE_METRIC {
        bigint id PK
        uuid node_id FK
        datetime collected_at
        numeric cpu_percent
        numeric load_1
        numeric load_5
        numeric load_15
        numeric memory_total_mb
        numeric memory_used_mb
        numeric memory_available_mb
        numeric disk_total_mb
        numeric disk_used_mb
        numeric uptime_seconds
        int process_count
        string os_name
        string os_version
        string kernel
        jsonb network
        jsonb services
        jsonb raw_facts
    }
    TERMINAL_POLICY {
        uuid id PK
        string name
        uuid role_id FK
        uuid node_id FK
        uuid node_group_id FK
        bool mfa_required
        bool approval_required
        int idle_timeout_seconds
        int max_session_seconds
        string transcript_mode
        int transcript_retention_days
        int concurrent_session_limit
        bool enabled
    }
    TERMINAL_SESSION {
        uuid id PK
        uuid node_id FK
        uuid user_id FK
        uuid policy_id FK
        string status
        datetime started_at
        datetime ended_at
        string close_reason
        string source_ip
        string remote_host
        string shell
        int idle_timeout_seconds
        int max_session_seconds
        string transcript_status
        uuid audit_record_id FK
    }
    TERMINAL_SESSION_EVENT {
        uuid id PK
        uuid terminal_session_id FK
        string event_type
        datetime occurred_at
        uuid actor_id FK
        string summary_redacted
        jsonb metadata
    }
```

> **Note:** `USER` uses a custom Django user model (or Django's default user extended with a role FK) — decide at M1 **before** the first migration (`AUTH_USER_MODEL` is hard to change later). `ROLE` may be implemented via Django `Group` + custom permissions or a dedicated `Role` model; the ER diagram shows the dedicated-model option.

---

## 3. Table-by-table design notes

### 3.1 User / Role (M2)

| Column / rule | Decision (proposed) |
|---|---|
| Auth user model | Custom user model extending `AbstractUser` with `role` FK; set at M1 |
| Password | Django's password hasher (Argon2 recommended; set `PASSWORD_HASHERS` at M1) |
| MFA | `mfa_enabled` + encrypted TOTP secret (encrypted with `ALAM_MASTER_KEY`, same envelope mechanism as SSH keys) |
| Role | `admin` / `operator` / `viewer` (see `AUTHENTICATION_AND_RBAC.md`) |
| Uniqueness | `username` and `email` unique (case-insensitive for username normalized) |
| Deactivation | `is_active=False` preferred over deletion for audit references; deletion only for never-used accounts |

### 3.2 NodeGroup / Node / SshCredential (M3)

| Rule | Detail |
|---|---|
| `Node.name` unique | Display/host alias; `hostname` need not be unique across groups but is recommended unique (revisit at M3) |
| `Node.ip_address` | Stored as string with validation (IPv4/IPv6) or `GenericIPAddressField` |
| `SshCredential.encrypted_private_key` | Ciphertext (bytea/text base64) produced by envelope encryption. **Never** selected into API serializers |
| Key rotation | New `SshCredential` row or increment `key_version` and re-encrypt; old ciphertext zeroized/overwritten; audit event |
| Delete credential | `PROTECT` if referenced by an enabled node |
| Delete node | `PROTECT` by `JobTarget` while active jobs exist; historical `JobTarget` retains `node_id` snapshot fields or `SET_NULL` + stored `node_name`/`node_ip` (choose at M3 to preserve history after node deletion) |
| `NodeSnapshot` | `facts` JSONB; retention policy (e.g., keep latest N or prune > 30 days) decided at M3/M6 |
| Tags | JSONB array of strings validated by serializer |

**Encryption envelope (proposed):**

```text
plaintext private_key
   └─ encrypt with data key (AES-256-GCM random per credential)
          ├─ store ciphertext + data-key-nonce in DB
          └─ wrap data key with ALAM_MASTER_KEY (env / secret manager)
```

The exact library (`cryptography` Fernet vs AES-GCM helper) is chosen at M3 and documented in `SECURITY_ARCHITECTURE.md`. `ALAM_MASTER_KEY` must be backed up separately.

### 3.3 Playbook (M4)

| Rule | Detail |
|---|---|
| `slug` unique | `^[a-z][a-z0-9_]*$` |
| `relative_path` | Must resolve within `ALAM_PLAYBOOK_DIR` (path traversal rejected and tested) |
| `version` | Integer incremented by catalog sync when file hash changes |
| `risk_level` | Enum `low|medium|high|critical`; drives approval requirement |
| `parameter_schema` | JSON Schema subset; validated on job creation |
| `enabled` | Default `false` on first discovery; admin enables |

### 3.4 ExecutionJob / JobTarget / JobLog (M4)

| Rule | Detail |
|---|---|
| State transition | Conditional UPDATE (`WHERE status='queued'`) to claim; DB check constraint on allowed statuses |
| `params_redacted` | Store parameters with secret fields replaced by `"***"`; never store plaintext secrets |
| `JobTarget` | Unique `(job_id, node_id)` |
| `JobLog` | Append-only; `sequence` ordering; `truncated` flag when cap reached; indexes on `(job_id, sequence)` |
| Retention | Configurable cleanup command (proposed): delete `JobLog` older than N days |
| Indexes | `ExecutionJob(status)`, `ExecutionJob(created_at)`, `ExecutionJob(playbook_id, created_at)` |

### 3.5 JobApproval (M6)

| Column | Detail |
|---|---|
| `decision` | `approved` / `rejected` |
| Only for jobs whose playbook `risk_level` is in `ALAM_APPROVAL_REQUIRED_RISK_LEVELS` |
| Decision is immutable; a rejected job cannot be re-approved — a new job must be created |

### 3.6 AuditEvent (M2)

| Column | Detail |
|---|---|
| `action` | Dotted verb, e.g., `auth.login.success`, `node.created`, `job.created`, `job.cancelled`, `credential.rotated` |
| `metadata` | JSONB, redacted; no secrets |
| Indexes | `(created_at)`, `(actor_id, created_at)`, `(target_type, target_id)` |
| Mutation | Denied at application level; optionally a DB trigger/permission to enforce append-only |
| Retention | `ALAM_AUDIT_RETENTION_DAYS` (proposal: 365 days) |

### 3.7 NodeMetric (Proposed M3)

| Column | Detail |
|---|---|
| `node_id` | FK to `Node` |
| `collected_at` | Timestamp of metric collection |
| `cpu_percent` | CPU usage as a percentage |
| `load_1`, `load_5`, `load_15` | System load averages for 1, 5, and 15 minutes |
| `memory_total_mb`, `memory_used_mb`, `memory_available_mb` | Memory statistics in MB |
| `disk_total_mb`, `disk_used_mb` | Disk usage statistics in MB |
| `uptime_seconds` | System uptime in seconds |
| `process_count` | Number of active processes |
| `os_name`, `os_version`, `kernel` | OS and kernel information |
| `network_json` | JSONB column for network-related metrics |
| `services_json` | JSONB column for service-related metrics |
| `raw_facts_json` | JSONB column for raw facts about the node |

### 3.8 TerminalPolicy / TerminalSession / TerminalSessionEvent (Proposed M3/M5/M6)

| Column | Detail |
|---|---|
| `TerminalPolicy` | Policy governing terminal session attributes and restrictions, linked to roles, nodes, or node groups |
| `TerminalSession` | Represents an active or historical terminal session, linked to a user, node, and policy |
| `TerminalSessionEvent` | Audit trail of significant events within a terminal session |

---

## 4. Full-text / search (later)

- Node search by name/hostname/IP uses standard indexes (`ILIKE` or trigram `pg_trgm` if needed).
- Job log search is out of scope for MVP (grep in downloaded/streamed logs later).

---

## 5. Migration strategy

1. M1 creates the project with the custom user model and initial migration.
2. Each milestone lands migrations with its feature (never a separate "big migration" later).
3. Expand-then-contract for breaking changes: add nullable column → backfill → switch code → drop old column (see `alam-database-engineering` skill).
4. Migrations are reviewed for lock impact on large tables (avoid long table locks; use concurrent index creation for big tables if needed).
5. CI runs `python manage.py makemigrations --check --dry-run` and applies migrations against a fresh PostgreSQL service container in tests.

---

## 6. Backup relationship

Database backup/restore is defined in `BACKUP_AND_RECOVERY.md`. Key point: `pg_dump` backups **do not** include `ALAM_MASTER_KEY`; restoring into a working system requires both the database dump and the matching master key. Without the key, `SshCredential` ciphertext is unrecoverable (re-enter keys).

---

## 7. Indexing summary (proposed)

| Table | Index | Purpose |
|---|---|---|
| `User` | unique `username`, unique `email` | Lookup / uniqueness |
| `Node` | `(status)`, `(group_id)`, `(enabled)` | Dashboard counts, filtering |
| `ExecutionJob` | `(status)`, `(created_at DESC)`, `(playbook_id, created_at)` | Listing, dashboards, reconciliation |
| `JobTarget` | unique `(job_id, node_id)`, `(node_id)` | Per-node job history |
| `JobLog` | `(job_id, sequence)` | Ordered log retrieval |
| `AuditEvent` | `(created_at DESC)`, `(actor_id, created_at)`, `(target_type, target_id)` | Audit queries |
| `NodeSnapshot` | `(node_id, collected_at DESC)` | Latest snapshot |
| `NodeMetric` | `(node_id, collected_at DESC)` | Latest metrics |
| `TerminalPolicy` | `(node_id, role_id, node_group_id)` | Policy lookup |
| `TerminalSession` | `(node_id, user_id, policy_id)` | Session lookup |
| `TerminalSessionEvent` | `(terminal_session_id, occurred_at)` | Event ordering |
```
