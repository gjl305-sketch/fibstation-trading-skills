# Bot Parameter Alignment Audit — June 23, 2026

## Problem

The actual parameters in `stock-gapper-trader.py` do not match the strategy requirements documented in both skills and the user's stated rules. The file still has June 19 "aggressive mode" settings despite performance showing -$5,547 P&L across 395 trades (41.5% win rate).

## Current vs Required Parameter Comparison

| Parameter | Current (file) | Strategy Requires | Impact |
|-----------|:---:|:---:|--------|
| MIN_GAP_PCT | 1.5% | 7%+ | 1.5% catches noise; only top movers qualify at 7%+ |
| MIN_REL_VOL | 1.0x | 4x+ | 1x = any baseline, no momentum signal; 4x confirms real interest |
| MIN_DOLLAR_VOL | $25K | $1M+ | $25K = illiquid trash; $1M = real liquidity |
| MAX_SPREAD_PCT | 5.0% | 0.5% | 5% spread = instant -2.5% round trip cost; 0.5% is reasonable |
| PRICE_MIN | $0.25 | $1.00 | $0.25 = lottery tickets; $1+ = actual traded stocks |
| PENNY_LOSS_LIMIT | 10 | 1 | "One penny loss = done for day" per user |
| LOSS_LIMIT | 999 | 2 | 999 = no circuit breaker; 2 consec losses = 2h cooldown |
| MAX_POSITIONS | 25 | 5 | 25 = everything; top 5 is the stated strategy |
| HARD_STOP_PCT | 5.0% | 3.5% | -3.5% is the user's stated hard rule |
| MAX_POSITIONS_PER_SECTOR | 10 | 2 | 10 = no real diversification |

## Missing Features (None Exist Across Any Bot)

1. **News catalyst filter**: TradingView returns a `description` column. Simple keyword parsing ("announced", "FDA", "approves", "reports", "launch", "contract", "merger") would catch catalyst names. No bot does this.

2. **Float enforcement**: `aggressive-momentum-scanner.py` fetches `float_shares_outstanding` but doesn't reject anything. No bot enforces float <10M programmatically despite it being a core strategy rule.

3. **MACD on correct timeframe**: User explicitly stated "24-hour MACD is useless" — MACD is useful on 1-5 minute timeframes only. Every bot that uses MACD uses daily candles. The stock-gapper-trader checks daily MACD which is a no-op for intraday scalps.

## SECTOR_MAP Misclassifications

The bot maps unknown tickers to arbitrary sectors:

| Ticker | Current Sector | Correct | 
|--------|:---:|:---:|
| DSY | "semis" | Not a semiconductor — momentum small-cap |
| EDHL | "semis" | Not a semiconductor — momentum small-cap |
| UBXG | "semis" | Not a semiconductor — momentum small-cap |
| LESL | "semis" | Not a semiconductor — momentum small-cap |
| GELS | "semis" | Not a semiconductor |
| OBAI | "semis" | Not a semiconductor |
| CFOR | "semis" | Not a semiconductor |

These misclassifications dilute the sector diversification limit. When these run alongside real semis, the cap doesn't prevent correlated risk meaningfully.

## Verification

After parameter changes, verify:
```bash
grep -E "^(MIN_|MAX_|STOP_|PRICE_|GAP_|MACD_|HARD_STOP|PENNY_LOSS|LOSS_LIMIT)" \
  /c/Users/germi/AppData/Local/hermes/scripts/stock-gapper-trader.py
```
Then force-run the bot cron to confirm it still processes correctly.