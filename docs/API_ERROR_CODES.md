# API errors

**Planned v1 contract.** Use the same JSON envelope for all REST failures, including throttling and gateway errors. Log the request ID at each hop and return it in `X-Request-ID`. Clients branch on `error.code`. Display `message` as plain text. Optional `details` contains safe field errors only.

```json
{
  "error": {
    "code": "stale_revision",
    "message": "The reviewed request changed. Reload it before deciding.",
    "request_id": "44444444-4444-4444-8444-444444444444"
  }
}
```

| HTTP | Code | Client action |
|---|---|---|
| 400 | `validation_error` | Correct the invalid fields or missing idempotency key. |
| 400 | `invalid_filter` | Use supported query names, valid ranges and page sizes. |
| 401 | `authentication_failed` | Ask for credentials again. Keep login and OTP failures indistinguishable. |
| 401 | `invalid_token` | Refresh once if eligible. Otherwise sign in again. |
| 401 | `token_reused` | End the affected login and authenticate again. |
| 403 | `permission_denied` | Stop. Check grants and target scope. |
| 403 | `csrf_failed` | Obtain a fresh CSRF cookie and header before resubmission. |
| 403 | `mfa_required` | Complete a fresh step-up for this login. |
| 403 | `self_approval_forbidden` | A different active Admin must decide. |
| 404 | `not_found` | Resource missing or hidden. Do not disclose another user's object. |
| 409 | `conflict` | Resolve duplicate name, active dependencies or an invalid state transition. |
| 409 | `approver_unavailable` | Provision an eligible independent Admin before submitting. |
| 409 | `stale_revision` | Discard the obsolete review, host candidate or template. Refresh inputs. |
| 409 | `already_decided` | Read the final decision. |
| 409 | `host_key_unverified` | Complete independent verification before SSH use. |
| 409 | `host_key_mismatch` | Stop connections and investigate the changed identity. |
| 409 | `idempotency_conflict` | A key was reused for different input. Review the original operation. |
| 409 | `request_in_progress` | Reconcile the existing action using the same key after a delay. |
| 409 | `maintenance_window_closed` | Wait for an allowed interval. |
| 409 | `approval_unavailable` | A required approval gate is unavailable. Keep execution blocked. |
| 409 | `import_expired` | Generate and review a fresh CSV preview. |
| 413 | `payload_too_large` | Reduce request size. |
| 429 | `rate_limited` | Wait at least `Retry-After` seconds. |
| 500 | `internal_error` | Preserve the request ID and check the outcome before retrying. |
| 503 | `dependency_unavailable` | Back off and check readiness. Reconcile pending mutations. |

Retry safe reads with bounded backoff and jitter. After a timeout, reuse the original key and exact input only for [keyed requests](API_SECURITY.md). Never automatically replay an unkeyed mutation. A successfully retrieved failed job is HTTP 200 with job status `failed`. A rejected decision is a business outcome. See [socket close codes](WEBSOCKET_EVENTS.md) for errors after upgrade.
