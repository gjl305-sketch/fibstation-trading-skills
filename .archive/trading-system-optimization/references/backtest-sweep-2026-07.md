# Backtest Parameter Sweep (July 2026)

## Methodology
Run 3-way sweeps on key strategy parameters using 3 months of daily OHLCV data:
- Collect trade symbols from learned_patterns.jsonl
- Fetch via yfinance, simulate entry on 3%+ gap days with 10% position size
- Compare trailing stop, entry gate, and profit target variants
- Winner = highest profit factor + total P&L

## Key Result: 10% Trail is Optimal

| Parameter | 10% | 15% | 20% |
|-----------|-----|-----|-----|
| Profit Factor | **16.76x** | 11.41x | 10.33x |
| Total P&L | **$931K** | $847K | $832K |
| Trades | 99 | 95 | 88 |
| Win Rate | 37.4% | 35.8% | 38.6% |

10% wins because it stops losers faster ($59K total loss vs $89K at 20%) while winners hit the same massive gains (+100-400%) regardless of trail width.

## Dynamic Stop Logic
Base 10%, auto-widen on multi-day runners:
| Condition | Trail |
|-----------|-------|
| Up 100%+ | 15% |
| Up 200%+ | 18% |
| Entry gap > 100% | 12% |
| Sub-$1 entry | 12% |

## Pattern-Filter Integration
Added `ruffus_filter()` to ruthless-momentum-scalper.py:
- Reads `learned_patterns.jsonl` for symbol-level win rates
- Blocks entry on persistently losing symbols (< -5% avg PnL)
- Passes favorable symbols (+50%+ WR, n_exits >= 1)
- Logs decisions with `ruffus_skip`/`ruffus_pass` tags

## Files
- `backtest_failed_trades.py` — 21-symbol backtest with trade details
- `backtest_sweep.py` — 3-way parameter comparison chart
- `ruflo_agentdb_integration` — Ruflo AgentDB pattern storage + semantic search
