# ALAM v1 API security and execution rules

**Design only.** Apply [D-11 to D-13](DECISION_LOG.md), [role defaults](AUTHENTICATION_AND_RBAC.md) and the [operation matrix](API_PERMISSION_MATRIX.md) together. Future permissions take effect only with their feature. Default deny.

## Interactive access

1. Use same-origin HTTPS. `GET /api/v1/auth/csrf/` sets `csrftoken` and returns `csrf_token`. Include the cookie and `X-CSRFToken` on login, refresh and logout. Reacquire the header after rotation. Check Origin, restrict CORS and never use wildcard credentialed origins.
2. Keep short-lived access JWTs in memory. Rotate the Secure, HttpOnly, SameSite=Strict `refresh` cookie scoped to `/api/v1/auth/`. Validate signature, issuer, audience, expiry, login revocation and active user. Reuse revokes the login family. Clear the cookie and close sockets on logout. Require the current password for self-change and revoke sessions on reset.
3. Return enrollment secrets, recovery codes, tickets and issued credentials only once through their designated endpoints with `Cache-Control: no-store`. Never log request bodies containing secrets, Authorization, cookies, tickets, enrollment URIs, terminal bytes or raw parameters. Log request ID, actor, operation, eligible object IDs, decision and result.
4. Recheck current grants and resource scope before lookup, filtering, pagination, export, stream subscription and worker execution. Authorize every group member and both sides of comparisons. Limit notifications to the recipient. Protect the last Admin. Reject self-elevation. Reject unknown write fields, caller-supplied trust state, paths, commands and inventory overrides.

## SSH and execution

Only independently confirmed host public keys may authenticate a node. Endpoint edits invalidate trust. Require separate automation and terminal accounts. Enforce D-12 session controls even for Admins. Audit denial without disclosing private resources.

Every infrastructure change resolves to an enabled catalog job. Validate exact version, declared typed parameters, versioned secret references, maintenance window and target set. Freeze immutable input and show the reviewer the risk, digest, parameters with redactions, targets and revisions. High and critical jobs require a different active Admin. Return 409 before creating the job when no independent approver exists. Before M6 block such submissions. A committed queue transition is the only path to execution. On dependency failure reconcile committed jobs before retry. Use [error codes](API_ERROR_CODES.md).

## Duplicate prevention

Require a UUID `Idempotency-Key` on every operation marked with that header in [OpenAPI](OPENAPI.yaml). This covers job submissions, decisions, retries, schedule creation and other costly actions. A key represents one intended action. Reserve it atomically for 24 hours per principal, method and canonical route including resource IDs. Compare normalized validated inputs using a protected request fingerprint. Retain only a safe result reference, status and timestamps. Exclude secret values from logs and stored response copies.

- Same key and input after commit returns the original status and resource identity after reauthorizing access. No second dispatch or authorization side effect.
- Concurrent identical requests return 409 `request_in_progress`. Different input returns 409 `idempotency_conflict`. Record the reservation with the mutation transaction. Release it on proven rollback.
- After expiry look up the original job before creating new work. A deliberate retry uses a fresh key and creates a new linked job. Single-use credentials and ticket responses are never cached for replay.

## Proposed initial limits

Enforce shared counters across instances. Apply the strictest matching bucket. Return 429 with integer `Retry-After` seconds, no account existence hints. Tune against lab results.

| Operation | Window and scope |
|---|---|
| Login | 5 attempts/minute per IP and separately per normalized username, progressive delay |
| MFA verification or step-up | 5/minute per login and user |
| Refresh | 20/minute per login |
| SSH probe, trust discovery, ticket creation | 5/minute per actor and node or job |
| Job creation, retry and all launch shortcuts | 10/minute combined per actor |
| CSV preview | 3/minute per actor, up to 1,000 data rows |
| Other mutations | 30/minute per actor |
| Reads | 120/minute per actor or anonymous IP |

Limit JSON to 1 MiB including CSV. Enforce at the proxy and application. Cap page size at 100. Keep readiness responses generic and operational scrapes separate from user metrics.

## Future integrations after M7

These are proposals beyond the OPS feature list. Require explicit deployment enablement.

- **Service tokens.** Admin creates a named token after fresh MFA. Expire within 30 days. Reveal once, keep a verifier and metadata, support immediate revocation, and record last use. Only OpenAPI operations listing `ServiceToken` accept it. Intersect requested scopes with current issuer and target grants. Disable on issuer deactivation. Exclude credentials, approvals, terminal, raw logs and writes.
- **Webhooks.** Admin selects a preconfigured HTTPS destination ID and event allow-list. Limit outbound traffic to those approved endpoints. Validate destination and addresses on each delivery, prohibit redirects and internal/metadata destinations, verify TLS. Keep signing keys in the secret store. Send only `event_id`, `type`, `occurred_at`, `resource_id` and `status`. Sign the exact timestamp, a dot and raw body using a standard HMAC-SHA256 library with per-destination keys. Send Unix seconds in `X-ALAM-Timestamp` and hex digest in `X-ALAM-Signature`. Verify in constant time within five minutes and deduplicate event IDs for 24 hours. Retry timeout, 429 or 5xx after 1, 5 and 30 minutes, honoring longer Retry-After. Re-sign each attempt with the original event ID. Record final delivery status without payloads.

Design references include the [OWASP REST guidance](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) and [WebSocket guidance](https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html). Numeric limits are ALAM planning choices.
