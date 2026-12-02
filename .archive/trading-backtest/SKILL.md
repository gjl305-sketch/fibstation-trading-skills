---
name: trading-backtest
description: Backtest with yfinance sweeps. Use when validating stops.
version: "1.0.0"
---

# Trading Backtest & Strategy Validation

## When to Use
- User asks "backtest this strategy" or "sweep parameters"
- Comparing stop %, trail %, or entry filter variants
- Validating parameter changes before deploying to live scalper scripts

## Methodology

### 1. Data Source
- yfinance `Ticker.history(period="3mo", interval="1d")` for daily OHLCV
- Pattern data from `learned_patterns.jsonl` for symbol-level confidence
- Alpaca REST for recent account activities

### 2. Entry Logic
- Gap filter: `(open - prev_close) / prev_close * 100 >= 3%`
- Volume gate: `volume >= 100,000`
- Position sizing: `int(equity * 0.10 / price / 100) * 100` (10% equity, round to 100 lots)

### 3. Exit Logic (CORRECTED 2026-08-03 — no profit target)
- Trail stop: `hwm * (1 - trail_pct)` — trailing from high-water mark
- Hard stop: `entry * (1 - stop_pct)` — fixed from entry
- **NO profit target** — every position rides until the trailing stop exits it
- Effective stop: pure `max(trail_price, hard_stop)`. Do NOT apply the `* 0.85`
  discount or a 30% hard target — both were RETIRED 2026-08-03 and distort the
  clean 10% rule.

### 4. Sweep Pattern
```python
modes = {"fixed_10": {"stop": 0.10, "trail": 0.10}, "fixed_8": {"stop": 0.08, "trail": 0.08}, ...}
for mode_key, mode_cfg in modes.items():
    results[mode_key] = run_backtest(symbols, mode_cfg)
# Compare: P&L, win rate, profit factor, gross wins/losses
```

### 5. Output
- Side-by-side table with P&L, win rate, profit factor, avg trade
- Bar chart with P&L, win rate, stop exits across modes
- JSON data for downstream analysis

## Verified Results (July 2026)
- Fixed 8% stop: PF 21.27x, +$968K on 98 trades, 39.8% WR
- Fixed 10% stop: PF 17.35x, +$933K on 98 trades, 37.8% WR  
- Fixed 15% stop: PF 11.41x, +$847K
- Fixed 20% stop: PF 10.33x, +$832K
- Dynamic (gain-based widening): PF 30.50x, +$2.63M — underperforms fixed 10% because sub-$1 rule fires 48% of the time

## Pitfalls
- `yfinance` daily bars skip weekends/holidays — position holding logic needs this
- `STOP_PCT` and `TRAIL_STOP_PCT` in moomoo-ruthless-scalper.py are separate from `BASE_STOP_PCT` in ruthless-momentum-scalper.py — update both
- Pattern data confidence=0.0 for many symbols — low-confidence stop logic doesn't trigger often
- Sweep results are on 21 failed-trade symbols only — not representative of full universe
- **Backtest scripts go stale with retired rules.** Existing one-off scripts encode the OLD strategy
  (`germ_backtest.py` = ATR/ratchet/MACD; `backtest_stop_sweep.py` = 30% target + `*0.85` discount).
  Before trusting ANY backtest, grep for retired params — `profit target`, `0.30`, `0.85`, `RATCHET`,
  `ATR_` — and rewrite against the current strategy (10% fixed hard+trail, NO target, no scale-out).
  See `references/2026-08-03-scalper-root-cause-fixes.md`. A clean, correct backtest was written to
  the trading overhaul repo as `germ_strategy_backtest.py`.
- **In-sample PF is inflated.** No costs/slippage + idealized trailing-stop fills. The same 10% trail
  that showed PF ~12x in-sample came back ~PF 1.06x on the July OOS walk-forward. Add a cost model
  (spread + slippage + commission) and a real train/test split before claiming "never fails".
- Tighter trails (5%) look better in-sample under the no-target ride (higher PF/%P&L) but overtrade —
  validate with costs before switching away from the live 10% config.
- **A per-symbol backtest overstates fills/edge.** Live desks hold MAX 5 concurrent positions and split
  equity ~10% each. Model concurrency as a PORTFOLIO simulation on an aligned daily panel (union of dates),
  ranked by gap% when crowded — not every gap-up getting fresh full capital.
- **Always compare the backtest against REAL account history, side by side.** After any backtest, pull the
  actual paper accounts (`/v2/account`, `/v2/account/portfolio/history` on Alpaca; `accinfo_query` on Moomoo)
  and show both. On 2026-08-03 the backtest printed +$940K OOS while ACCT2 lost -$23,600 (-29%) the same day —
  the desks bled past their stops because the stop path was broken. A properly-stopped 5-position day caps
  near -10%, never -29%; a -29% live day means EXECUTION broke, not the strategy. If backtest says huge profit
  but live lost, audit the stop/exit path first.
  See references/faithful-backtest-vs-real-history-2026-08-03.md (numbers + account key map).
