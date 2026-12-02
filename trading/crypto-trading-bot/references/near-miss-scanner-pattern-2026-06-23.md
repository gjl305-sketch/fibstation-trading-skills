# Near-Miss Scanner Pattern (2026-06-23)

## Scenario
Scanner returns `[SILENT]` but diagnostic shows coins passing early filter stages. This indicates market conditions are close to triggering but not quite there — valuable for understanding momentum state.

## Diagnostic Output Pattern
```
Stage 1 (Volume > $5M + spike 1.5x avg): 1 coins
   - AAVE: vol $176M, spike 2.0x
Stage 2 (Momentum + RSI<70): 1 coins
   - AAVE: momentum 2.1%, RSI 51.5
Stage 3 (MACD bullish): 0 coins
```

## Interpretation
When a coin passes Stage 1 and Stage 2 but fails Stage 3 (MACD), this indicates:
- **Volume condition MET**: The coin has real trading interest (2.0x spike is strong)
- **Momentum condition MET**: Price is trending up with healthy RSI (not overbought)
- **MACD condition FAILED**: Trend confirmation missing — histogram negative or MACD below signal

## Action Items
1. **No trade placed** — Scanner correctly requires all 3 gates
2. **Monitor timeframe** — MACD may flip bullish within next few bars
3. **Watch for follow-through** — High volume spike without MACD confirmation sometimes precedes consolidation rather than continuation

## Key Fields to Log
- `symbol`: The near-miss coin (AAVE in this case)
- `vol_ratio`: 2.0x (strong, but not extreme)
- `momentum_pct`: 2.1% (meets threshold of >0.3%)
- `rsi`: 51.5 (healthy, not overbought)
- `macd_histogram`: -0.080133 (negative — primary failure reason)

## Market Condition Signal
When ALL coins have volume ratios <0.5x (like BTC 0.42x, ETH 0.95x, etc.), the market is in a **low momentum state**. No compelling scalp opportunities exist because there's no volume confirmation at scale.