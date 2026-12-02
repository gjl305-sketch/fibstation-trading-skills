# Stops Still Not Firing After List→Dict Fix (2026-08-03)

## Symptom
The 10% hard-stop still never fires. Positions bleed to -28% (EZRA), -44% (YYAI)
well past the 10% stop. The list→dict normalization from
`get-positions-list-not-dict-2026-07-31.md` is already applied and positions
ARE in the broker, yet no stop executes.

## Root Cause — THREE stacked bugs

### 1. Broker-held positions never enter `state["positions"]` → stop loop never sees them
The monitor loop iterates ONLY `state["positions"]`:
```python
for sym in list(state.get("positions", {}).keys()):   # ← only tracked state
    pos_info = state["positions"][sym]
    ...
    # HARD STOP check
```
The reconcile logic DROPS tracked-not-held and ADOPTS fills, but **never adopts a
broker-held position that isn't already in state**. If an entry's state write /
ledger-fill reconciliation desynced (crash, partial fill, fresh state file), the
position lives at the broker but the script never iterates it → **no stop is ever
checked**. This is the #1 cause of "stops not working."

**Fix** — after the fill-adopt reconcile, ADD a block that adopts any broker-held
position missing from state, arming its stop immediately:
```python
for sym, alp in list(alpaca_positions.items()):        # alpaca_positions = dict
    qty = float(alp.get("qty") or 0)
    if qty <= 0 or sym in state.get("positions", {}):
        continue
    broker_entry = float(alp.get("avg_entry_price") or 0)
    if broker_entry <= 0:
        continue
    levels = compute_levels(broker_entry)
    adopted = {"entry_price": broker_entry, "entry_confirmed": True,
               "entry_time": datetime.now(timezone.utc).isoformat(),
               "high_water_mark": broker_entry, "last_alert_price": broker_entry,
               "our_order_ids": [], "protective_kind": None,
               "protective_stop_price": None, "exiting": False, "exit_order_id": None}
    adopted.update(levels)
    state["positions"][sym] = adopted
    log_decision(SCAN_ID, sym, "reconcile",
        f"adopted untracked broker position qty={qty} entry=${broker_entry:.2f} [stop armed ${levels['stop']:.2f}]",
        {"symbol": sym, "entry_price": broker_entry, "qty": qty, "stop": levels["stop"]})
```
This guarantees every held position gets monitored and armed — even ones the script
didn't enter this run.

### 2. Hard stop used a LIMIT sell at the stop price → unfillable on a gap-down
```python
place_limit_sell(sym, int(abs(qty)), stop_price, ...)   # OLD
```
If price gaps BELOW the stop (market $2.49, stop was $3.12), a sell-limit at the
stop price cannot fill (limit sell must be at/above market). The order sits in
"new" forever and the position keeps bleeding.

**Fix** — user-confirmed rule: **market sell during regular hours** so the stop
guarantees the exit even through a gap. Limit sell only as an extended-hours
fallback:
```python
if is_regular:
    res = place_market_sell(sym, int(abs(qty)), API_KEY, SECRET_KEY)
    # if res ok: log "hard stop market ...% @ current_price", del state
else:
    res = place_limit_sell(sym, int(abs(qty)), stop_price, API_KEY, SECRET_KEY,
                           extended_hours=True)
```
`place_market_sell` didn't exist — add it mirroring `place_limit_sell` but with
`"type": "market"`.

### 3. `pos_info.get("stop")` returns a FLOAT, code indexed it as a dict
```python
levels = pos_info.get("stop")   # stop price is a float, e.g. 3.13
if not levels: ...
stop_price = levels["stop"]     # TypeError: 'float' object is not subscriptable
```
`compute_levels` stores `pos_info["stop"]` as a raw float. The code then treated
that float as a dict of levels.

**Fix**:
```python
stop_price = pos_info.get("stop")
if not stop_price:
    levels = compute_levels(entry)
    pos_info.update(levels)
    stop_price = levels["stop"]
```

## The list-vs-dict loader (context for #1/#3)
`get_positions(/v2/positions)` returns a **list**. Must normalize before any
dict-style access (`.get(sym)`, `.items()`), or the monitor loop itself crashes
with `AttributeError: 'list' object has no attribute 'items'`:
```python
raw = get_positions(API_KEY, SECRET_KEY)
if isinstance(raw, list):
    alpaca_positions = {p.get("symbol"): p for p in raw if p.get("symbol")}
else:
    alpaca_positions = raw or {}
```

## Verification
- `decision_log*.jsonl` shows `reconcile ... adopted untracked broker position ... [stop armed $X]`
- Then `stop ... hard stop market -28.3% @ $...` entries once price is below stop
- `GET /v2/positions` count drops after stops fire (stuck losers removed)

## Generalize
Any scalper that (a) only monitors `state["positions"]` and (b) receives a list
from `/v2/positions` will silently fail to protect orphaned broker positions.
The two fixes that close the loop: **adopt untracked broker positions into state**
and **market-sell on hard stop during regular hours**.
