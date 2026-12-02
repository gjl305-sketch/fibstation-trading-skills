# Dashboard v3 (port 8767) — DEPRECATED, do not bring it up

Captured 2026-07-21. Confirmed deprecated by user.

## Status

**Dashboard v3 is stale and no longer in use.** Do not bring up port 8767.
The user said it explicitly: *"yes but dashboard v3 is stale and no longer
in use."*

## Why this matters

Several scripts and the health-monitor still reference port 8767 and may try
to launch `dashboard-server.py` on 8767 if the port is detected as
unresponsive. This is a known false positive. Before any "fix 8767" or
"restart dashboard v3" action:

1. Confirm with the user that 8767 is what they want fixed
2. Most likely the user is asking about Fib Station (5000), not Dashboard v3

## What to use instead

| Need | Use |
|------|-----|
| Live market data | Fib Station at `http://127.0.0.1:5000/` (`scripts/windows_fib_station_server.py`) |
| Real-time agent status | AG-UI SSE dashboard (port varies, see `prefill_boot.md` §19) |
| Honcho user model | `honcho_context(peer="user")` from any session |
| Trade outcomes | `decision_log.jsonl` in `profiles/hermes-trading/logs/` |

## Files that may try to bring up Dashboard v3 (disable these triggers)

- `scripts/health-monitor.ps1` — has a `Dashboard Server` check that
  auto-restarts `dashboard-server.py 8767` on health check failure. Edit
  to skip the 8767 check, or it will keep relaunching.
- `scripts/dashboard-server.py` — exists but is dead code per user
- `profiles/*/config.yaml` — none reference 8767 currently (good)
- Task Scheduler — no scheduled task for 8767 (good)

## When 8767 is in a port-probe result

If your diagnostic shows port 8767 as CLOSED, that is the **correct, expected
state**. Do not treat it as a problem. Do not start the server. Do not
recommend fixing it unless the user explicitly asks about Dashboard v3.

## Historical context

Dashboard v3 was a static HTML dashboard that served the trading-agent UI
before Fib Station was built. The AG-UI streaming dashboard now replaces
it for real-time agent visibility. Fib Station on port 5000 is the
canonical live-data source for trading.

The `fib-station-dashboard` skill (also deprecated, see its description)
already says "do not use as a data source" — that warning is now validated
by this deprecation note.
