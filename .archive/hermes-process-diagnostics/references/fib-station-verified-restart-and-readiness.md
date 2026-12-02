# Fib Station: Verified Restart and Readiness Pattern

Use when the Windows Fib Station process on port 5000 is unhealthy, appears down while 5001 remains bound, or must load a tested source change.

## Scope and safety boundary

1. Map the live process from `5000` first; do not identify it by an old PID or a generic `pythonw.exe` name.
2. Read its command line and confirm it references the intended `windows_fib_station_server.py` deployment tree.
3. Compile the changed server source before restart.
4. Build a one-run restart helper that refuses to stop if the freshly discovered PID no longer has the expected project path + script name.
5. Stop only the verified server PID, invoke the normal project launcher, then verify the new listener owner and live health.

A PID mismatch is a **safe refusal**, not a reason to broaden a kill command. Refresh the ownership snapshot and rebuild the helper; launcher command lines can differ in harmless formatting such as doubled path separators.

## Treat launcher status as non-proof

A launcher may time out while the child server has already successfully bound its port. Conversely, a launcher may print optimistic output while a child fails later. After every restart attempt, independently read:

- listener ownership for `5000` and `5001`
- `GET /api/health`
- current server logs
- `/api/diagnostics/agents` and `/api/smoke`

The health route is liveness only. Readiness requires the separate diagnostics/smoke checks and should distinguish deliberate degradation from accidental failure.

## Intentional Moomoo degradation

When the server reports the Moomoo stream disabled pending a native-crash investigation, do not restart OpenD or re-enable the stream as part of a Fib recovery. Record it as intentional degraded state. It may make broad smoke status non-green even while the Alpaca paths and dashboard are healthy.

## Broker protection audit: normalize crypto symbols

For a read-only position-to-stop audit, normalize symbols before joining rows:

```python
def broker_key(symbol: str) -> str:
    return str(symbol or "").replace("/", "").replace("-", "").upper()
```

Alpaca positions can use `LINKUSD` while the matching order uses `LINK/USD`. A raw string comparison creates a false "unprotected position" alarm. Match normalized symbol plus the protective exit side and acceptable open status before declaring coverage missing. Do not submit or cancel any order during an audit.

## Proven production result

On 2026-08-27 CT, a production guard skipped Moomoo account/position diagnostics when `_MOOMOO_STREAM is None`. The focused suite passed 63 tests. Ten safe requests improved `/api/diagnostics/agents` median latency from 2353.4 ms to 1099.2 ms (53.3%). The change was independently committed as `ffb584c`; exact session evidence belongs in the workflow artifact, not this reference.
