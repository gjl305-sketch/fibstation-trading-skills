# Bot Evaluation Checklist

A systematic checklist for evaluating all trading bots against the user's stated strategy. Run this when the user asks "evaluate my bots" or "how are my bots doing" or when need to verify bots follow the momentum scalping strategy.

## Strategy Compliance Checks

For EVERY bot/script, check these dimensions:

### 1. Screener / Universe Selection
- [ ] Sorts by % change descending (price movement primary)
- [ ] Has a minimum % change threshold (should be >7% for top movers)
- [ ] Has a minimum volume threshold (should be >500K at minimum)
- [ ] Has a minimum relative volume check (current vol vs avg vol, should be 4x+)
- [ ] Has a price floor (should be $1+, not $0.10)
- [ ] Has a market cap filter (optional but useful)
- [ ] Has float filter or column (should enforce <10M if fetched)

### 2. Execution / Trade Logic
- [ ] Limits positions to top 5 runners (not 25)
- [ ] Has news/catalyst filter (keyword scan of description column)
- [ ] Uses correct MACD timeframe (1-5 min for scalping, NOT daily)
- [ ] Has stop loss at -3.5% (GTC time-in-force)
- [ ] Has scale-out plan (50%@+8-10%, trail rest)
- [ ] Has circuit breakers (loss streak, penny loss limit)
- [ ] Volume-weighted position sizing

### 3. Monitoring / Risk
- [ ] Position monitor checks every 3 min
- [ ] Hard stop verification on every cycle
- [ ] EOD cleanup by 3:50 PM (equity only, not crypto)
- [ ] Zero position protection overnight (GTC stops)

## Parameter Drift Check

Compare the documented/best-known parameters against the actual file:

| Parameter | Documented (Self-Improving Skill) | Actual file value | Drift? |
|-----------|:---:|:---:|:---:|
| MIN_GAP_PCT | 7% | current | y/n |
| MIN_REL_VOL | 4x | current | y/n |
| MIN_DOLLAR_VOL | $1M | current | y/n |
| MAX_SPREAD_PCT | 0.5% | current | y/n |
| PRICE_MIN | $1.00 | current | y/n |
| PENNY_LOSS_LIMIT | 1 | current | y/n |
| LOSS_LIMIT | 2 | current | y/n |
| MAX_POSITIONS | 5 | current | y/n |

**IMPORTANT**: The self-improving-agent skill documents "Backtest-Driven Bot Improvements" that supposedly optimized stock-gapper-trader.py. The parameters in that section are the correct targets. **Always verify by grepping the actual script** — the documented improvements may not have been committed to disk.

## Missing Features Audit

Check every bot for these gaps:

- [ ] **News/catalyst filter**: Does the bot parse the `description` column from TradingView for catalyst keywords? ("announced", "reports", "FDA", "approves", "launch", "contract", "merger")
- [ ] **Float enforcement**: Does the bot fetch `float_shares_outstanding` and reject float >10M?
- [ ] **Correct MACD timeframe**: 1-5 min intraday bars for scalping, not daily candles
- [ ] **Volume ratio**: Current volume vs average volume (not just raw volume threshold)
- [ ] **Spread check**: Reject stocks with >0.5% spread for non-penny, >1% for penny

## Script Duplication Audit

Check for dead/unused scripts that add confusion:

- [ ] Count scripts with "crypto" in name — are they all active cron jobs?
- [ ] Check `fast-*-scanner` vs `crypto-*-scanner` vs raw TradingView scripts — overlap?
- [ ] Does `breakout-smallcaps.py` add value over the fast-market-scanner tiers? (Probably not)
- [ ] Cron job source of truth: `cronjob list` shows which scripts are actually scheduled
- [ ] Any `last_run_at: null` scripts still listed as enabled?

## SECTOR_MAP Audit

If the bot has a `SECTOR_MAP`:
- [ ] Verify each ticker is correctly classified (e.g. DSY is NOT a semiconductor stock)
- [ ] Check for tickers that no longer exist
- [ ] Ensure unmapped tickers go to "other" (not silently classified wrong)

## Output Format

When presenting evaluation results, use this structure:

```
## [Bot Name] — [Score: PASS/WARN/FAIL]

### What It Does Right
- ✅ bullet points

### Strategy Gaps
- ❌ specific gap details with current values

### Key Concern
- ⚠️ the most important issue to fix (max 2 sentences)
```

## Verification

After making changes:
1. Force-run the bot: `cronjob(action="run", job_id=...)` 
2. Check `last_status: "ok"` and `last_delivery_error: null`
3. Verify the changed parameter is reflected in the bot's output
4. Update the Self-Improving skill's parameter table to show the current actual values