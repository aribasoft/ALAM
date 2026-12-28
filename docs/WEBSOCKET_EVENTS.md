# ALAM WebSocket events

**Planned.** M5 includes terminal transport. Job logs use REST polling in M4. A separate read-only stream is proposed after M7. REST permissions are listed in the [matrix](API_PERMISSION_MATRIX.md).

| Channel | Obtain ticket with POST | Connect over WSS |
|---|---|---|
| Terminal | `/api/v1/nodes/{id}/terminal/sessions/` | `/ws/v1/terminal/sessions/{session_id}/` |
| Job logs | `/api/v1/jobs/{id}/logs/ticket/` | `/ws/v1/jobs/{id}/logs/` |

Use same-origin WSS with strict Origin checks. Bind each opaque, single-use ticket to channel, principal, login and resource. Store only its verifier. Never include tokens in URLs or logs. Accept exactly one auth frame within five seconds of upgrade, before ticket expiry at 30 seconds. Atomically consume it and recheck authorization before sending data or opening SSH. Reject cross-channel tickets. Terminal access also requires D-11 and D-12 checks at issue and redemption.

```json
{"type":"auth","ticket":"<single-use-ticket>"}
```

Use UTF-8 JSON text frames with a `type` discriminator. Reject unknown fields and binary frames. Limit each frame to 64 KiB and bound outbound queues. Never inject output as HTML. Disable terminal clipboard and hyperlink control sequences. Audit session events under D-08.

| Direction | Type | Additional fields and rules |
|---|---|---|
| Server → client | `ready` | `resource_id` UUID, `channel` terminal or job_logs. No input before ready. |
| Client → server | `input` | Terminal only. `data` UTF-8 text up to 8 KiB. Require owner and `node:terminal_input`. |
| Client → server | `resize` | Terminal owner with `node:terminal_resize`. Integer `cols` 20–500 and `rows` 5–200. |
| Server → client | `output` | Terminal text `data` and increasing `sequence` starting at 1. No transcript replay. |
| Client → server | `ping` | Heartbeat every 30 seconds. No idle timer reset. |
| Server → client | `pong` | Heartbeat acknowledgment. Disconnect after two missed intervals. |
| Server → client | `warning` | `code` and `seconds_left` for idle or absolute expiry. |
| Client → server | `resume` | Job logs only after ready. `after_sequence` is the last displayed integer, 0 for the first entry. |
| Server → client | `log` | Job `sequence`, `stream`, redacted `content`, `truncated`. Require continued `job:read`. |
| Server → client | `status` | `status` from JobStatus and `last_sequence`. Final status follows buffered logs. |
| Client → server | `close` | Stop subscription. Terminal close requires owner and `node:terminal_close`. Transport loss always tears down its PTY. |
| Server → client | `close` | `reason` machine code, then send the WebSocket close frame. |

**Example job exchange after ready**

```json
{"type":"resume","after_sequence":17}
```

```json
{"type":"log","sequence":18,"stream":"stdout","content":"Facts collected","truncated":false}
```

Only terminal input resets the idle timer. Cap idle at 10 minutes and total lifetime at two hours. Close on logout, revocation, policy loss or host trust changes. Terminal reconnect requires a new session, ticket and valid MFA. Job reconnect requires a new ticket and cursor. Ignore duplicate sequences. On a gap or slow consumer use `GET /api/v1/jobs/{id}/logs/?after_sequence=17` to catch up before resuming. Surface retention gaps explicitly. Disconnecting a job subscriber never cancels execution.

| Close code | Meaning |
|---|---|
| 1000 | Normal completion |
| 1008 | Malformed or disallowed frame |
| 1009 | Message too large |
| 1011 | Service or coordination failure |
| 4401 | Invalid, expired, late or reused ticket |
| 4403 | Authorization or trust revoked |
| 4408 | Idle, heartbeat or absolute timeout |
| 4429 | Rate limit or slow consumer |

Reject disallowed origins before upgrade with HTTP 403. Post-upgrade failures use the close codes above and safe reasons only.
