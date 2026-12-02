# Gateway exit -1073741510 + Secret redaction (verified 2026-08-10)

## Gateway died / Telegram silently not syncing

### Symptoms
- User asks to sync session outputs/chats to Telegram, nothing arrives.
- `hermes gateway status` shows the `Hermes_Gateway` scheduled task with
  `Last Run Result: -1073741510` and `No gateway process detected`.
- `tasklist` shows no live hermes/python gateway process.

### Root cause
`-1073741510 == 0xC000013A == STATUS_CONTROL_C_EXIT` — the prior gateway was
**terminated** (Ctrl+C or killed), not shut down cleanly. The scheduled task
registers at logon but can sit in "Ready" state with zero live processes after
a killed run.

### Fix
```bash
export PATH="$(cygpath -u "$APPDATA")/npm:$PATH"
hermes gateway run          # background; blocks ("Press Ctrl+C to stop")
```
Verify in `logs/gateway.log`:
- `✓ telegram connected`
- `Channel directory built: N target(s)`

Confirm end-to-end:
```bash
hermes send --to telegram:8219703246 "gateway online"   # → "sent"
```

### Pitfalls
- **Scheduled task ≠ running gateway.** Check for a live process; don't trust
  the task's "Ready" status alone.
- **Duplicate gateways**: polling-mode Telegram allows only one poller. Kill
  the stale process before starting fresh.
- **Slow connect**: "Connecting to Telegram (attempt 1/8)..." can take 10-45s
  (fallback IP discovery via DNS-over-HTTPS). Wait for `✓ telegram connected`.

## Secret redaction guardrail (enable BEFORE syncing chat to a messenger)

Log line `Secret redaction: DISABLED (HERMES_REDACT_SECRETS=false)` means API
keys/tokens will appear verbatim in chat output, session JSONs, and logs — i.e.
they'd be delivered to the messenger if session outputs are mirrored.

```bash
hermes config get security.redact_secrets       # if false:
hermes config set security.redact_secrets true  #   enable
```
Confirmed in log: `Secret redaction: ENABLED (tool output, logs, and chat
responses are scrubbed before delivery)`.

**Restart required**: `security.redact_secrets` is snapshotted at process
import time. Setting it in config.yaml alone does NOT affect an already-running
gateway — restart the gateway for it to take effect.
