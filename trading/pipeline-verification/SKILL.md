---
name: pipeline-verification
description: >
  Verify technical parity between backtest and live trading at each pipeline stage.
  Feed identical inputs through both systems, compare outputs to catch divergence
  before it costs money. Based on ml4t/ch25 patterns. Use when deploying a strategy
  from backtest to live, or when live performance diverges from backtest results.
category: trading
---

# Pipeline Verification (Backtest vs Live)

Catch divergence between backtest and live BEFORE it loses money.
Based on ml4t Chapter 25 patterns.

## When This Applies

- Deploying backtested strategy to paper/live
- Live P&L diverges from backtest expectations
- After any data source, feature, or model change
- Monthly reconciliation audits

## Pipeline Stages (compare backtest vs live at EACH)

```
Raw Data → Features → Predictions → Signals → Orders → Fills
   ①          ②          ③           ④        ⑤       ⑥
```

### Stage 1: Raw Data Parity
```python
# Feed same symbol+timestamp to both systems
# Compare: OHLCV values, timestamps, adjustments
assert backtest_bar.close == live_bar.close
assert backtest_bar.timestamp == live_bar.timestamp
# Common divergence: adjustment differences, timezone, stale data
```

**Checklist:**
- [ ] Same data feed (IEX vs SIP matters)
- [ ] Same adjustment mode (split/dividend handling)
- [ ] Same timezone handling (UTC vs ET vs exchange-local)
- [ ] Same missing data handling (forward-fill vs drop)
- [ ] No look-ahead bias in backtest data

### Stage 2: Feature Parity
```python
# Compare computed features at same timestamp
# MA, RSI, MACD, custom features must match exactly
for feature in ['ma_20', 'rsi_14', 'macd_signal']:
    bt_val = backtest_features[feature].iloc[-1]
    live_val = live_features[feature].iloc[-1]
    assert abs(bt_val - live_val) < 1e-6, f"{feature} diverged"
```

**Checklist:**
- [ ] Same lookback windows
- [ ] Same rolling computation methods
- [ ] Same NaN handling (pandas vs polars differences)
- [ ] Feature store version pinned

### Stage 3: Prediction Parity
```python
# Feed same features to same model
# Compare: predicted probabilities, class labels
bt_pred = backtest_model.predict(features)
live_pred = live_model.predict(features)
assert bt_pred == live_pred  # Must be identical with same model version
```

**Checklist:**
- [ ] Same model version (serialized weights/files)
- [ ] Same preprocessing pipeline
- [ ] Same feature ordering
- [ ] Model file hash matches

### Stage 4: Signal Parity
```python
# Same prediction + same rules = same signal
# Compare: BUY/SELL/HOLD decisions, confidence scores
bt_signal = strategy.generate_signal(bt_prediction, bt_context)
live_signal = strategy.generate_signal(live_prediction, live_context)
assert bt_signal.action == live_signal.action
```

**Checklist:**
- [ ] Same strategy code (unified framework principle)
- [ ] Same position state
- [ ] Same risk checks applied
- [ ] Same market hours filter

### Stage 5: Order Parity
```python
# Same signal + same rules = same order
# Compare: symbol, quantity, order type, price
bt_order = strategy.generate_order(bt_signal)
live_order = strategy.generate_order(live_signal)
assert bt_order.symbol == live_order.symbol
assert bt_order.quantity == live_order.quantity
assert bt_order.order_type == live_order.order_type
```

### Stage 6: Fill Parity
```python
# Expected vs actual execution
# Compare: fill price, fill time, commissions
# This is where reality diverges most — track slippage
slippage = abs(fill_price - signal_price)
assert slippage < max_allowed_slippage
```

**Checklist:**
- [ ] Slippage within expected range
- [ ] Commissions match broker schedule
- [ ] Partial fills handled correctly
- [ ] Rejected orders logged and explained

## Divergence Response

| Divergence | Severity | Action |
|------------|----------|--------|
| Data mismatch >0.1% | HIGH | Pause strategy, investigate source |
| Feature mismatch | HIGH | Check lookback, NaN handling, version |
| Prediction mismatch | CRITICAL | Model file corrupted or version mismatch — halt |
| Signal mismatch | MEDIUM | Check position state, risk checks |
| Order mismatch | LOW | Expected — live has real constraints |
| Fill slippage >2% | HIGH | Check liquidity, order type, timing |

## Integration With Existing Stack

Your current tools map to this framework:
- **germ-strategy skill** = strategy code (unified across backtest/live)
- **forward_test_ross.py** = backtest reference
- **Fib Station /api/hermes/trades** = live fill records
- **bridge/ledger.py** = execution journal
- **Alpaca snapshots** = live data (but STALE during pre-market!)

## Automated Verification Script

```python
#!/usr/bin/env python
"""pipeline_verify.py - Compare backtest vs live at each stage"""
import json, hashlib
from pathlib import Path

def verify_model_parity(bt_model_path, live_model_path):
    bt_hash = hashlib.md5(Path(bt_model_path).read_bytes()).hexdigest()
    live_hash = hashlib.md5(Path(live_model_path).read_bytes()).hexdigest()
    return bt_hash == live_hash

def verify_data_parity(bt_bar, live_bar, tolerance=0.001):
    for field in ['open', 'high', 'low', 'close', 'volume']:
        bt_val = getattr(bt_bar, field)
        live_val = getattr(live_bar, field)
        if abs(bt_val - live_val) / max(bt_val, 1) > tolerance:
            return False, field
    return True, None

def verify_feature_parity(bt_features, live_features, tol=1e-6):
    mismatches = []
    for key in bt_features:
        if key in live_features:
            if abs(bt_features[key] - live_features[key]) > tol:
                mismatches.append(key)
    return len(mismatches) == 0, mismatches

# Run full pipeline verification
def run_pipeline_check(bt_snapshot, live_snapshot, model_path_bt, model_path_live):
    results = {}
    ok, field = verify_data_parity(bt_snapshot['bar'], live_snapshot['bar'])
    results['data'] = {'pass': ok, 'detail': field}
    results['model'] = {'pass': verify_model_parity(model_path_bt, model_path_live)}
    ok, mismatches = verify_feature_parity(bt_snapshot['features'], live_snapshot['features'])
    results['features'] = {'pass': ok, 'detail': mismatches}
    return results
```

## Reference

- ml4t Chapter 25: "Pipeline Verification" (Section 25.6)
- ml4t/live library: `pip install ml4t-live`
- Your stack: `germ-strategy` skill, `forward_test_ross.py`, `bridge/ledger.py`
