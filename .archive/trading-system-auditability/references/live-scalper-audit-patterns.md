# Live Scalper Code Audit Patterns (learned 2026-08-07)

Audit checklist for `*ruthless-*-scalper*.py` class momentum bots. Run these when
reviewing a scalper for correctness before next open. Each maps to a bug class
seen live.

## 1. Dead code — "defined but never called" (highest-value find)

Scalpers accrete helper functions that are never wired into `execute_cycle()`.
The docstring keeps CLAIMING the feature, but the call site is missing, so the
system silently reports capability it does not have.

Detect: define the function, then grep the whole file for its call site
(grep returns the `def` line only when it's never invoked):

```bash
grep -n "check_watchlist_alerts\|check_rotation\|setup_price_alerts" ruthless-momentum-scalper.py
# If only "def ...:" lines appear (no call), the function is dead.
```

Found live (2026-08-07):
- `check_watchlist_alerts` — re-entry watchlist never checked. Stopped-out
  symbols that bounced +10% never fired. Wired it into `execute_cycle` after the
  monitor phase.
- `setup_price_alerts` — claimed "price alerts on all 10 stocks", never called.
- `check_rotation` — returned `(to_sell, to_buy)` but the return value was
  discarded; rotation was handled inline. Redundant, harmless (left it).
- `add_to_watchlist` wrote to `state["watchlist"]` but nothing read it.

**Rule:** a feature that writes state or logs decisions but has no reader is a
silent lie. Either wire it up or delete it.

## 2. Unreachable code after `continue` (indent bug)

A `continue` at the end of an `if/elif/else` block indents the remaining logic
one level deeper, making everything below UNREACHABLE.

Found live: in the scalp-zone entry loop:

```python
else:
    continue

    # everything below here is dead
    buy_order_id = placed.get("id")
    filled, detail = confirm_fill(...)   # never runs
    state["positions"][sym] = {...}      # never records the position
    # NO stop armed, NO fill confirm, NO state, NO alert
```

**Rule:** after any `continue`/`return`/`break` in an order loop, check that
state-recording, fill-confirm, and stop-arming are NOT left dangling below it.
Dedent so they run; the entry must confirm fill, record state, arm protective
stop, and alert — same as the core path. If `placed` is falsy, branch to a
reject log instead of falling through silently.

## 3. DST-hardcoded timezone (`-4` catches you in winter)

`datetime.now(timezone(timedelta(hours=-4)))` is EDT — correct ~Mar–Nov, then an
hour off all winter. Scalpers that gate sessions ("is_regular", EOD, entry
cutoff) silently run 60 minutes early/late for the whole EST season.

Fix: `from zoneinfo import ZoneInfo; NY = ZoneInfo("America/New_York")`. Do this
for EVERY `timedelta(hours=-4)` / `-5` you find.

```
grep -n "timedelta(hours=-4\|timedelta(hours=-5" *-scalper*.py
```

## 4. Stale limit fill at 1% below market (freefall hole)

`place_limit_sell(sym, qty, round(cur * 0.99, 2))` at EOD or circuit-breaker
prices a sell BELOW a fast market — the limit never fills and you keep the
position through the close or deeper loss.

Fix (canonical exit rule): **market sells during regular hours** (guaranteed
fill on a gap / freefall), limit only in extended hours. Add a
`place_market_sell(sym, qty, ...)` helper and route RTH exits through it.

- Hard-stop exit RTH = market sell.
- EOD flatten RTH = market sell.
- Circuit-breaker liquidation RTH = market sell.
- Extended hours = stop-limit / limit at current, `extended_hours=True`.

## 5. Ghost-chase throttle (top-5 churn)

Documented strategy warns "avoid chasing if the top 5 is rapidly changing" but
shipped zero implementation. If 3+ of the top-5 rotate between scans the board
is too unstable to chase — buying means catching yesterday's momentum into a
fade.

Implement: track `state["last_top5"]`; on each `execute_cycle`, churn =
`len(prev | cur) - len(prev & cur)`. If `prev` exists and churn >= 3, skip NEW
core entries this tick (still manage existing positions). Log `ghost_chase_skip`.

```python
prev_top5 = set(state.get("last_top5", []))
cur_top5  = set(top10[:CORE_TOP])
churn = len(prev_top5 | cur_top5) - len(prev_top5 & cur_top5) if prev_top5 else 0
ghost_chase = bool(prev_top5) and churn >= 3
state["last_top5"] = list(cur_top5)
```

## 6. Untracked broker positions (manual/desynced entry protection)

A position at the broker but ABSENT from `state["positions"]` is unprotected —
no stop armed, no monitoring. Manual entries and fills that landed between a
crash and state save create these.

Fix: ADOPT pass in `execute_cycle` — reconcile `/v2/positions` against state;
for any broker-held symbol not in state, adopt it with its `avg_entry_price`,
then arm + verify a protective stop immediately (skipping EOD window where Phase
4 owns exits). Log `adopt`.

## 7. Cooldown never resets (permanent entry gate)

`entries_halted` checks `if loss_streak >= LIMIT and now < cooldown_until`, but
once the time passed it left `cooldown_until` set forever, so the same expired
stale timestamp kept gating entries. Reset the streak + cooldown on expiry:

```python
if ds.get("loss_streak", 0) >= LIMIT:
    until = ds.get("cooldown_until")
    if until and now.isoformat() < until:
        return True, f"cooldown until {until}"
    elif until:
        ds["loss_streak"] = 0
        ds["cooldown_until"] = None
return False, ""
```

## 8. Kill switch (file-based, flatten-all)

In this system a `scripts/kill_switch.flag` file is the emergency stop checked
at the top of `execute_cycle()` before ANY action: if it exists, cancel all
orders, place limit sells on every open position, mark state flattened +
`kill_switch_engaged=True`, print + return. Do NOT auto-delete the flag — the
admin removes it after resolving the cause, or it re-fires every tick.

## 9. Orphaned dangerous scripts

Reconcile every script against cron/scheduler references before trusting it:
`grep -rn "name" cron/jobs.json` and `schtasks /query`. A stale script
(`trailing_stop.py` here) referenced by no cron still looks like "the risk
owner" but hits dead ports and inverts logic (stop computed from
`max(cost_basis, market_value)`, unrealized summed as realized). Quarantine it
(`mv to _quarantined_<ts>/name.DISABLED.py`) rather than leave it in the path.

## Verification discipline

- `python -m py_compile <file>` after edits; lint via AST-based invariant check
  (log_market_status present, confirm_fill polls, cancel-before-close, kill
  switch, adopt, ghost-chase, market-sell helper, ZoneInfo tz).
- If the venv lacks pytest, don't block — run the AST invariant check directly
  against the source (see step 3 of the main audit / this session's verify).
- Commit a `docs/audit-fix-<date>.md` change log so the durable record survives.
