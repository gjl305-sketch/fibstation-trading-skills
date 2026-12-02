---
name: crypto-scalping-strategy
description: >
  Alpaca crypto paper scalping - 3 strategies: range/mean-reversion, momentum pullback, SMA crossover.
  BTC/USD ETH/USD SOL/USD on paper. 0.5% risk per trade, 2-3% daily loss limit.
  1m/3m bars, 15m higher-TF bias. Use when trading crypto on Alpaca paper.
  Triggers on: crypto scalping, crypto trade, BTC trade, ETH trade, scalp crypto.
---

# Crypto Scalping Strategy - Alpaca Paper

## Pairs (High Liquidity Only)
- **BTC/USD** - primary, tightest spread
- **ETH/USD** - secondary, good momentum  
- **SOL/USD** - tertiary, higher volatility

## Strategy 1: Range / Mean-Reversion (Strong Starting Point)

**Timeframe:** 1m or 3m bars, re-evaluate every 30-60s.

**Logic:**
1. Track recent 5-10 min high/low
2. Place buy limit 0.15-0.25% above recent low
3. Place sell limit 0.15-0.25% below recent high (or scale out)
4. Only proceed if projected spread > estimated roundtrip fees
5. Loss-cut: cancel and reset if price moves 0.5% against expected fill

**Adapt for momentum:** Add higher-TF bias (only long if price > 15m VWAP or EMA).
**Why it works:** Captures small oscillations in choppy crypto without chasing. Limit orders control costs.

## Strategy 2: Momentum Pullback (Aligns with Gapper/Momentum Style)

**Higher TF bias (15m):** Determine direction via VWAP, EMA slope, or volume profile.

**Entry (1m/3m):**
1. Wait for pullback to fast EMA (9-period) in trend direction
2. Volume confirmation or order book support
3. Enter with limit slightly better than market

**Targets:** 0.4-0.8% or next level/prior high. Trail or scale out.
**Stop:** Below recent swing or fixed 0.4-0.6% risk.
**Filters:** RSI (avoid extreme overbought/oversold) + volume > average.

## Strategy 3: Simple SMA Crossover + Filters

**Logic:**
1. Short SMA (9-12) crosses above long SMA (21-30) on 1m/3m
2. Volume spike or RSI confirmation required
3. Quick exits on opposite cross, fixed target, or time stop (5-15 min max hold)

## Risk Rules (NON-NEGOTIABLE)

| Rule | Value |
|------|-------|
| Max risk per trade | 0.5% of account |
| Daily loss limit | 2-3% - stop trading if hit |
| Win rate target | 55%+ with 1:1.2-1.5 R:R |
| Avoid overtrading | Low-volume periods despite 24/7 |
| Track everything | Slippage, fills, fees, win rate |

## Alpaca API Notes

- Use alpaca-py (TradingClient + data streaming) or direct REST/WebSocket
- Stream crypto bars/trades/orderbooks for low-latency decisions
- Backtest with Alpaca historical crypto bars first, then paper trading
- Monitor non_marginable_buying_power and fees via Activities API
- Crypto trades 24/7 on Alpaca paper

## Integration with Hermes

- Scanner -> Alpaca crypto bar stream -> strategy signal -> paper order
- Risk overlay via Hermes/multi-agent system
- Log all trades to decision_log.jsonl with source metadata
- Telegram delivery for trade alerts
