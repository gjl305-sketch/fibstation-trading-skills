---
name: crypto-scalping-strategy
description: >
  Alpaca crypto paper scalping - 3 strategies: range/mean-reversion, momentum pullback, SMA crossover.
  BTC/USD ETH/USD SOL/USD on paper. 0.5% risk per trade, 2-3% daily loss limit.
---

# Crypto Scalping Strategy - Alpaca Paper

## Pairs
- BTC/USD - primary
- ETH/USD - secondary
- SOL/USD - tertiary

## Strategy 1: Range / Mean-Reversion
- 1m/3m bars, re-evaluate every 30-60s
- Track 5-10 min high/low
- Buy limit 0.15-0.25% above recent low
- Sell limit 0.15-0.25% below recent high
- Loss-cut: cancel if 0.5% against fill
- Add higher-TF bias: only long if price > 15m VWAP/EMA

## Strategy 2: Momentum Pullback
- 15m VWAP/EMA direction bias
- 1m/3m pullback to 9-EMA + volume confirm
- Target 0.4-0.8%, trail or scale out
- Stop: below recent swing or 0.4-0.6%

## Strategy 3: SMA Crossover
- SMA(9-12) crosses SMA(21-30) on 1m/3m
- Volume spike or RSI confirm
- Exit on cross back, fixed target, or 5-15 min time stop

## Risk Rules (NON-NEGOTIABLE)
- Max risk per trade: 0.5% of account
- Daily loss limit: 2-3% — stop trading
- Win rate target: 55%+ with 1:1.2-1.5 R:R
- Track: slippage, fills, fees, win rate
