# Three-Stage Filter Diagnostic — Debug Pattern for Silent Scanners

## When to Use
Run when `crypto-trading-bot-scanner.py` returns `[SILENT]` to understand which filter gates are blocking candidates.

## The Three Gates
1. **Stage 1: Volume Spike** — Current 3-bar avg volume > 1.5x overall avg (requires $5M+ base volume)
2. **Stage 2: Momentum + RSI** — Price momentum > 0.3% AND RSI < 70
3. **Stage 3: MACD Bullish** — Real Alpaca 1h candle MACD cross (MACD > Signal, Hist rising)

## Quick Diagnosis Pattern
Create `crypto-scanner-diagnostic.py` with inline EMA/MACD to output counts per stage:
- Stage 1: Report volume spike candidates with ratios
- Stage 2: Report momentum+RSI passing coins
- Stage 3: Report final MACD-bullish coins

## Common Quiet Market Patterns

| Time (UTC) | Typical Stage 1 | Typical Stage 2 | Typical Stage 3 |
|------------|-----------------|-----------------|----------------|
| 00:00-06:00 | 0-2 coins | 0-1 coin | 0 coins |
| Weekend | Low volume ratios | Flat momentum | Mixed/Bearish |
| Stablecoins dominate top volume | USDC/USDT pass | Fail momentum | N/A |

## Key Insight: Stablecoins Are False Positives
USDC/USDT pass volume filter (they have huge volume) but fail momentum (stable at $1). Always check final candidates are NOT stablecoins before trading.