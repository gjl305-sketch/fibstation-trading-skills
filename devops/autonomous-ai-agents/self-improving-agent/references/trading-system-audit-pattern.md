# Trading System Audit Pattern — 2026-06-16

## What to check when verifying the trading system is working

### 1. Cron Delivery Chain (Not Just Scripts)
- **Scripts can be fine while cron reports errors.** Always distinguish:
  - Script error → fix the script
  - Delivery error → fix the `deliver` target
- Run scripts manually first: `python scripts/fast-peak-scanner.py`
- Then check cron: `cronjob list` → look at `last_status` and `last_delivery_error`
- If `last_delivery_error` says "platform 'telegram' not configured/enabled", change `deliver` to `"origin"`

### 2. Cron `never_run` Detection
- Check `last_run_at` — if `null` despite `enabled: true`, the job never executed
- Force-run new jobs: `cronjob(action="run", job_id=...)`
- Verify `last_status: "ok"` after the run

### 3. Multi-Profile Cron Architecture
- cloudforge = active scheduler (31 jobs)
- default = intentional duplicates (most disabled)
- hermes-trading = DUPLICATE RISK (31 enabled, most erroring)
- **Rule**: Never enable jobs in multiple profiles without verifying single ownership

### 4. Alpaca Account Health Check
- Account info: `mcp_alpaca_get_account_info` → equity, BP, cash
- Positions: `mcp_alpaca_get_all_positions` → verify all expected positions present
- Orders: `mcp_alpaca_get_orders(status="open")` → check stale orders
- Crypto positions do NOT count toward equity position limits (filter by `asset_class == "us_equity"`)

### 5. Key Scripts to Verify
| Script | Purpose | Cron Job |
|--------|---------|----------|
| fast-peak-scanner.py | Premarket/top movers scanner | fast-peak-scanner |
| stock-gapper-trader.py | Stock gapper trader | trading-bot-scanner |
| stock-monitor.py | Position monitor | trading-bot-monitor |
| stock-eod.py | EOD cleanup | trading-bot-eod-cleanup |
| scan_options_cron.py | Options scanner | options-speculative-scan |
| trade-outcome-tracker.py | Trade outcome analysis | trade-outcome-tracker |
| scanner-auto-optimizer.py | Scanner parameter tuning | scanner-auto-optimizer-daily |
| daily-heatmap-report.py | Market heatmap | daily-heatmap-visual-report |

### 6. Common Failure Patterns (This Session)
- fast-quiet-scanner: error → fixed deliver target → re-enabled
- trading-bot-monitor: error → fixed deliver target → re-enabled
- scanner-auto-optimizer-daily: never_run → force-run to verify
- hermes-trading: 31 duplicate jobs enabled → recommend disable or configure Telegram

### 7. Script Execution Test Results (2026-06-16)
All scripts verified working:
- fast-peak-scanner.py: ✅ Returns top 20 movers with % change, price, volume
- stock-gapper-trader.py: ✅ No errors (empty output = no signals)
- fast-quiet-scanner.py: ✅ Returns top 15 gainers
- stock-monitor.py: ✅ No errors (no positions to monitor)
- daily-heatmap-report.py: ✅ Returns portfolio P&L and crypto positions
- scan_options_cron.py: ✅ Returns QQQ/SPY options chain
- trade-outcome-tracker.py: ✅ Runs daily at 10AM-4PM ET
