# ALAM dashboard and server details

**M3 Servers is available at /nodes.** Open the [interactive preview](ALAM.html) locally to explore the layout. It uses four sample servers and simulated jobs. The [working prototype](PROTOTYPE.md) targets one real Ubuntu client. The offline preview is independent of the React application.

The dashboard helps an administrator answer three questions. Which servers need attention? How recent are their measurements? What happened during the last automation run?

## Walk through the preview

1. On **Dashboard**, search for `web`. Both web servers appear. Select **web-01** to open Server Details.
2. Choose **Run playbook → Run demo**. Review the simulated read-only result.
3. Open **Servers**, filter by **Unreachable** and select **web-02**. Its resource values are unavailable. Run the same demo to see the SSH timeout.
4. Open **Jobs** to compare the results. Reload to reset the sample data. **Terminal** explains the access check without collecting credentials.

## Layout and navigation

```text
             Dashboard                             Server Details
 ┌───────────────────────────────────┐   ┌─────────────────────────────────┐
 │ Overview              See servers │   │ Server name · IP · status       │
 │ Server counts      Job outcomes   │   │ Refresh facts     Run playbook  │
 │ Resource usage     Recent jobs    │   │ CPU   Memory   Disk   Uptime    │
 │ Search             Status filter  │ → │ Latest sample     SSH trust     │
 │ Server   Status   OS   CPU RAM Disk│   │ OS and services   Latest job    │
 └───────────────────────────────────┘   └─────────────────────────────────┘
```

- **Dashboard** summarizes all servers the user can access. Search and status filters affect only the inventory rows. Keep the scope visible when filtering.
- **Servers** lists the full authorized inventory. Open details by immutable node ID in the application. Preserve search, status, page and keyboard focus when returning.
- **Jobs** opens execution history. Selecting a job opens its status, target results and redacted logs. A failed job opens the same detail view as a successful job.

## Dashboard data contract

All routes below are relative to `/api/v1/`. Read stored state on page load. Loading a page, changing a filter or refreshing the browser must never initiate SSH or launch a job.

| Widget | Source | Display rule |
|---|---|---|
| Server counts | `GET dashboard/summary/` | Show `total_nodes`, `online`, `offline` and `unreachable`. Surface unknown status separately. |
| Job outcomes | `jobs_by_status` in the summary | Show succeeded and failed counts for the same authorized scope. Keep running, cancelled, rejected and pending jobs separate. |
| Recent jobs | `recent_jobs` in the summary | Show the latest three by creation time with playbook, target or target count, time and status. Link to full history. |
| Server inventory | `GET nodes/` | Use `search`, `status`, `page` and `page_size`. Default to 25 rows. Reset to page 1 after a filter change. |
| Resource readings | `GET nodes/{id}/metrics/` | Show available percentages and `collected_at` for the selected server. Keep CPU, memory and disk independent. |
| Notifications (M6) | `GET notifications/` | Show the signed-in user's notifications. Keep alerts separate from job history. |

### Counting rules and API gaps

- Use scope-wide counts from the server. Never infer totals from the current page. If the four node states form an exhaustive partition, unknown equals `total_nodes − online − offline − unreachable`. Treat a negative remainder as inconsistent data. For example, 12 total with 8 online, 1 offline and 2 unreachable leaves 1 unknown.
- Keep **disabled** separate from health. Report the last recorded status and disable execution. A server without a probe result is **unknown**. A failed connection or trust check can be **unreachable**. Only the monitoring policy sets **offline** after its failure threshold.
- For M3, show job widgets as unavailable until job data exists. For M4, use counts over retained authorized jobs unless the API supplies a time window. Do not label them “last hour” or calculate totals from the three recent rows.
- The current [OpenAPI draft](OPENAPI.yaml) has no bulk snapshot fields in `NodePage` and no history series in `Dashboard`. The prototype can read one selected node. For larger fleets, add a bounded summary for visible IDs or use scoped M6 `GET metrics/` pages. Avoid a request per row. Until data is available, omit those columns.
- The preview's trend charts are illustrative. Use a timestamped latest reading in the prototype. Enable charts only when a history source supplies real samples, units, interval and time range. Never draw a trend from one reading. See [monitoring](MONITORING_AND_LOGGING.md).

