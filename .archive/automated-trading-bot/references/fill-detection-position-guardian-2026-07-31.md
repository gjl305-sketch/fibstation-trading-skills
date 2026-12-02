# Fill Detection & Position Guardian Architecture (2026-07-31)

## Fill Detection — 3 Redundant Paths

Every order the scalper places must be detected as filled or dropped. If the fill is missed, the position is reconciled away with no stop → losses compound silently.

| Path | Source | Latency | Coverage |
|------|--------|---------|----------|
| **1. Fib Station WS** | AlpacaAccountStreamAdapter → `_record_broker_event()` writes shared `trade_ledger.jsonl` | ~1-2s | Only when Fib Station is running |
| **2. Scalper WS thread** | `start_alpaca_ws_listener()` → daemon thread on `wss://paper-api.alpaca.markets/stream` | ~1-2s | Always when scalper has run at least once |
| **3. REST poll** | Reconcile block queries `get_orders(closed)` for order status | Next cron cycle (30-120s) | Never fails — works even if Fib and WS threads are down |

### Implementation Rules

1. **All 3 paths must write to the SAME file**: `trade_ledger.jsonl` (located at `SCRIPTS_DIR / "logs" / trade_ledger.jsonl`)
2. **Mark source** in each entry: `"source": "fib-station-ws"`, `"direct-ws"`, or `"rest-poll"`
3. **Dedupe by order_id** — `ledger_fills_for(order_ids)` only needs one fill per order_id; multiple writes with same id are fine (dict merge)
4. **WS thread must be idempotent** — starts only once per process (`_ALPACA_WS_STARTED` guard)
5. **WS thread must auto-reconnect** — infinite reconnect loop with 5s delay, daemon=True so it dies with the scalper

### Position Guardian Re-Enablement

The `position_guardian.py` module exists at `scripts/position_guardian.py` but was never wired into a cron job. It provides:
- `check_positions(ledger, get_price, get_bars, cancel_stop, place_stop, market_sell)` → list of actions

To re-enable the position guardian as a cron job:
1. Create a wrapper script `scripts/run_position_guardian.py` that imports `position_guardian`:
```python
#!/usr/bin/env python3
"""Cron wrapper for position_guardian.py — runs every 1 minute during trading hours."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import position_guardian

def main():
    # Check if we're in trading hours
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    et = now.astimezone(timezone(timedelta(hours=-4)))
    if not (4 <= et.hour < 16):
        print("[guardian] outside trading hours (4AM-4PM ET), skipping")
        return
    # Wire the module's callbacks to live data
    actions = position_guardian.check_positions(
        ledger=_load_ledger(),
        get_price=_get_price,
        get_bars=_get_bars,
        cancel_stop=_cancel_stop,
        place_stop=_place_stop,
        market_sell=_market_sell,
    )
    print(f"[guardian] {len(actions)} actions")
    if actions:
        print(json.dumps(actions))

if __name__ == "__main__":
    main()
```

2. Create cron job:
```
hermes cron create \
  --name position-guardian-minutely \
  --schedule "*/1 4-15 * * 1-5" \
  --script run_position_guardian.py \
  --no-agent true
```

3. Verify:
```
source .env && python scripts/run_position_guardian.py
```

## State-Broker Reconciliation Architecture

The scalper's `state.json` and the Alpaca broker can diverge. Every cycle must reconcile:

1. **Convert list to dict**: Alpaca's `GET /v2/positions` returns a JSON array. Store as `{symbol: position}` dict.
2. **Compare quantities**: If broker qty differs from state qty by >10%, write broker qty to state.json with "forced sync" log entry.
3. **Adopt broker positions**: If broker has a position not in state.json, add it (discovered, not entered this cycle).
4. **Delay state deletion**: If state has a position not in broker, hold for 2 minutes before deleting (fill may be pending).
5. **Immediate stop placement**: After reconciling + confirming fill, place stop IMMEDIATELY — don't wait for the next cycle. The stop goes in the same cycle as the fill detection.

## Cron Jobs for Position Management

| Cron | Schedule | Purpose |
|------|----------|---------|
| `position-guardian-minutely` | `*/1 4-15 * * 1-5` | Runs position_guardian.check_positions every minute during trading hours |
| `ruthless-momentum-scalper` | `*/2 3-14 * * 1-5` | Main entry/exit logic (every 2 min) |
| `position-alert-cycle` | `*/1 3-14 * * 1-5` | Price alerts for tracked positions |
| `health-watchdog` | `*/15 * * * *` | Checks all services are responsive |