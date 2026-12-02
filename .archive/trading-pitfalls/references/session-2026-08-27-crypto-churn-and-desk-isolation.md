# 2026-08-27 Session — Weekday Crypto Churn, Dust Spam, WS Topology, Server Recovery

Verified findings from the 2026-08-27/28 Fib Station session. All items below were proven with
live tool output (broker fills, decision logs, endpoint payloads), not inferred.

## 1. Weekday crypto churn — window config must live in CODE, not just cron config

**What happened:** Wed 2026-08-27 booked 23 round-trips across alpaca-1/alpaca-2 crypto desks,
**every one a loss** (−$193.48 realized, WR 8.7%, PF 0.04). All exits were `rank_rotation`, not
stops — pure churn.

**Root cause:** The intended schedule (weekdays 20:00–02:00 CT + all weekend) existed only as an
**uncommitted** `weekly_windows` edit in `scripts/cron/jobs.json`. The committed jobs.json had NO
window, and `crypto_scalper.py`'s only internal gate was `equity_market_open`. Result: the bot
traded crypto at 01:28, 06:00, 08:22, 11:06, 13:29, 22:03 CT — all day.

**Lesson (durable rule):** Trading-window gates must be enforced **inside the trading script
itself** and fail CLOSED. Cron-level `weekly_windows` config is defense-in-depth, never the
primary gate — it can be stale, uncommitted, or bypassed by event-driven run paths.

**Fix pattern (applied in `scripts/crypto_scalper.py` after `halt_check`):**
```python
weekday = now.astimezone(ET).weekday()  # ET: Mon=0 ... Sun=6
if weekday < 5:
    entries_halted, halt_why = True, "weekday_crypto_closed"
```
Exits/stops run unconditionally below regardless of halt — only entries halt. Also update the
`scan_skipped_due_to_market_open` emit branch to include the new halt_why so tally accounting
stays truthful.

**User directive (canonical):** crypto is WEEKEND-ONLY. Weekday overnight crypto drift is
smaller than spread+fees; trading it is a guaranteed churn tax.

## 2. Dust-position stop spam — qty 1e-9 residues break stop sweeps

**Symptom:** `stop_failed` 422 "qty must be > 0" — 173 events/day per symbol (GRTUSD), forever.

**Root cause:** past crypto fills leave qty-1e-9 residues at the broker. The acct scalper's
"adopt untracked positions" reconcile adopts them as real positions, then every stop sweep tries
`int(abs(1e-9)) = 0` shares → Alpaca 422 → logged as stop_failed → retried next cycle forever.

**Fix (applied in both `desks/alpaca-2/ruthless-momentum-scalper-acct2.py` reconcile and
`desks/alpaca-1/ruthless-momentum-scalper.py` adopt loop):**
```python
if qty < 1e-6:   # dust — cannot be sold, skip entirely
    continue
```
Real positions are orders of magnitude larger. Also note: crypto positions use slashless
symbols (`LINKUSD`) while orders use slashed (`LINK/USD`) — normalize before matching
protective orders or you'll false-report missing stops.

## 3. Cancel-retry spam — "already filled" 422 must break the loop

**Symptom:** 925 `order_cancel_failed` events from only ~28 distinct orders (up to 60 retries
each) — the reaper retries a cancel every cycle against an order that already FILLED.

**Fix (applied in `scripts/crypto_scalper.py` `_reap_stale_orders.cancel_pending`):** a cancel
failing with "already in filled/canceled state" means the entry filled while its pending record
lagged. Drop the pending record — the fill reconciles as a real position on the next cycle and
gets its own tracking + stop. Retrying can never change broker state.

```python
err = str(result.get("error", ""))
if "filled" in err.lower() or "canceled" in err.lower() or "cancelled" in err.lower():
    state["pending"].pop(sym, None)
    return True
```

## 4. WS :5001 — what it is, and per-account isolation

