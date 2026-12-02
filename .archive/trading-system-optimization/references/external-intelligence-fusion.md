# External Intelligence Fusion for Trading Signals

## Pattern: World Monitor Catalyst Finder

**Date**: 2026-06-6-30
**Source session**: World Monitor deployment + Moomoo neural trader A/B test

Combine external news/geopolitical intelligence with proprietary scanners to predict biggest gainers. This pattern uses [World Monitor](https://github.com/koala73/worldmonitor) (open-source global intelligence dashboard, AGPL-3.0) deployed locally.

### Architecture

```
World Monitor (news RSS + geo signals)
    ↓ catalyst_output.json
Catalyst Finder (scripts/worldmonitor-catalyst-finder.py)
    ↓ bonus score per symbol
Neural Gate (heuristic or Ruflo MCP when 100+ trades)
    ↓ win probability
Level 2 Confirmation (Moomoo SDK order book)
    ↓ confirm/caution/skip
Execute (Moomoo SIMULATE or Alpaca paper)
```

### Setup

1. Clone + install World Monitor: `git clone ... && cd worldmonitor && npm install`
2. Run finance variant: `npx cross-env VITE_VARIANT=finance vite --port 3000`
3. Copy `scripts/worldmonitor-catalyst-finder.py` to your scripts dir
4. Wire catalyst bonus into your trading scripts via `check_catalyst(symbol)`

### Catalyst Scoring

Each headline matched against keyword patterns (earnings beat, FDA approval, merger, etc.). Score per symbol aggregated. Bonus added to neural confidence when catalyst finder flags the same symbol.

### Ross-Gap Confirmation

Price-only targets with 25%+ gaps that don't appear in news are flagged separately as "Ross-style gap targets" — high reward but no catalyst confirmation.

## A/B Test Architecture for Agent Strategies

**Pattern**: Create a parallel `_neural` variant of your trading script alongside baseline, both writing to the same decision_log.jsonl with `"variant": "baseline"` vs `"variant": "neural_enhanced"` fields.

### Why not modify baseline?

- The baseline is production-proven. Changing it introduces regression risk.
- Parallel variants let you compare win-rate and profit-factor comparatively.
- When variant wins 2+ consecutive weeks, merge its logic into baseline.

### Implementation

```
scripts/
  moomoo_realtime_trader.py      # baseline: scan → L2 → execute
  moomoo_neural_trader.py        # variant: scan → L2 → neural gate → catalyst → execute
  logs/
    decision_log.jsonl           # both write here with "variant" tag
```

### Decision Log Analysis

```python
# Compare variants:
baseline_trades = [t for t in trades if t["variant"] == "baseline"]
neural_trades = [t for t in trades if t["variant"] == "neural_enhanced"]

baseline_wr = sum(1 for t in baseline_trades if t["pnl"] > 0) / len(baseline_trades)
neural_wr = sum(1 for t in neural_trades if t["pnl"] > 0) / len(neural_trades)
```

### Merge Criteria

- Neural variant wins for **2+ consecutive weeks**
- Minimum **20 trades** per variant for statistical significance
- Neural confidence is **> 0.55** on average (below = undertrained, don't trust)

## Neural Prediction Fallback Pattern

When Ruflo neural models are undertrained (< 100 trades), query returns ~0.33 confidence (random). **Don't gate on it** — use local heuristic instead.

### Heuristic Rules (Ross Scalping)

| Feature | Sweet Spot | Score Contribution |
|---------|-----------|-------------------|
| Gap % | 30–80% | +0.25 |
| Rel Volume | 3–10x | +0.25 |
| Dollar Volume | $500M–$5B | +0.20 |
| Spread | < 0.5% | +0.15 |
| MACD bullish | yes | +0.10 |
| Strength | > 70/100 | +0.05 |

### When Models Mature (100+ trades)

The same features are fed to Ruflo neural models via `mcp_ruflo_neural_predict()`. Replace the heuristic with actual model predictions when average confidence exceeds 0.55. Keep heuristic as fallback if model prediction fails (subprocess timeout, daemon down).
