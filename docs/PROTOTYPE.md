# ALAM working prototype scope

**Planned lab checkpoint, 2026-12-28.** Demonstrate a real, read-only round trip from one Ubuntu 24.04 Master to one Ubuntu 24.04 client. This checkpoint uses selected M1–M4 tasks. Full [D-01 acceptance](DECISION_LOG.md) still requires M1–M7.

## Design walkthrough

See [Dashboard and Server Details](DASHBOARD.md) for widget definitions, data sources and permission checks.

Open [ALAM.html](ALAM.html) locally in a browser. It runs offline. Four sample servers illustrate filters, charts and errors. Reload to reset jobs. The preview has no login, network connections or persistent storage.

1. On **Dashboard**, compare reachability and recent job outcomes. Search for `web` and select **web-01**.
2. On **Server Details**, inspect the endpoint, verified trust, latest sample and service state. Select **Run playbook → Run demo** to see the simulated result. **Terminal** explains the later M5 access check.
3. Open **Servers → Unreachable → web-02**. Missing measurements display a dash. Run the demo to inspect the failure. Open **Jobs** to compare both results.

## Smallest working build

| Step | Work from the [plan](DEVELOPMENT_PLAN.md) | Observable result |
|---|---|---|
| 1. Boot | M1 Django/DRF, React, PostgreSQL, Redis and Celery worker, local HTTPS | Health check passes. A real worker consumes a test job. |
| 2. Sign in | M2 Admin and Viewer, audit, login and logout | Admin can register a server. Viewer sees authorized data and receives 403 on mutations. |
| 3. Establish trust | M3 encrypted automation credential and D-11 host key verification | Admin independently checks the console fingerprint. A successful probe marks this node online. |
| 4. Read facts | M3 snapshot and dashboard, M4 allow-listed `system_info.yml` via Runner | One explicit target, no privilege escalation. Show queued, running and final result, time, OS, uptime, CPU, memory and disk. |
| 5. Verify | M4 job detail, redacted logs and audit | Reload after worker completion. PostgreSQL retains the job, actor, target, results and snapshot time. |

Use the React dashboard and detail layouts with real data. Show a latest sample until history exists. Show loading, empty inventory, unavailable metrics, stale timestamps and permission errors explicitly. Hide unavailable actions. Use a single manual refresh and one read-only playbook. Exclude browser SSH, scheduled polling, production installer, high-risk jobs, multi-node changes, AI and post-M7 features.

## Exit checks

- [ ] Compare snapshot values with the client at collection time. Run twice and confirm zero changed tasks. Record both job IDs and audit events.
- [ ] Reject an unverified or changed server key before credential authentication. Verify audit evidence and require re-verification.
- [ ] Disconnect the client. Confirm bounded failure and display last known facts with their timestamp. Never report success or zero usage on failure.
- [ ] Deny Viewer execution and requests for unregistered playbooks. Verify that no worker starts for these requests.
- [ ] Review responses, logs, audit events, temporary files and Redis payloads for secret leakage. Attach sanitized lab evidence and test results.

All checks remain open until the real lab build passes. The offline preview only validates interactions.
