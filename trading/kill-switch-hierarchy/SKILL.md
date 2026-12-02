---
name: kill-switch-hierarchy
description: >
  4-level kill switch hierarchy for live trading: pause signals, cancel orders,
  flatten positions, full shutdown. Crash-safe state persistence. Based on
  ml4t/ch25 patterns. Use when building or operating live trading safety systems.
category: trading
---

# Kill Switch Hierarchy

4 levels of emergency response. Each level is MORE aggressive.
All levels persist across process restarts (atomic JSON writes).

## When This Applies

- Building live trading safety systems
- Emergency response during runaway trading
- Drawdown exceeds thresholds
- System malfunction or data feed failure
- Regulatory/compliance requirements

## Hierarchy (escalate as needed)

### Level 1: Pause Signals
**Effect:** Stop generating new trade signals. Existing positions unchanged.
**Trigger:** Minor anomaly (stale data, model confidence drop)

```python
class KillSwitch:
    def __init__(self, state_file=".kill_switch_state.json"):
        self.state_file = Path(state_file)
        self.state = self._load_state()

    def pause_signals(self, reason="manual"):
        self.state["signals_paused"] = True
        self.state["pause_reason"] = reason
        self.state["pause_time"] = datetime.utcnow().isoformat()
        self._save_state()
        log(f"LEVEL 1: Signals paused — {reason}")

    def resume_signals(self):
        self.state["signals_paused"] = False
        self.state["pause_reason"] = None
        self._save_state()
        log("LEVEL 1: Signals resumed")
```

### Level 2: Cancel Orders
**Effect:** Cancel all pending orders. No new orders accepted.
**Trigger:** Moderate risk breach (daily loss limit, order rate limit)

```python
    async def cancel_all_orders(self, broker, reason="risk_breach"):
        pending = await broker.get_orders(status="open")
        for order in pending:
            await broker.cancel_order(order.order_id)
        self.state["orders_cancelled"] = True
        self.state["cancel_reason"] = reason
        self.state["cancel_time"] = datetime.utcnow().isoformat()
        self._save_state()
        log(f"LEVEL 2: {len(pending)} orders cancelled — {reason}")
```

### Level 3: Flatten Positions
**Effect:** Close all open positions at market. Highest urgency.
**Trigger:** Severe drawdown, kill switch activation, system malfunction

```python
    async def flatten_all(self, broker, reason="drawdown_breach"):
        positions = await broker.get_positions()
        for pos in positions:
            side = "sell" if pos.qty > 0 else "buy"
            await broker.submit_order(
                symbol=pos.symbol,
                qty=abs(pos.qty),
                side=side,
                order_type="market"
            )
        self.state["positions_flattened"] = True
        self.state["flatten_reason"] = reason
        self.state["flatten_time"] = datetime.utcnow().isoformat()
        self.state["flatten_count"] = len(positions)
        self._save_state()
        log(f"LEVEL 3: {len(positions)} positions flattened — {reason}")
```

### Level 4: Full Shutdown
**Effect:** Cancel orders, flatten positions, disconnect broker, exit process.
**Trigger:** Catastrophic failure, manual emergency stop

```python
    async def full_shutdown(self, broker, reason="emergency"):
        log(f"LEVEL 4: FULL SHUTDOWN — {reason}")
        await self.cancel_all_orders(broker, reason)
        await self.flatten_all(broker, reason)
        await broker.disconnect()
        self.state["shutdown"] = True
        self.state["shutdown_reason"] = reason
        self.state["shutdown_time"] = datetime.utcnow().isoformat()
        self._save_state()
        log("LEVEL 4: Broker disconnected. Process will exit.")
        sys.exit(1)
```

## Automatic Triggers

```python
class AutoKillSwitch(KillSwitch):
    def __init__(self, config, broker, **kwargs):
        super().__init__(**kwargs)
        self.config = config  # LiveRiskConfig
        self.broker = broker

    async def check(self, portfolio_value):
        # Level 1: Stale data
        staleness = time.time() - self.last_data_time
        if staleness > self.config.max_data_staleness_seconds:
            self.pause_signals(f"data_stale_{staleness:.0f}s")

        # Level 2: Daily loss
        daily_loss = self.high_water_mark - portfolio_value
        if daily_loss > self.config.max_daily_loss:
            await self.cancel_all_orders(self.broker, "daily_loss_breach")

        # Level 3: Max drawdown
        drawdown_pct = daily_loss / max(self.high_water_mark, 1)
        if drawdown_pct > self.config.max_drawdown_pct:
            await self.flatten_all(self.broker, "drawdown_breach")

        # Level 4: Catastrophic (loss > 10% in single session)
        if drawdown_pct > 0.10:
            await self.full_shutdown(self.broker, "catastrophic_drawdown")
```

## State Persistence (crash-safe)

```python
import json, tempfile, os

def _save_state(self):
    """Atomic write — survives process crashes"""
    tmp = self.state_file.with_suffix(".tmp")
    with open(tmp, "w") as f:
        json.dump(self.state, f, indent=2)
    os.replace(str(tmp), str(self.state_file))  # POSIX atomic

def _load_state(self):
    try:
        return json.loads(self.state_file.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            "signals_paused": False,
            "orders_cancelled": False,
            "positions_flattened": False,
            "shutdown": False,
        }
```

## Risk Config (ml4t/live pattern)

```python
@dataclass
class LiveRiskConfig:
    # Shadow mode
    shadow_mode: bool = True

    # Position limits
    max_position_value: float = 50_000
    max_position_shares: int = 1000
    max_total_exposure: float = 200_000
    max_positions: int = 20

    # Order limits
    max_order_value: float = 10_000
    max_order_shares: int = 500
    max_orders_per_minute: int = 10

    # Loss limits (auto-trigger kill switch)
    max_daily_loss: float = 5_000
    max_drawdown_pct: float = 0.05

    # Price protection (fat finger guard)
    max_price_deviation_pct: float = 0.05
    max_data_staleness_seconds: int = 60
    dedup_window_seconds: float = 1.0

    # Kill switch
    kill_switch_enabled: bool = True
    state_file: str = ".kill_switch_state.json"
```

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
| `bracket_order_wrapper.py` | Level 1-2 (stop-loss + cancel) |
| `position_ratchet.py` | Level 1 (ATR trailing, profit lock) |
| `Alpaca MCP` | Level 2-3 (cancel/flatten via API) |
| `Fib Station /api/hermes/*` | Monitoring (feed kill switch checks) |
| `bridge/ledger.py` | Execution journal (log all kill events) |

## Deployment Progression (ml4t pattern)

1. **Shadow mode** (1-2 weeks): Track positions virtually, no real orders
2. **Paper trading** (2-4 weeks): Test with paper account
3. **Live micro** (1-2 weeks): Small positions ($100-500)
4. **Live small** (ongoing): Gradual size increase

## Operator Checklist

Before enabling kill switch on live:
- [ ] State file path configured and writable
- [ ] All 4 levels tested with broker API
- [ ] Atomic write verified (kill process mid-write, verify state survives)
- [ ] Auto-triggers calibrated to your risk tolerance
- [ ] Telegram notification on each level activation
- [ ] Manual override path documented

## Reference

- ml4t Chapter 25: "Operational Readiness" (Section 25.7)
- ml4t/live library: `SafeBroker` class with 16-parameter risk config
- Your stack: `bracket_order_wrapper.py`, `position_ratchet.py`
