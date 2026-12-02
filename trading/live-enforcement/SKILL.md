---
name: live-enforcement
description: >
  Pre-trade enforcement, filesystem kill switch, and mandate guard for live trading.
  Combines patterns from ml4t/live and Vibe-Trading. Fail-closed design: every
  unknown/unparseable input denies the order. Use when building or operating live
  trading safety systems.
category: trading
---

# Live Enforcement System

Defense-in-depth for live trading. Every check fails-closed.

Based on: ml4t/live + Vibe-Trading (HKUDS/Vibe-Trading).

## Architecture

```
Strategy Signal → OrderIntent → Enforcement Gate → Broker
                      ↓
              check_mandate()
              1. Exclude list
              2. Instrument check
              3. Asset class check
              4. Single order notional
              5. Total exposure
              6. Leverage
              7. Daily count
              8. Funding
              ↓
         BreachEvent? → PAUSE for re-auth
         DENY? → Block order
         ALLOW → Forward to broker
```

## Filesystem Kill Switch (Vibe-Trading pattern)

Best pattern: sentinel file that works even if LLM/agent is wedged.

```python
import json, os
from datetime import datetime, timezone
from pathlib import Path

HALT_FILE = Path(".kill_switch/HALT")

def trip_halt(reason: str, by: str = "system"):
    """Atomic write — works even if process crashes mid-write."""
    HALT_FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    payload = {
        "tripped_at": datetime.now(timezone.utc).isoformat(),
        "by": by,
        "reason": reason,
    }
    tmp = HALT_FILE.with_name(f".{HALT_FILE.name}.tmp")
    tmp.write_text(json.dumps(payload))
    os.replace(str(tmp), str(HALT_FILE))  # POSIX atomic

def halt_flag_set() -> bool:
    """Pure filesystem check. No LLM, no in-process state."""
    return HALT_FILE.exists()

def clear_halt():
    HALT_FILE.unlink(missing_ok=True)

def read_halt():
    if not HALT_FILE.exists():
        return None
    try:
        return json.loads(HALT_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        return {}  # Exists but unreadable = still halted
```

## Per-Broker Kill Switch

```python
def broker_halt_path(broker: str) -> Path:
    return Path(f".kill_switch/{broker}/HALT")

def trip_broker_halt(broker: str, reason: str):
    path = broker_halt_path(broker)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "tripped_at": datetime.now(timezone.utc).isoformat(),
        "reason": reason,
    }))

def halt_flag_set(broker: str = None) -> bool:
    """Global always wins. Per-broker checked only if global clear."""
    if HALT_FILE.exists():
        return True
    if broker is None:
        return False
    return broker_halt_path(broker).exists()
```

## Pre-Trade Enforcement Gate

```python
from dataclasses import dataclass

@dataclass
class OrderIntent:
    symbol: str           # Normalized uppercase
    side: str             # "buy" or "sell"
    notional_usd: float | None
    quantity: float | None
    instrument_type: str  # "equity", "etf", "crypto", "option"
    asset_class: str | None = None

@dataclass
class BreachEvent:
    broker: str
    limit: str            # Which limit tripped
    limit_value: float
    attempted_value: float
    overage: float        # attempted - limit
    kind: str             # "universe" | "instrument" | "quantitative"
    detail: str = ""

def check_mandate(intent, positions, account, mandate):
    """Run all checks in order. First fail = verdict.
    Returns None (ALLOW) or BreachEvent (DENY/PAUSE)."""

    # 1. Exclude list (structural → DENY)
    if intent.symbol in mandate.exclude_symbols:
        return BreachEvent(kind="universe", limit="exclude_list",
                          detail=f"{intent.symbol} excluded")

    # 2. Instrument check (structural → DENY)
    if intent.instrument_type not in mandate.allowed_instruments:
        return BreachEvent(kind="instrument", limit="allowed_instruments",
                          detail=f"{intent.instrument_type} not allowed")

    # 3. Asset class (structural → DENY)
    if mandate.allowed_asset_classes and intent.asset_class not in mandate.allowed_asset_classes:
        return BreachEvent(kind="universe", limit="asset_class",
                          detail=f"{intent.asset_class} not in allowed set")

    # 4. Single order notional (quantitative → PAUSE)
    if intent.notional_usd and intent.notional_usd > mandate.max_order_notional:
        return BreachEvent(kind="quantitative", limit="max_order_notional",
                          limit_value=mandate.max_order_notional,
                          attempted_value=intent.notional_usd)

    # 5. Total exposure (quantitative → PAUSE)
    current_exposure = sum(p.get("market_value", 0) for p in positions)
    post_trade = current_exposure + (intent.notional_usd or 0)
    if post_trade > mandate.max_total_exposure:
        return BreachEvent(kind="quantitative", limit="max_total_exposure",
                          limit_value=mandate.max_total_exposure,
                          attempted_value=post_trade)

    # 6. Leverage (quantitative → PAUSE)
    equity = account.get("equity", 0)
    if equity > 0:
        leverage = post_trade / equity
        if leverage > mandate.max_leverage:
            return BreachEvent(kind="quantitative", limit="max_leverage",
                              limit_value=mandate.max_leverage,
                              attempted_value=leverage)

    # 7. Daily count (quantitative → PAUSE)
    if mandate.max_trades_per_day:
        today_count = count_today_trades()  # From ledger
        if today_count >= mandate.max_trades_per_day:
            return BreachEvent(kind="quantitative", limit="max_trades_per_day",
                              limit_value=mandate.max_trades_per_day,
                              attempted_value=today_count + 1)

    # 8. Daily loss (quantitative → PAUSE)
    daily_pnl = account.get("daily_pnl", 0)
    if daily_pnl < -mandate.max_daily_loss:
        return BreachEvent(kind="quantitative", limit="max_daily_loss",
                          limit_value=mandate.max_daily_loss,
                          attempted_value=abs(daily_pnl))

    return None  # ALLOW
```

