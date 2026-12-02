# get_positions() Returns List, Not Dict (2026-07-31) — CRITICAL

## Symptom
Scalper reconciles positions and drops EVERY tracked symbol every cycle. Decision log shows "tracked but not held and no confirmed fill — dropping" for every position. No stops ever placed because positions are orphaned.

## Root Cause
`GET /v2/positions` from Alpaca returns a **list** of position objects, not a dict keyed by symbol. The reconcile code does:

```python
alpaca_positions = get_positions(ALPACA_API_KEY, ALPACA_SECRET_KEY)
# alpaca_positions is a LIST: [{"symbol": "CYCU", "qty": 103119, ...}]

if sym in alpaca_positions:  # ALWAYS FALSE — string vs dict comparison
    alpaca_positions[sym]["qty"]  # Would TypeError: list indices must be integers
```

Python's `in` operator on a list checks if the value is an element of the list. `"CYCU" in [{"symbol": "CYCU", ...}]` is `False` because the list contains dicts, not strings.

Every position gets dropped because `sym in alpaca_positions` is always False, and the fallback `fills = ledger_fills_for(...)` returns empty if fills weren't logged to the local ledger file.

## Fix (Applied 2026-07-31)
```python
raw_positions = get_positions(ALPACA_API_KEY, ALPACA_SECRET_KEY)
if isinstance(raw_positions, list):
    alpaca_positions = {p["symbol"]: p for p in raw_positions if isinstance(p, dict)}
elif isinstance(raw_positions, dict):
    alpaca_positions = raw_positions
else:
    alpaca_positions = {}
```

## Verification
After fixing, run the scalper manually and check:
1. `state["positions"]` is NOT empty after reconcile
2. `decision_log.jsonl` shows `fill` entries (not just `reconcile` entries)
3. Open orders include trailing stops

## Generalize
ANY code that receives a list from `GET /v2/positions` must convert to dict before symbol lookups. Same applies to `GET /v2/orders` which also returns a list.

## Impact
This bug caused 103K shares of CYCU to be entered with zero stop-loss protection, resulting in ~$80K unrealized loss at one point.
