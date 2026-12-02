# Session 2026-06-23 — Detailed Three-Stage Filter Breakdown

## Context
Scanner returned `[SILENT]` — no assets passed all three filters simultaneously. This reference documents the exact stage-by-stage filter results for diagnostic purposes.

## Stage 1: Volume Spike (>1.5x 24h average)

| Symbol | Pair | Vol Ratio | Passed? |
|--------|------|-----------|---------|
| USDC | USDC/USD | 3.83x | ✅ |
| DOGE | DOGE/USD | 1.81x | ✅ |
| LINK | LINK/USD | 4.40x | ✅ |
| BTC | BTC/USD | 0.37x | ❌ |
| ETH | ETH/USD | 0.89x | ❌ |
| SOL | SOL/USD | 0.71x | ❌ |
| ADA | ADA/USD | 0.40x | ❌ |
| AVAX | AVAX/USD | 0.21x | ❌ |
| UNI | UNI/USD | 1.49x | ❌ |
| AAVE | AAVE/USD | 0.98x | ❌ |
| DOT | DOT/USD | 1.22x | ❌ |
| XRP | XRP/USD | 0.11x | ❌ |

**Key insight**: Stablecoin USDC passes volume filter due to massive trading volume but will fail Stage 2 momentum.

## Stage 2: Momentum >0.3% AND RSI <70

| Symbol | Momentum | RSI | Passed? |
|--------|----------|-----|---------|
| UNI | +1.1% | 56.4 | ✅ |
| DOT | +0.3% | 61.1 | ✅ |
| LINK | +0.3% | 61.2 | ❌ (barely missed 0.3%) |
| SOL | +0.9% | 72.1 | ❌ (RSI overbought) |
| AVAX | +0.2% | 73.9 | ❌ |
| DOGE | -0.3% | 47.6 | ❌ (negative) |
| USDC | 0.0% | 68.7 | ❌ (stablecoin) |
| BTC | +0.3% | 64.5 | ❌ (barely missed 0.3%) |
| ETH | -0.0% | 50.9 | ❌ |
| ADA | -0.1% | 50.0 | ❌ |
| XRP | +0.1% | 55.1 | ❌ |
| AAVE | -1.9% | 46.4 | ❌ |

## Stage 3: MACD Bullish (real Alpaca 1h candles)

| Symbol | MACD Bullish | Hist Rising |
|--------|--------------|-------------|
| SOL | ✅ | — |
| XRP | ✅ | — |
| AVAX | ✅ | — |
| LINK | ✅ | — |
| UNI | ✅ | — |
| DOT | ✅ | — |
| BTC | ❌ | — |
| ETH | ❌ | — |
| ADA | ❌ | — |
| DOGE | ❌ | — |
| AAVE | ❌ | — |
| USDC | None (insufficient data) | — |

## Final Intersection — No Asset Passes All Three

| Symbol | Stage 1 | Stage 2 | Stage 3 | All Three? |
|--------|---------|---------|---------|------------|
| LINK | ✅ | ❌ | ✅ | ❌ |
| UNI | ❌ | ✅ | ✅ | ❌ |
| DOT | ❌ | ✅ | ✅ | ❌ |
| DOGE | ✅ | ❌ | ❌ | ❌ |
| SOL | ❌ | ❌ | ✅ | ❌ |
| USDC | ✅ | ❌ | ❌ | ❌ |

**Conclusion**: Market in consolidation phase. No strong volume spike + momentum + MACD alignment across any tradable crypto pair on Alpaca.

## Held Symbols Check
The scanner also correctly skipped assets already in positions:
- AAVE (held) — would have been filtered at Stage 1 anyway
- SOL (held) — passed Stage 3, failed Stage 1/2
- LINK (held) — passed Stage 1/3, failed Stage 2
- UNI (held) — passed Stage 2/3, failed Stage 1

## Diagnostic Command Used
```bash
python -c "
# Full diagnostic script run inline...
# See scanner for complete logic
"
```

Output showed 0 candidates passed all three gates → `[SILENT]` is correct behavior.