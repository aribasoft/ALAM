# REST endpoint matrix

M1–M3 implemented locally. Later stages planned. Paths are relative to `/api/v1`. OPS and Future items follow M7. A dash means no JSON body. See [errors](API_ERROR_CODES.md) and [permissions](API_PERMISSION_MATRIX.md).

| Stage | Method and path | Operation | Request | Success |
|---|---|---|---|---|
| M1 | `GET /health/` | Check liveness | — | 200 Health |
| M1 | `GET /health/ready/` | Check database and Redis readiness | — | 200 Health |
| M1 | `GET /meta/` | Read version and flags | — | 200 Meta |
| M2 | `GET /auth/csrf/` | Obtain CSRF cookie and matching header value | — | 200 Csrf |
| M2 | `GET /auth/register/` | Check first Admin registration availability | — | 200 RegistrationStatus |
| M2 | `POST /auth/register/` | Register the first Admin with the server code | RegistrationInput | 201 User |
| M2 | `POST /auth/forgot-password/` | Request a password reset email | ForgotPassword | 202 — |
| M2 | `POST /auth/reset-password/` | Consume the reset link and revoke sessions | ResetInput | 204 — |
| M2 | `POST /auth/mfa/recovery-codes/` | Replace recovery codes after reauthentication | FactorChange | 200 Recovery |
| M2 | `POST /auth/mfa/disable/` | Disable MFA and revoke sessions after reauthentication | FactorChange | 204 — |
| M2 | `POST /auth/token/` | Sign in with optional MFA | Login | 200 Access |
| M2 | `POST /auth/token/refresh/` | Rotate refresh cookie | — | 200 Refresh |
| M2 | `POST /auth/logout/` | Revoke login and clear cookie | — | 204 — |
| M2 | `GET /auth/me/` | Read own profile and grants | — | 200 User |
| M2 | `POST /auth/mfa/setup/` | Start own TOTP enrollment | — | 200 Enrollment |
| M2 | `POST /auth/mfa/verify/` | Confirm enrollment once | Otp | 200 Recovery |
| M2 | `POST /auth/mfa/step-up/` | Verify fresh TOTP for this login | Otp | 200 Verified |
| M2 | `GET /users/` | List users | — | 200 UserPage |
| M2 | `POST /users/` | Create user | NewUser | 201 User |
| M2 | `GET /users/{id}/` | Read user | — | 200 User |
| M2 | `PATCH /users/{id}/` | Change role or active state | UserPatch | 200 User |
| M2 | `DELETE /users/{id}/` | Deactivate user | — | 204 — |
| M2 | `POST /users/{id}/set-password/` | Force password change at next login | Password | 204 — |
| M2 | `POST /auth/change-email/` | Change recovery email and invalidate sessions | EmailChange | 204 — |
| M2 | `POST /auth/change-password/` | Change own password and invalidate sessions | PasswordChange | 204 — |
| M2 | `GET /roles/` | List roles and permissions | — | 200 RolePage |
| M2 | `GET /audit-events/` | Search audit records | — | 200 AuditPage |
| M3 | `GET /nodes/` | List authorized servers | — | 200 NodePage |
| M3 | `POST /nodes/` | Register an unverified server | NewNode | 201 Node |
| M3 | `GET /nodes/{id}/` | Read server metadata | — | 200 Node |
| M3 | `PATCH /nodes/{id}/` | Update metadata and invalidate changed endpoints | NodePatch | 200 Node |
| M3 | `DELETE /nodes/{id}/` | Delete a server without active jobs | — | 204 — |
| M3 | `POST /nodes/{id}/credentials/` | Rotate automation identity | Credential | 204 — |
| M3 | `POST /nodes/{id}/host-key/discover/` | Collect candidate without authentication | — | 200 Candidate |
| M3 | `POST /nodes/{id}/host-key/confirm/` | Confirm independent fingerprint | Trust | 200 Node |
| M3 | `POST /nodes/{id}/test-connection/` | Queue SSH probe | — | 202 Probe |
| M3 | `GET /probes/{id}/` | Read scoped probe status or result | — | 200 ProbeState |
| M3 | `POST /nodes/{id}/collect-info/` | Collect read-only facts | — | 202 Job |
| M3 | `GET /nodes/{id}/metrics/` | Read latest snapshot | — | 200 Snapshot |
| M3 | `GET /node-groups/` | List groups | — | 200 GroupPage |
| M3 | `POST /node-groups/` | Create group | GroupName | 201 Group |
| M3 | `PATCH /node-groups/{id}/` | Rename group | GroupName | 200 Group |
| M3 | `DELETE /node-groups/{id}/` | Remove group | — | 204 — |
| M3 | `GET /dashboard/summary/` | Read scoped dashboard summary | — | 200 Dashboard |
| M4 | `GET /playbooks/` | Browse playbooks | — | 200 CatalogEntryPage |
| M4 | `POST /playbooks/sync/` | Sync registered catalog directory | — | 200 CatalogSync |
| M4 | `GET /playbooks/{slug}/` | Read schema and risk | — | 200 CatalogEntry |
| M4 | `PATCH /playbooks/{slug}/` | Update catalog metadata | CatalogPatch | 200 CatalogEntry |
| M4 | `GET /jobs/` | Search jobs | — | 200 JobPage |
| M4 | `POST /jobs/` | Submit a frozen execution request | Launch | 201 Job |
| M4 | `GET /jobs/{id}/` | Read job and target results | — | 200 Job |
| M4 | `POST /jobs/{id}/cancel/` | Cancel an eligible job | — | 200 Job |
| M4 | `GET /jobs/{id}/logs/` | Page redacted job output | — | 200 LogPage |
| M5 | `POST /nodes/{id}/terminal-credentials/` | Set distinct restricted terminal identity | TerminalCredential | 204 — |
| M5 | `POST /nodes/{id}/terminal/sessions/` | Issue single-use ticket after fresh MFA | — | 201 Ticket |
| M5 | `GET /nodes/{id}/terminal/sessions/` | List own sessions or all with session_read_all | — | 200 SessionPage |
| M5 | `GET /terminal/sessions/{id}/` | Read own metadata or all with session_read_all | — | 200 Session |
| M5 | `POST /terminal/sessions/{id}/close/` | Close own terminal | — | 204 — |
| M5 | `POST /terminal/sessions/{id}/revoke/` | Revoke terminal and disconnect | Reason | 204 — |
| M6 | `POST /jobs/{id}/approve/` | Approve exact request revision | Decision | 200 Job |
| M6 | `POST /jobs/{id}/reject/` | Reject exact request revision | Decision | 200 Job |
| M6 | `GET /metrics/` | Read authorized snapshots | — | 200 SnapshotPage |
| M6 | `GET /notifications/` | List own notifications | — | 200 NoticePage |
| OPS-01 | `POST /nodes/import/` | Preview CSV and report invalid rows | ImportPreview | 200 Preview |
| OPS-01 | `POST /nodes/import/confirm/` | Register selected valid rows as unverified | ConfirmImport | 201 Imported |
| OPS-03 | `GET /nodes/{id}/services/` | List service states | — | 200 ServicePage |
| OPS-03 | `POST /nodes/{id}/services/` | Submit catalog service change | ServiceChange | 201 Job |
| OPS-04 | `GET /nodes/{id}/packages/` | List installed versions and available updates | — | 200 PackagePage |
| OPS-04 | `POST /nodes/{id}/packages/` | Submit selected eligible updates | PackageChange | 201 Job |
| OPS-05 | `GET /schedules/` | List schedules | — | 200 SchedulePage |
| OPS-05 | `POST /schedules/` | Create schedule | ScheduleInput | 201 Schedule |
| OPS-05 | `PATCH /schedules/{id}/` | Enable or pause schedule | Toggle | 200 Schedule |
| OPS-05 | `DELETE /schedules/{id}/` | Remove schedule | — | 204 — |
| OPS-06 | `POST /jobs/{id}/retry/` | Retry selected failed or unreachable nodes only | Retry | 201 Job |
| OPS-07 | `GET /maintenance-windows/` | List maintenance windows | — | 200 WindowPage |
| OPS-07 | `POST /maintenance-windows/` | Create maintenance window | WindowInput | 201 Window |
| OPS-07 | `DELETE /maintenance-windows/{id}/` | Remove maintenance window | — | 204 — |
| OPS-08 | `GET /alert-rules/` | List alert rules | — | 200 AlertPage |
| OPS-08 | `POST /alert-rules/` | Create alert rule | AlertInput | 201 Alert |
| OPS-08 | `PATCH /alert-rules/{id}/` | Enable or pause alert rule | Toggle | 200 Alert |
| OPS-08 | `DELETE /alert-rules/{id}/` | Remove alert rule | — | 204 — |
| OPS-09 | `GET /nodes/{id}/logs/` | Read redacted client service records | — | 200 ServerLogPage |
| OPS-10 | `GET /backups/` | List client backups | — | 200 BackupPage |
| OPS-10 | `POST /backups/` | Request client backup | BackupInput | 201 Job |
| OPS-10 | `POST /backups/{id}/restore/` | Submit high-risk restore to original node | Restore | 201 Job |
| OPS-11 | `POST /nodes/compare/` | Compare two authorized snapshots | Compare | 200 Comparison |
| OPS-12 | `GET /drift/` | Read baseline differences | — | 200 DriftPage |
| OPS-12 | `POST /drift/baselines/` | Pin reviewed snapshot version | BaselineInput | 201 Baseline |
| OPS-13 | `GET /nodes/{id}/files/` | Browse approved directories | — | 200 FileEntryPage |
| OPS-13 | `POST /nodes/{id}/files/` | Submit high-risk approved artifact placement | FileChange | 201 Job |
| OPS-14 | `GET /templates/` | List installation templates | — | 200 TemplatePage |
| OPS-14 | `POST /templates/` | Create a versioned catalog template | TemplateInput | 201 Template |
| OPS-14 | `POST /templates/{id}/launch/` | Launch exact template version | TemplateLaunch | 201 Job |
| OPS-15 | `POST /ai/proposals/` | Explain sanitized facts and propose an action | Question | 201 Proposal |
| OPS-15 | `POST /ai/proposals/{id}/submit/` | Submit reviewed proposal for independent approval | — | 201 Job |
| Future | `POST /jobs/{id}/logs/ticket/` | Issue read-only stream ticket | — | 201 StreamTicket |
| Future | `GET /webhooks/` | List webhooks | — | 200 HookPage |
| Future | `POST /webhooks/` | Create webhook | HookInput | 201 Hook |
| Future | `PATCH /webhooks/{id}/` | Enable or pause webhook | Toggle | 200 Hook |
| Future | `DELETE /webhooks/{id}/` | Remove webhook | — | 204 — |
| Future | `GET /access-tokens/` | List own token metadata | — | 200 TokenPage |
| Future | `POST /access-tokens/` | Issue scoped read token after step-up | TokenInput | 201 IssuedToken |
| Future | `DELETE /access-tokens/{id}/` | Revoke own integration token | — | 204 — |

Generated from [OPENAPI.yaml](OPENAPI.yaml) with `python docs/tools/render_api.py`.
