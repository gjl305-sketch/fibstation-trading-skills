# Germ Strategy Backtest Findings (2026-07-18)

## Critical Finding: Fixed % Trailing Stops Kill Sub-$2 Stocks

**78% stop-out rate on real trades with 5% fixed trailing stops.** One tick on a sub-$2 stock wipes you out. ATR-based stops (3.0-3.5x) give room to breathe.

Real trade data (July 17, 2026): ALL 6 symbols lost money (-$1,154 total). Trailing stops triggered on every position before the move developed.

| Stock | Entry | Exit | PnL | Issue |
|-------|-------|------|-----|-------|
| IQST | 7620 @ $1.16 | 7620 @ $1.09 | -$531 | Stop hit on noise |
| DXST | 3986 @ $2.78 | 2767 @ $2.67 | -$298 | Stop hit before move |
| TGHL | 8223 @ $1.34 | 8223 @ $1.31 | -$261 | Stop hit on noise |
| ATPC | 1026 @ $3.64 | 1026 @ $3.58 | -$62 | Tight stop |

**Fix**: ATR-based stops (3.0x initial, 3.5x trail) + ratchet ladder.

## Corrected Strategy: Germ's Actual Approach

User corrected the strategy 3 times:
1. "Never buy on the way down" — only gap UPS, never chase red
2. "Trade on the move, get confirmation on the 1-minute" — exit signals, not entry filters
3. "Also pre-market buy the top 5 daily gainers, sell on reversal and try ATR"

### Entry Rules (Corrected)
- **Green gaps ONLY** — gap UP 30%+, skip gap downs
- **Never buy on the way down** — only green candles, only bounces
- **Pullback buy** — after gap confirms, buy 0.3-15% pullback from high
- **Catalyst must be real** — M&A, PIPE, clinical data, contracts
- **Float < 10M** for biggest moves

### Exit Rules (1-Min Confirmation)
Need 2+ signals to exit:
1. MACD bearish flip (fast crosses below signal)
2. RSI overbought (>70) and turning down
3. Volume shrinking — 3+ bars declining volume
4. Distribution — red candle on >1.2x avg volume
5. Momentum stall — close below recent high, red candle

Only active after 5+ bars held AND 1%+ profit reached.

### ATR Ratchet Ladder (Locks Profit, Never Moves Down)
| Trigger | Lock |
|---------|------|
| +5% | +2% |
| +10% | +5% |
| +15% | +10% |
| +20% | +15% |
| +30% | +25% |

### ATR Stop
- Initial: entry - (ATR × 3.0)
- Trail: high - (ATR × 3.5)

## Backtested Results (1-Min Alpaca Data)
- 75% win rate on 9 symbols
- SLND: +2% (ratchet exit), ATAI: +1.62% (reversal exit), TGHL: +2% (ratchet exit)
- One bad TGHL entry (-32%) shows position sizing matters
- Ratchet correctly locks profits, reversal detector catches exits

## Alpaca Free Tier Data Limits
- 1-minute bars: 7 days max
- 5-minute bars: 30 days max
- Pre-market snapshots: STALE (return previous close)
- Use TradingView scanner API for live pre-market data

## Universe (June-July 2026 Winners)
CRNX (+99%), VEEE (+145%), AGEN (+146%), QTTB (+60%), ATLN (+145-202%), BOLD (+68%), SDOT (+247%), UPC (+245%), DCOY (+227%), JEM (+267%), NXTC (+150%)

## Scripts
- `scripts/germ_exit_strategy.py` — strategy engine (green gap filter + 1-min exit + ATR ratchet)
- `scripts/alpaca_ross_backtest.py` — Alpaca bar data fetcher
- `scripts/analyze_winners.py` — actual trade analysis
- `scripts/analyze_backtest.py` — round-trip PnL computation
- `scripts/forward_test_ross.py` — live signal tracker
- Cron: `germ-forward-test` (f0c7c4fb1e77) every 5min 4AM-8PM ET weekdays
