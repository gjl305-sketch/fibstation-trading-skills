# Silent Scanner Diagnostic — Expected Behavior During Quiet Markets

## When [SILENT] Is Correct

The crypto-trading-bot-scanner.py returning `[SILENT]` is **NOT an error** — it correctly indicates no candidates passed all three entry gates:

1. **Volume Spike**: > 1.5x average hourly volume (REQUIRED)
2. **Momentum**: Price up in 1h AND RSI < 70 (REQUIRED)  
3. **MACD**: Bullish on real Alpaca 1h candles (REQUIRED)

All three must pass simultaneously. During quiet markets, expect 8/9 pairs to have volume ratio < 1.0x.

## Account State Check During [SILENT]

Even when returning `[SILENT]`, check:
- Equity: $147,481.35 (from positions)
- Cash: -$4,231.85 (negative = no crypto buying power)
- Position count: 3/3 max (Pool Strategy capacity exhausted)

Negative cash means the account has equity margin but **zero crypto buying power** — Alpaca will reject crypto orders with HTTP 403 even with profitable positions.

## What Quiet Market Looks Like

| Pattern | Volume Ratio | MACD Status | 1h Change | Action |
|---------|--------------|-------------|-----------|--------|
| Night/Early Morning (UTC) | 0.1x - 0.5x | Mostly BEARISH | < 0.5% | Expect [SILENT] |
| Weekend Low-Volume | 0.0x - 0.8x | Mixed | < 1% | Expect [SILENT] |
| Pre-Event | < 1.0x | NEUTRAL | Sideways | Expect [SILENT] |

## Key Insight

[SILENT] during quiet markets = **correct risk management**. Don't lower thresholds to chase action. Wait for genuine volume + momentum + MACD convergence.