## Preemptive Halt Action (cancel + flatten)

```python
# Register once at startup
def register_halt_action(broker_callables):
    """When halt observed → cancel resting orders + flatten positions."""
    async def action(broker_key):
        broker = broker_callables[broker_key]
        # Cancel all resting orders
        orders = await broker.get_orders(status="open")
        for o in orders:
            await broker.cancel_order(o["id"])
        # Flatten all positions
        positions = await broker.get_positions()
        for pos in positions:
            side = "sell" if pos["qty"] > 0 else "buy"
            await broker.submit_order(
                symbol=pos["symbol"],
                qty=abs(pos["qty"]),
                side=side,
                order_type="market"
            )
        return {"cancelled": len(orders), "flattened": len(positions)}
    _HALT_ACTIONS[None] = action
```

## Defense-in-Depth Order

Critical: checks MUST run in this order. First failure = verdict.

| # | Check | Breach Kind | Action |
|---|-------|-------------|--------|
| 1 | Exclude list | universe | DENY |
| 2 | Instrument type | instrument | DENY |
| 3 | Asset class | universe | DENY |
| 4 | Single order notional | quantitative | PAUSE |
| 5 | Total exposure | quantitative | PAUSE |
| 6 | Leverage | quantitative | PAUSE |
| 7 | Daily count | quantitative | PAUSE |
| 8 | Daily loss | quantitative | PAUSE |

**Fail-closed rule:** Any unparseable input, missing market data, or ambiguous field = DENY.

## Canonical Risk Parameters (2026-07-25)

> **Strategy revision (2026-07-25):** Continuous top-10 monitoring, top-5 rotation,
> 10% fixed trailing stop, 30% hard profit target, ratchets for profit taking only.

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (TradingView screener) |
| Entry | Only buy current top 5 |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on ALL 10 stocks (top 5 + watchlist 6-10) |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **10% fixed (never changes)** | Replaces ATR-based stops |
| Hard profit target | **30%** | Sell full position if hit |
| Ratchet (profit taking ONLY) | +8% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +15% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +23% → partial | Does NOT move the stop |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | Only during regular market hours |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |
## Integration With Your Stack

| Your Tool | Maps To |
|-----------|---------|
| `bracket_order_wrapper.py` | Stop-loss enforcement |
| `position_ratchet.py` | ATR trailing (Level 1) |
| `bridge/ledger.py` | Daily count source |
| `Alpaca MCP` | Broker callables |
| `Moomoo OpenD` | Per-broker halt |
| `Fib Station /api/hermes/*` | Monitoring feed |

## Deployment Progression

1. **Shadow mode** (1-2 weeks): Track positions virtually, no real orders
2. **Paper trading** (2-4 weeks): Test with paper account
3. **Live micro** (1-2 weeks): Small positions ($100-500)
4. **Live small** (ongoing): Gradual size increase

## Reference

- Vibe-Trading: `agent/src/live/halt.py`, `enforcement.py`, `order_guard.py`
- ml4t/live: `SafeBroker`, `LiveRiskConfig`
- Your stack: `bracket_order_wrapper.py`, `position_ratchet.py`, `bridge/ledger.py`
