# Backtest Results: Failed Trade Symbols (2026-07-30)

## Overview
Backtested 21 symbols from `learned_patterns.jsonl` that showed 0 exits or negative PnL.
Used correct germ-strategy parameters: top-5 rotation, volume gate (5x vol), 10%/15% trailing stop, 30% target, +8/15/23% ratchets.

## 10% Trailing Stop Results

| Metric | Value |
|--------|-------|
| Symbols tested | 21 |
| Total trades | 93 |
| Wins | 33 (35.5%) |
| Losses | 60 (64.5%) |
| Total P&L | **+$205,105** |
| Avg P&L per trade | +$2,205 |
| Win/Loss ratio | 0.55 |

## 15% Trailing Stop Results

| Metric | 10% Trail | 15% Trail |
|--------|-----------|-----------|
| Total P&L | +$205,105 | +$163,203 |
| Win rate | 35.5% | 36.7% |
| Avg trade | +$2,205 | +$1,813 |
| Trail stop exits | 85 | 81 |
| Full ratchet hits | 0 | 1 |

**Finding**: 10% trail produces better raw P&L. Wider stop doesn't improve edge — winners still trail out around same levels.

## ❌ Symbols to Block (RUFFUS Blocklist)
Symbols that failed even with correct strategy (avg < -5%):
- **NUWE**: -10.1% (10% trail), 0/4 wins
- **GSUN**: -5.7% (15% trail), 2/6 wins
- **YAAS**: -7.6% (15% trail), 1/3 wins
- **AMIX**: -13.9%, 0/1 win
- **FIEE**: -11.5%, 0/1 win
- **EGG**: -5.9% (10% trail), 0/3 wins

## ✅ Symbols Profitable With Correct Strategy
- **CYCU**: +62-73%, 2/5 wins (one huge +401% winner)
- **PN**: +55-64%, 3/5 wins
- **WLDS**: +40-45%, 4-5/5 wins
- **BIYA**: +24-32%, 5/10 wins
- **STAK**: +18-24%, 2-4/7 wins
- **NCRA**: +17-23%, 1/5 wins
- **LVWR**: +11-13%, 1/6-7 wins
- **SPRC**: +9-15%, 1/3 wins
- **ENTX**: +7-9%, 1-2/2 wins
- **GCTK**: +1-7%, 1-2/9 wins

## Exit Reason Breakdown (10% trail)
- trail_stop: 85 trades (91%)
- eod_close: 8 trades (9%)
- full_ratchet: 0 trades

## Root Cause
85/93 exits were trail_stop hits. Most losing trades hit the 10% trail from high before recovering. The strategy works — it captures big winners (CYCU +401%, PN +106-118%, WLDS +116-127%) — but the trail is tight enough that most small winners trail out before hitting ratchets.

## Methodology
- Data source: yfinance, 3-month daily OHLC (May-July 2026)
- Entry: gap >= 3%, volume > 50K, 10% equity per position
- Exit: 10% trailing from high, 10% hard stop from entry, 30% hard target, +8/15/23% ratchets
- Equity: $100K starting
- Chart: `backtest_chart.png` on Desktop at `C:\Users\germi\Desktop\backtest-report\backtest_chart.png`
- Script: `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\backtest_failed_trades.py`
