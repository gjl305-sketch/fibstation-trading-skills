# Overseer Sweep + Recurring Wedge Root Causes — 2026-08-26

## Current log locations (IMPORTANT — the AppData path is STALE)

The SKILL.md body and older references point at
`C:\Users\germi\AppData\Local\fib-station\server.log` / `server.err.log`.
Those files are STALE (mtime Aug 5 — weeks old). The live server (launched from
`Desktop\trading-system-overhaul-2026-07-23`) writes to the **project-root `logs/` dir**:

- `logs/fib-station-server.log` — request log
- `logs/fib-station-server.err.log` — current traceback/error log (this is where the wedge cause shows)
- `logs/fib-station-threaddump.log` — thread dump; if it is 10s of MB and GROWING, the server is in a thread-dump loop (wedge symptom)
- `logs/fib-supervisor.log` + `logs/fib-supervisor.heartbeat` — supervisor cycle log + liveness heartbeat
- `logs/overseer/health.json` + `logs/overseer/unified_ledger.sqlite3` — the fib-overseer-monitor cron output
- `logs/desk-agent-alpaca-1.log` / `logs/desk-agent-alpaca-2.log` — per-desk agent logs

## Recurring wedge root causes (2026-08-26 — beyond the 08-25 WS-drop pattern)

The wedge recurred ~09:05, ~11:52, ~12:05 CDT. Evidence in `logs/fib-station-server.err.log`:

1. `bridge/account_ws.py:204` — unhandled
   `websockets.exceptions.ConnectionClosedError: no close frame received or sent`
   plus `opening handshake failed` on the 5001 account fan-out hub. The WS
   `conn_handler` is not catching these.
2. `scripts/crypto_strategy.py:190` — `ZeroDivisionError` in `momentum_scores()`:
   `vols[-1] / (sum(vols[:-1]) / len(vols[:-1]))` divides by zero when a symbol
   has empty/zero volume history. Both desk agents throw this every cycle.
3. **Duplicate venv + uv processes** — BOTH Fib Station and BOTH desk agents run
   two instances (`.venv\Scripts\pythonw.exe` AND the `uv\...\pythonw.exe`)
   fighting over the same WS streams. Single-instance enforcement is missing.

These are CODE fixes for the Orca worktree — the overseer should NOT fix them,
just flag them and keep the server recovered (supervisor handles restart).

## Moomoo streams intentionally disabled

`moomoo:market` / `moomoo:account` report offline with reason:
`"moomoo stream disabled pending native-crash investigation (set FIB_MOOMOO_STREAM_ENABLED=1 to override)"`.

This is BY DESIGN — the OpenD native lib was crashing the server. Do NOT try to
"fix" moomoo by restarting OpenD or Fib Station; it's a deliberate kill-switch.
Restoring it requires the native-crash fix PLUS explicitly setting
`FIB_MOOMOO_STREAM_ENABLED=1`.

## Supervisor recovery semantics

`logs/fib-supervisor.log` cycle states:
`[grace] unhealthy, process alive (cycle N/3)` → `[wedged] ... killing and relaunching`
→ `[stop] killing PID X` → `[start] via start-fib-station.ps1` → `[ok] healthy again`.

If the supervisor is STUCK at `grace (cycle 2/3)` for several minutes (its health
curl is hanging on the wedged server), killing the wedged port-holder unblocks it:
the next health probe returns connection-refused, sees "no process", and relaunches.
Check the supervisor is alive via `logs/fib-supervisor.heartbeat` mtime.

## Diagnosis commands (MSYS-safe)

PowerShell inline `{ }` blocks and `===` get mangled by MSYS bash. Use `wmic`
directly or via Python subprocess:

```bash
# find all fib-station processes (the WHERE clause self-matches; ignore the wmic row)
wmic process where "commandline like '%windows_fib_station_server%'" get ProcessId,CommandLine /format:csv

# port owner
netstat -ano | grep ':5000' | grep LISTENING
```

`taskkill //PID <n> //F` gets mangled by MSYS (`//PID` passed literally →
"Invalid argument/option"). Use `powershell.exe -Command "Stop-Process -Id <n> -Force"`
or `cmd //c "taskkill /PID <n> /F"` instead.

## Overseer positions check (ground truth while the server is wedged)

When Fib Station's `/api/hermes/holdings` endpoint is wedged, query Alpaca REST
directly for positions + open orders:

- alpaca-1 (paper): `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` → `https://paper-api.alpaca.markets`
- alpaca-2: `ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY` → `https://api.alpaca.markets` (or paper if `ALPACA_2_PAPER=1`)

Headers: `APCA-API-KEY-ID`, `APCA-API-SECRET-KEY`. Endpoints `/v2/positions`,
`/v2/orders?status=open`. Filter `qty > 0` for real exposure; `1e-9`-qty `$0`
positions are dust (no stop needed, can't even be closed). A nonzero
`unrealized_pl` on a dust position (e.g. DOGEUSD `$1780`) is a broken cost-basis
artifact, not real P&L — do not read it as a winning round-trip.
