# Audit Fixes — 2026-08-23 Session

Seven defects found and fixed in one pass. Commits 9ccd901..b60a3ea on the
trading-system-overhaul tree. All verified live after a supervised restart.

## 1. Moomoo stream self-heal (was: dead until manual restart)

**Failure mode:** OpenD dies app-level while TCP 11111 stays open
(`accinfo_query failed: Disconnect`). `_build_stream_adapters()` created the
Moomoo adapter once at startup; nothing ever rebuilt it, so streams latched
in `error` for hours until a human clicked relaunch.

**Fix:** new `fib-stream-self-heal` daemon thread in
`windows_fib_station_server.py`:
- polls supervisor status every 30s (`FIB_STREAM_SELF_HEAL_SECONDS`)
- restarts any **moomoo-only** stream in error/stale via
  `_maybe_restart_degraded_streams()` (supervisor.restart → fresh OpenD contexts)
- 300s cooldown per stream (`FIB_STREAM_SELF_HEAL_COOLDOWN_S`) so an extended
  OpenD outage doesn't become a restart hammer
- Alpaca/yfinance deliberately out of scope (event-driven, own reconnect logic)

Tests: `scripts/tests/test_stream_self_heal.py` (4). Note module-global
cooldown dict needs an autouse reset fixture between tests.

## 2. Ledger win-rate artifact — ROOT CAUSE FOUND AND FIXED

The long-standing "16.5% aggregate win rate" was two bugs in
`scripts/desk_ledger.py`:

1. The crypto scalper emits confirmed closes as action **`booked`** — not in
   `_ACTION_MAP`, so ZERO crypto round trips ever reached the ledger/stats.
2. Exit rows fell back to price = `entry`, booking closing legs at their
   opening price.

Fix: added `"booked": ("sell", "exit")`; sell actions now price from
`price`/`mark`/`exit_price` only (never `entry`); pnl reads
`realized_pnl`. Real desk performance (last 7d at fix time): alpaca-1 34%
WR +$412 over 140 trips; alpaca-2 29% WR +$983 over 35.

Tests: `test_desk_ledger.py` (6).

## 3. Scanner staleness guard

A 7-day-old Alpha Vantage cache (`logs/last_premarket_rank.json`) was serving
as current scan data. `get_scanner_results()` now wraps its source chain and
stamps `stale: true` + `age_hours` on anything older than 6h
(`SCANNER_STALE_AFTER_HOURS`) or with an unparseable timestamp.
Note: Alpha Vantage free tier returns naive `"… US/Eastern"` strings that
fromisoformat rejects — those read as stale (unknown age ≠ current).

Tests: `test_scanner_staleness.py` (4).

## 4. alpaca-desk.html served

File existed on disk but 404'd — missing from `_PUBLIC_ROOT_FILES`. Added.

## 5. FIBO·AI popup repointed

Button opened `127.0.0.1:3001/a2ui-bridge.html` (CopilotRuntime, dead since
the runtime collapsed into Fib Station). Now same-origin `/a2ui-bridge.html`.

## 6. Test contract drift

`TestStreamsStatus` only accepted available/not_started/degraded but live
aggregate correctly reports `partial` when one broker is down. `partial`
added to valid states.

## 7. Claude Code junk cleanup

Empty shell-accident files in repo root (`'`, `delivered`, `desk`,
`profile`, `this.openAccountStream()`, `%d`, etc.) removed.

---

## Operational recipes discovered this session

### Supervised server restart (the safe path)

Never raw-kill blindly. The fib-supervisor (PID visible in
`logs/fib-supervisor.log`) auto-relaunches dead services:

1. Confirm owner: `Get-CimInstance Win32_Process -Filter "ProcessId=<pid>"`
   must show pythonw.exe + windows_fib_station_server.py under THIS checkout
   root (the supervisor's Test-IsOurs pattern).
2. Confirm supervisor alive (separate powershell process matching
   *fib-supervisor*).
3. `Stop-Process -Id <server-pid> -Force`.
4. Poll `/api/health` — came back healthy in ~35s last run.

### Authenticated POST to mutation endpoints (streams/restart etc.)

POSTs require a browser-session cookie + CSRF header:

```python
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
opener.open("http://127.0.0.1:5000/", timeout=15)          # sets fib_session+fib_csrf
cookies = {c.name: c.value for c in cj}
req = urllib.request.Request(url, data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json",
             "X-Fib-CSRF": cookies["fib_csrf"]}, method="POST")
opener.open(req, timeout=120)
```

Verified working against `/api/hermes/streams/restart` — took moomoo
streams error→live in ~0.1s per stream. Caveats: `{"broker":"moomoo","stream":"all"}`
404s (`unsupported stream: all`) — restart each stream individually or use
`broker=all&stream=all`. Without cookies you get 403 local_session_required;
with cookies but no CSRF header you get 404 unknown_stream (misleading).

### Manual stream restart heals without full server restart

`supervisor.restart(broker, stream)` builds fresh OpenD contexts — the old
"restart OpenD then restart Fib Station" rule is no longer strictly needed
for stream recovery (still needed if OpenD itself was restarted before the
self-heal loop existed).

### UI truthfulness check (audit lesson)

Before claiming a UI indicator lies, decode which chip tracks what:
SERVICES chip = TCP-level services map (`moomoo_opend_open` can be true on
an open-but-dead port); STREAMS chip = broker-truth latch fed by
loadStreamStatus from /api/streams/status. During the outage STREAMS was
correctly red — the initial "pill lies" finding was a misread of the
SERVICES tooltip.

### hermes_bridge compat shim testing trap

`hermes_bridge.py` re-exports canonical `hermes-bridge.py` via importlib as
module `fib_station_canonical_bridge`, and `__all__` strips underscore names.
Monkeypatch internals via `hb._CANONICAL.<name>` — patching the shim does
nothing. Also: repo has BOTH `hermes-bridge.py` (canonical, hyphen) and
`hermes_bridge.py` (shim); editing the wrong one silently does nothing.

### Pytest invocation on this box

`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` mandatory (langsmith plugin in user
site-packages imports httpx at collection → ModuleNotFoundError kills the
run). Checkout `.venv` has no pytest; system 3.11 has none; install into /
use pythoncore-3.14. Endpoint tests hit the LIVE :5000 server — restart
before running them after code changes.
