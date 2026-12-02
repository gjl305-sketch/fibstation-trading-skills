# 2026-08-28: Weekday Crypto Churn, Dust Spam, Cancel Loops, Moomoo→alpaca-3 Swap

Session evidence from the Fib Station live tree (trading-system-overhaul-2026-07-23).
All four fixes verified by compile + live restart + 7/7 broker streams live.

## 1. Weekday crypto churn (−$193 in one session)

**Symptom:** 23 crypto round-trips on Wed 2026-08-27 across alpaca-1/alpaca-2, every exit
`rank_rotation`, every PnL negative. Trades fired at 01:28, 06:00, 08:22, 11:06, 13:29, 22:03 CT.

**Root cause (two layers):**
- `jobs.json` had `weekly_windows` (weekdays 20:00–02:00 CT) only as an **uncommitted working-copy
  edit**; the committed file had no window. `fib_cron.in_schedule_window()` was correct but never saw it.
- `crypto_scalper.py`'s only internal gate was `equity_market_open`. Cron-config gates alone are
  not entry protection.

**Fix:** weekend-only gate in the scalper itself, fails closed (exits run unconditionally; only
entries halt):
```python
weekday = now.astimezone(ET).weekday()  # Mon=0 ... Sun=6
if weekday < 5:
    entries_halted, halt_why = True, "weekday_crypto_closed"
```
Also updated the `scan_skipped_due_to_market_open` emit branch to cover the new halt reason.

**Lesson:** a schedule gate that lives only in jobs.json is NOT enforcement. Put time gates in the
script code that actually places entries. The config gate is defense-in-depth at best.

**User rule burned in:** crypto trading is weekend-only. Weekday overnight crypto drift is
smaller than spread+fees — churn is a guaranteed bleed.

## 2. Dust-position stop_failed spam (173×/symbol/day)

**Symptom:** `stop_failed` "hard stop market exit rejected … error: qty must be > 0, status 422"
repeating every sweep for GRTUSD on alpaca-2.

**Root cause:** crypto fill residues (`qty = 1e-9`) are broker-held "positions". The reconcile/
adopt loop adopted them as tracked positions; the stop sweep then computed `int(abs(1e-9)) = 0`
shares and Alpaca 422'd. Alpaca has no way to sell these — they cannot be closed.

**Fix:** dust filter in the adopt/reconcile path of both scalpers:
```python
if qty < 1e-6:   # below this a position cannot be sold at all
    continue
```
(alpaca-1 variant: filter AFTER `qty = int(alp["qty"])` using the raw float, because 1e-9 int()s to 0
which the `qty <= 0` check already catches — the float check catches 0 < qty < 1e-6 residues.)

## 3. Cancel-retry loop (925 order_cancel_failed events, 28 distinct orders)

**Symptom:** reaper retried cancelling the same filled order every cycle, up to 60× each.

**Root cause:** entry limit FILLED but its pending record lagged one cycle; `adapter.cancel()`
returns 422 "order is already in filled state"; the reaper treated that as retryable.

**Fix:** in `cancel_pending()`, treat "filled"/"canceled" 422s as terminal — pop the pending
record and return True. The fill surfaces as a real position on next reconcile and gets its own
tracking + stop.

## 4. Retiring a broker desk end-to-end (moomoo → alpaca-3)

Checklist that actually worked, in order:
1. Archive files first: `_archive_2026-08-28/` (streams/moomoo.py, advisory/moomoo_port.py,
   standalone scripts, runner_state, register-*.ps1). Plain `mv`, no git surgery — the tree is dirty.
2. Server will crash on `from bridge.streams.moomoo import ...` → remove imports + every
   construction site (`_MoomooStreamView`, `_moomoo_adapter`, stream block, protection thread,
   shutdown join, `_sync_scanner_symbols` moomoo subscriber). Dead branches that reference
   deleted classes must be deleted, not guarded.
3. Register the replacement in THREE contract places:
   - `bridge/contracts.py` `BROKERS = frozenset({...})`
   - `bridge/topology.py` `_RECORDS` (profile, read_brokers, execution_broker)
   - `bridge/topology.py` `allows_execution` automated_policy broker set
4. Add the account stream in `_build_stream_adapters()` (TradingStreamAccountAdapter with own
   keys, `broker="alpaca-3"`) + `ACCOUNT_CHANNELS` in `account_ws.py` + `CHANNEL_DESKS` in
   `fib_cron.py` (channel → desk for event-driven runs).
5. Restart via path-verified PowerShell script (check CommandLine contains the exact
   server path before Stop-Process). **Watch for stale PID refs** — verify the current
   listener owner before each restart.
6. Mirror into `index.html` same session: deck card, deckOrder, account filters, broker buttons,
   stream-down latches, channel lists, chat recipients. Dormant `find(a.id==='moomoo')` lookups
   return undefined gracefully but leave dead UI.

**Diagnostic shortcut:** "supervisor startup failed: ValueError" in
`logs/fib-station-server.err.log` + `stream_count: 0` in diagnostics = a register() rejection
(unsupported broker / duplicate key). Reproduce by building adapters in-process and calling
`sup.register()` per identity — the failing one prints its own error.

## 5. Verification pattern that worked

- `python -m py_compile` every touched file (catches the indentation damage sed-style edits cause).
- In-process registration probe: build adapters, register one-by-one, print per-identity OK/FAIL.
- Restart, then poll `/api/diagnostics/agents` (NOT /api/health — its `streams` snapshot can lag)
  until `stream_count` reflects all expected channels, each `live`.
- P&L ground truth: pair FILL activities FIFO per symbol, skip |pct| > 500% dust artifacts,
  compare against `booked` entries in decision logs (whose `realized_pnl` lives in `data`, not top level).