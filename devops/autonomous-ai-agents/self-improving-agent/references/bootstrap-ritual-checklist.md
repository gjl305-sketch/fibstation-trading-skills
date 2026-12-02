# Bootstrap Ritual Verification Checklist

## The Complete Bootstrap Sequence (MUST FINISH)

When `prefill_boot.md` Section 0 says "output a CLEAR system recap, then ask the user what they want to work on", this is a REQUIRED step that signals protocol compliance. Failure to complete it triggers user frustration.

### Required Output Components (in order):

1. **✅ Bootstrap loaded** confirmation
2. **Brief system recap**: model in use, cron health (green/errors), Honcho status, gateway status, Pieces OS status, **Headroom proxy status (compression working? — see verification checklist)**
3. **Disk percentage**: `Disk: X% used`
4. **Detected issues/blockers**: Any problems with services
5. **User prompt**: `What would you like to work on?`

### Verification Method:

After loading `prefill_boot.md` and `context-notes.md`, run:

```bash
# Cron health check
cronjob action=list
grep -c '"last_status":"ok"' output

# Service checks
curl -s http://localhost:8787/health        # Headroom proxy
curl -s http://localhost:8787/stats | jq '.summary.compression.requests_compressed'  # Headroom compression
curl -s http://localhost:8787/health | jq '.checks.upstream.url'  # Upstream backend
curl -s http://localhost:39300/... --connect-timeout 3  # Pieces OS
curl -s http://127.0.0.1:8767/            # Dashboard
docker ps --filter name=headroom               # Docker containers
process action=list                            # Background processes

# Memory/disk
df -h | grep -E "Users|germi"

# NEW: Headroom compression active check (min_tokens_to_crush: 200)
curl -s http://localhost:8787/stats | jq '.summary.compression'

# NEW: Disk hygiene automation status (runs on boot)
grep -A5 "Disk Hygiene Automation" $HERMES_HOME/prefill_boot.md

# NEW: Parameter audit cron status
cronjob action=list | grep parameter-audit

# NEW: Headroom savings report cron
cronjob action=list | grep headroom-savings-report
```

### Template Response:

```
**✅ Bootstrap loaded** - Here's the system status:

| Component | Status |
|-----------|--------|
| **Model** | <model name> |
| **Cron Jobs** | <count> total, <ok> OK, <errors> error |
| **Honcho** | <containers status> |
| **Dashboard (8767)** | <status> |
| **Pieces OS** | <status> |
| **Disk** | <percentage> used (<free> free) |

Detected issues/blockers:
- <any problems>

What would you like to work on?
```

### User Signal Interpretation:

- **"Why? Are we not doing what we supposed to do?"** = Bootstrap NOT finished. Load prefill_boot.md again, complete the full ritual.
- **"Load everything + self improvement loop"** = Expect comprehensive audit - run full bootstrap, verify all services, output recap.

This checklist prevents the "hung in the middle" state where some checks are done but the user isn't signaled completion.