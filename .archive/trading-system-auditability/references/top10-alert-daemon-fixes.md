# top10 Alert Daemon — yfinance fallback fixes (2026-08-03)

`top10_alert_daemon.py` watches the live top-10 movers and fires PRICE_ALERT
steps (5%, 10%, ...) via Moomoo OpenD `subscribe(QUOTE)` with a yfinance poll
fallback. Two recurring bugs and their fixes:

## 1. yfinance "possibly delisted" log spam
The universe is ultra-low-float movers. yfinance loudly logs
`possibly delisted; no price data found (period=1d)` for ANY symbol whose daily
history comes back empty (halted / thin), flooding `logs/top10_alert_daemon.out`
every poll.

Fix (in `poll_yfinance`):
- Silence yfinance's own logger: `logging.getLogger("yfinance").setLevel(logging.CRITICAL)`.
- Prefer `yf.Ticker(sym).fast_info.get("last_price")` (live last trade).
- Only fall back to `history(period="1d", interval="1m", auto_adjust=False)` for a
  missing fast_info price — never the slower 1d path when we already have a live ref.
- Only trust a real price: `if px is not None and px > 0`.

## 2. Dead ticker poisons the whole Moomoo subscribe batch
A delisted/priced-0 ticker (e.g. TKLS) makes `subscribe([...], SubType.QUOTE)`
return `RET_ERROR=-1` for the WHOLE batch. The daemon's `yf_ok` set is the guard:
- Only subscribe codes whose symbol is in `yf_ok` (`if not self.yf_ok or s in self.yf_ok`).
- Symbols with no valid price never enter `yf_ok`, so they never enter the batch.

Verify: after fix the daemon logged `subscribe 9 QUOTE (...)` for a 10-symbol
universe (TKLS excluded) — poison guard working. Remaining `$TKLS: possibly delisted`
lines are yfinance's own bounded stderr for the genuinely-unpriced ticker, harmless.

## Restart pattern
The daemon runs under a self-healing launcher
(`start-top10-alert-daemon.bat` → `:loop` relaunch). To load new code:
`taskkill /PID <py> /F` (MSYS needs single-slash taskkill), and the launcher
auto-restarts with the new code (new PIDs, typically a parent→child chain —
by design, not a duplicate). The pid file (`top10_alert_daemon.pid`) can go stale;
trust the process list, then confirm `subscribe N QUOTE` in the .out tail.

## Read-only dry-run side effect (cross-ref)
Running the daemon/scalper through the dry-run harness with a stub returning fake
fill/RET_OK can persist phantom positions into `moomoo_scalper_state.json` unless
`save_state` is ALSO stubbed. Broker truth (Moomoo SIMULATE position_list) is the
authority for restoring: empty positions + preserved `last_top10`/`peak_equity`.