**What WS :5001 is:** the local account-event fan-out hub (`bridge/account_ws.py`). Alpaca
account websockets (`trade_updates`) terminate in Fib Station; this hub re-broadcasts them to
local desk pollers and dashboard tabs so nothing connects directly to Alpaca upstream (one
connection per account limit) and no browser ever holds broker credentials.

**Isolation model:** one upstream account socket per Alpaca account, each registered as
`<broker>:account` channel. Adding a desk requires touching ALL of:
1. `scripts/bridge/contracts.py` — add broker to `BROKERS` frozenset
2. `scripts/bridge/topology.py` — AgentTopology record (read_brokers, execution_broker, profile)
3. `scripts/windows_fib_station_server.py` `_build_stream_adapters()` — register
   `TradingStreamAccountAdapter` under `<broker>:account` with the account's key pair
4. `scripts/bridge/account_ws.py` `ACCOUNT_CHANNELS` frozenset
5. `scripts/cron/fib_cron.py` `CHANNEL_DESKS` mapping (channel → desk id for event-driven runs)
6. `scripts/desk_launcher.py` `DESKS` DeskSpec (api_key_env / secret_key_env)

**Miss one and the failure is silent or a startup ValueError** ("unsupported broker: X" kills
the WHOLE stream supervisor — all desks lose their streams, not just the new one). The
supervisor's `register()` validates broker against `BROKERS` and raises before registering
anything, so one unsupported broker = zero streams.

## 5. Archiving a module the server imports breaks boot — check imports BEFORE archiving

**Symptom:** after archiving `scripts/bridge/streams/moomoo.py`, the server died at import:
`ModuleNotFoundError: No module named 'bridge.streams.moomoo'`.

**Procedure that worked:** grep the server for every reference to the module AND its exported
symbols (`MoomooStreamAdapter`, `MoomooBrokerPort`, `_MoomooStreamView`, `_moomoo_adapter`,
`moomoo_sdk`), remove/replace each reference, compile-check (`python -m py_compile`), then do a
full `importlib` load test (exec_module) BEFORE restarting the live server. Dead branches that
reference removed symbols still compile fine (names resolve at runtime) — the load test catches
what py_compile misses.

## 6. Legacy UI blank/unhydrated — two independent root causes

**Symptom A (templates shown raw):** `support.js` (the x-dc runtime) returned 404 — the file
had been deleted from the working tree. No runtime = zero hydration. Fix: `git checkout --
support.js`. Diagnostic: the page text shows `{{ a.expandIcon }}` style templates unrendered.

**Symptom B (loadAgents crash):** pre-existing `status: moomooOk ? ...` referencing an
undeclared variable (real one was `mmOk`) — threw on every poll, killing agent-data loads.
Diagnostic: extract the inline script, `node --check` for syntax, then eyeball for
used-but-undeclared identifiers in the failure path.

**Method that found both:** `node --check` on extracted script blocks (strip HTML comments
first — a `<script>` inside an HTML comment false-positives), then serve-and-diff (compare
bytes served vs disk — CRLF vs LF differences are cosmetic, missing files are not).

## 7. CF harness agents — health check pattern

Both CF workers (alpaca-think-harness, alpaca2-desk-harness) reject unsigned requests with 403
— **403 means UP and correctly auth-gated**, not broken. Root URL 404 is also normal (workers
expose specific routes only). The advisory runtime authenticates lazily on first exchange —
`last_attempt_at: null` just means idle since restart, not dead. To force verification, POST to
`/api/advisory/exchange` (mutation routes require a local session token → 403
`local_session_required` is the expected unauthenticated response).

## 8. Restart discipline (revalidated)

Path-scoped restart script pattern (worked 4x this session): read current 5000 owner via
`Get-NetTCPConnection`, verify CommandLine matches the expected server script before
`Stop-Process`, then relaunch via `scripts/start-fib-station.ps1 -NoBrowser`. The PID changes
every restart — always re-query, never reuse a stale PID (a stale PID makes the guard throw,
which is correct behavior). Health verification: `/api/health` status ok + stream count == 7.