## Server Details

Show the name, address, reachability, enabled state, host-key status and SSH port from `GET nodes/{id}/`. Use the latest snapshot for OS, uptime, utilization and service names. Display the time zone alongside the timestamp. The current snapshot does not specify hardware capacities or individual service states. Omit those details until the API provides them.

| Action | Request | Expected behavior |
|---|---|---|
| Test connection | `POST nodes/{id}/test-connection/` | Follow `probe_id` using `GET probes/{id}/`. Display the final checks and update stored status. |
| Refresh facts | `POST nodes/{id}/collect-info/` | Follow the returned job. On success reload the snapshot. On failure preserve the prior sample with its original time. |
| Run playbook | `POST jobs/` | Review the exact target, playbook, risk and redacted parameters. The prototype offers only `system_info.yml`. |
| Latest job | `GET jobs/?node={id}&page_size=1` | Open `GET jobs/{id}/` and page through `GET jobs/{id}/logs/`. Render output as plain text. |
| Terminal (M5) | `POST nodes/{id}/terminal/sessions/` | Require fresh MFA, independent host verification and a separate restricted identity. Follow the [socket protocol](WEBSOCKET_EVENTS.md). |

Generate one idempotency key for each deliberate probe, collection or job submission. Disable duplicate clicks while pending. Reuse the same key for an uncertain retry. Follow [API security rules](API_SECURITY.md). A pending approval is awaiting review. A queued job has yet to start. Refresh the result until a terminal state is reached, then stop polling.

## Permissions and failure handling

The server enforces the [permission matrix](API_PERMISSION_MATRIX.md). The UI uses the signed-in user's grants and current resource policy.

- **Viewer** can inspect authorized inventory, measurements and jobs. Hide mutation and terminal controls.
- **Operator** can probe, refresh and run permitted playbooks. Terminal actions require explicit grants. **Admin** verifies trust and provisions terminal credentials. Neither role may bypass MFA or approve its own job.
- **Unverified or changed host key** blocks SSH actions. Show an explanation and offer independent verification only to authorized Admins. Never offer a trust bypass.
- **No servers** shows registration to eligible users. **No matches** offers Clear filters. A loading panel uses a placeholder. A failed panel offers a local retry while other panels remain usable.
- **Missing sample** displays “Unavailable” or a dash. A measured zero displays `0%`. Show the last successful collection time on every retained sample. Mark it stale after collection failure or when a configured freshness budget expires. Manual-only mode shows the timestamp without promising live data.
- **Expired or revoked access** clears restricted cached content and stops polling. Respect `Retry-After` on throttling. Show a safe message and request ID on other failures. See the [error catalog](API_ERROR_CODES.md).

## Delivery and acceptance

| Phase | Check |
|---|---|
| M3 · M3-T09 to M3-T13 | Register one node, verify trust and collect facts. Compare displayed measurements and timestamp to its snapshot. Test unknown, zero, missing and stale readings. |
| M4 · M4-T09 to M4-T13 | Run a read-only job and inspect per-target results. A failed job must not increase the success count. Reload and verify persistence. |
| M5 · M5-T16 to M5-T19 | Test terminal denial, step-up, expiry and disconnect. Confirm no ticket or credential appears in URLs, logs or saved UI state. |
| M6 · monitoring and governance | Check status transitions, scoped notifications and independent approval. Verify no self-approval control is available. |

Test the layout at 390, 1024 and 1440 pixels. Keep server identity and status readable on narrow screens. Confine horizontal scrolling to the inventory table. Give filters visible or accessible names, support keyboard navigation and dialog focus return, and pair color with status text. Verify restricted node names never leak through counts, search, recent jobs or cached responses.

These are acceptance criteria for the planned application. See the [development plan](DEVELOPMENT_PLAN.md) and [lab exit checks](PROTOTYPE.md#exit-checks).
