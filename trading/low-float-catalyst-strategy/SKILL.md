---
name: low-float-catalyst-strategy
description: Low-float catalyst momentum trading strategy. Trade stocks with float under 20M, volume spikes 3x-5x+, clear catalysts. Target 8-15%, hard stop -3.5%.
tags: [trading, low-float, catalyst, momentum, scalping]
---

# Low-Float Catalyst Strategy

## Core Principle
**PRICE MOVEMENT IS THE PRIMARY INDICATOR** — everything else is confirmation.
The user corrected this explicitly: don't lead with float/volume filters, lead with "is it moving?" Float and volume CONFIRM the move, they don't predict it.

## Priority Hierarchy (User-Corrected 2026-06-10)
1. **Price movement %** — always #1. Biggest % gainers of the day.
2. **Volume** — biggest = most liquidity = best entries. Confirms the move is real.
3. **Catalyst** — nice to have, not required. Explains WHY it's moving.
4. **Float** — matters less than the first two. Confirms explosive potential.

**Top 5 Rule:** If a stock is in the top 5 gainers of the day with massive volume, it's a top target regardless of price level or float. Penny stocks ($1-2 range) are fine if they have the movement + volume.

**Scanner:** `top-gainers-realtime.py` — scans all US stocks sorted by % change, no float/catalyst gating. Stars the top 5. Cron runs every 3 min during market hours.

## Strategy Overview
- **Primary Signal**: Price action — is the stock moving RIGHT NOW?
- **Float**: Under 20M (preferably under 10M) — confirms explosive potential
- **Volume**: 3x-5x+ average — confirms the move is real, not a blip
- **Catalyst**: News, buybacks, offerings, FDA, earnings — explains WHY it's moving
- **Entry**: First or second strong green candle after volume spike begins
- **Target**: 8-15% gains
- **Stop**: Hard -3.5% (no mental stops)
- **Scale Out**: 50% at +8-10%, trail remainder with -2% stop

## Entry Timing (Critical)
- **The edge is in EARLY entries, not late chases**
- Best entries: Pre-market 4:30-8:00 AM ET when first movers appear
- Avoid: Chasing stocks already up 100%+ after hours — the move already happened
- If you see MSW at +113% AH, that's confirmation of the strategy, not an entry signal
- Real entry was at $1.50-$2.00 during the first green candle

## Scanner
- Script: `low-float-scanner.py`
- Uses TradingView API with float filter
- Outputs tiered results (Tier 1: <10M float, Tier 2: 10-20M)
- Scores stocks on float, volume, and price action
- Cron jobs: Every 3 min premarket, every 5 min market hours

## Entry Rules
1. Float < 20M confirmed via scanner
2. Catalyst identified and verified (check news)
3. Volume spike 3x-5x+ average
4. First/second green candle pattern
5. Stop loss placed IMMEDIATELY at entry
6. No chasing slow grinds or low-volume moves

## Exit Rules
- **Stop Loss**: -3.5% HARD STOP (never widen)
- **Target 1**: +8% → sell 50%
- **Target 2**: +10% → trail remaining with -2% stop
- **Target 3**: +15% → exit remainder
- **Time Stop**: 10 minutes (if no movement)
- **No Overnight**: Unless extremely strong + massive volume

## Position Sizing
- Max position: 10% of account
- Max positions: 5
- Max daily loss: 3%
- Max trades per day: 10

## Risk Management (PRIORITY #1)
- Hard stop at -3.5% — NEVER widen
- Scale out 50% at +8-10%
- No revenge trading after loss
- Stop trading after 3 consecutive losses (120 min cooldown)
- RISK MANAGEMENT OVER GREED

## Session Windows
- **Premarket**: 4:00AM-9:30AM ET
- **Peak Entry**: 9:30AM-11:00AM ET
- **Lunch Avoid**: 11:30AM-1:30PM ET
- **Afternoon**: 2:00PM-3:45PM ET
- **Extended Hours**: 4:00PM-8:00PM ET ← KEY WINDOW for after-hours movers
- **No Entry After**: 8:00PM ET

## Prohibited
- ❌ No chasing slow grinds
- ❌ No low-volume moves
- ❌ No overnight holds (unless extremely strong)
- ❌ No entries without catalyst
- ❌ No widening stops
- ❌ No entries during lunch

## Files
- Scanner: `C:\Users\germi\AppData\Local\hermes\scripts\low-float-scanner.py`
- Rules: `C:\Users\germi\AppData\Local\hermes\scripts\trading-rules.json`
- Practice: `C:\Users\germi\AppData\Local\hermes\scripts\momentum-scalp-practice.py`
- Cron: `low-float-scanner-premarket` (every 3 min 4-8 AM ET)
- Cron: `low-float-scanner-market` (every 5 min 9AM-8PM ET)
- Cron: `scalp-monitor` (every 5 min, tracks practice trades)
## Exit Signal Monitoring

The `momentum-scalp-practice.py` script tracks scalp trades with:
- `status` action: Lists all open trades with current P&L
- `check --trade-id N` action: Evaluates exit signals for specific trade

Exit logic:
- Stop Loss: -3.5% → immediate exit
- Target 1: +8% → sell 50%
- Target 2: +10% → trail remaining with -2% stop  
- Target 3: +15% → exit remainder

Alert delivery (2026-06-21):
- Exit signals: Voice + text to Telegram
- No open trades: Text-only status update
- Telegram bot: TELEGRAM_BOT_HERMES_TRADING
- Chat ID: 8219703246

See `references/exit-signal-monitoring.md` for full implementation.



## ⚠️ CRITICAL PITFALL: Fixed % Stops Kill Sub-$2 Stocks

The -3.5% hard stop works for stocks >$5 but **destroys sub-$2 positions**. One tick on a $1.30 stock is 0.8% — normal noise triggers the stop before the move develops. On real Alpaca trades (July 17, 2026), fixed stops had a 78% stop-out rate.

**Use ATR-based stops instead**: ATR adapts to each stock's actual volatility.
- Initial stop: entry - (ATR × 3.0)
- Trail: high - (ATR × 3.5)
- Plus ratchet ladder: +5%→+2%, +10%→+5%, +15%→+10%, +20%→+15%, +30%→+25%

Also: **Never buy on the way down.** Only green gaps (gap UP 30%+). Only green candles. This was a critical user correction.

See `momentum-scalping-strategy` skill → `references/germ-strategy-backtest-findings-2026-07-18.md` for full data.

## Pitfalls
- **Alpaca pending orders lock balance**: When closing positions, Alpaca may fail with "insufficient balance" because stop-limit orders lock the qty. FIX: Cancel all orders first (`cancel_all_orders`), THEN close positions.
- **Don't chase after-hours spikes**: If a stock is already +100% AH, entering is chasing. Wait for premarket gappers instead.
- **Extended hours ends 8 PM ET**: Scanner runs through 8 PM, then quiet until 4 AM premarket.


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