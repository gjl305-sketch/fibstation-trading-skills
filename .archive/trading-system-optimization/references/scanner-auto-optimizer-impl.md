# Scanner Auto-Optimizer Implementation Notes

Created 2026-06-15 during session that integrated Pieces OS, Ruflo MCP, and built the daily optimization loop.

## Data Format: trade_outcomes.json

The file is a dict (NOT a flat list) with these keys:
```json
{
  "trades": [
    {
      "symbol": "TICKER",
      "buy_price": 13.53,
      "sell_price": 12.82,
      "qty": 14.0,
      "pnl": -9.94,
      "pnl_pct": -5.25,
      "hold_minutes": 46.5,
      "outcome": "loss",
      "is_stop": true,
      "is_scale_out": false,
      "buy_time": "ISO timestamp",
      "sell_time": "ISO timestamp",
      "scanner": "scanner-name",
      "tracked_at": "ISO timestamp"
    }
  ],
  "daily_stats": {},
  "scanner_stats": {}
}
```

Total trades loaded: 51 (as of 2026-06-15), with 11 wins / 40 losses, -$650.19 total P&L.

## Scanner Parameter Baseline (2026-06-15)

| Parameter | Default | Current | Min | Max |
|-----------|---------|---------|-----|-----|
| min_price_movement | 5 | 5 | 3 | 20 |
| min_volume_ratio | 3 | 3 | 2 | 10 |
| max_float_millions | 10 | 10 | 2 | 50 |
| min_dollar_volume_k | 500 | 500 | 200 | 5000 |
| max_spread_pct | 1.5 | 1.5 | 0.5 | 5 |

## First Run Results (2026-06-15)

| Metric | Value |
|--------|-------|
| Win Rate | 21.6% (11W / 40L) |
| Total P&L | -$650.19 |
| Avg Win | +$142.09 |
| Avg Loss | -$55.33 |
| Profit Factor | 0.71 |
| Optimization Score | 45/100 |
| Best Scanner | stock-gapper-trader (26.1% WR) |
| Suggested Tuning | move 5→7, vol 3→4, $vol 500→1000, spread 1.5→0.5 |

## Known Issues

### Ruflo MCP from Standalone Cron Scripts
The `ruflo` binary is a JavaScript CLI (npm package), NOT a native Win32 PE executable.
Calling it from Python `subprocess.run()` fails with `[WinError 193] %1 is not a valid
Win32 application`.

**Workaround**: The cron job (`no_agent=true`) saves output to local JSON/text files.
The next Hermes session's bootstrap reads those files and stores them to Ruflo AgentDB
via MCP tools. See `prefill_boot.md` Section 2b ("Post-Boot: Ingest Optimization Report").

### Gainers Data Unavailable from Cron
Alpaca's REST API `/v2/stocks/movers` returned 404. The script handles this gracefully
by logging "gainers unavailable" and proceeding with trade data only.

**Future**: Could use the TradingView screener API or Yahoo Finance v8 screener endpoint
as a more reliable gainers source.

## Cron Job Details

```yaml
job_id: 33123c42bbe4
name: scanner-auto-optimizer-daily
schedule: "0 16 * * 1-5"    # Mon-Fri 4PM ET
no_agent: true
script: scanner-auto-optimizer.py
workdir: C:\Users\germi\AppData\Local\hermes
deliver: origin
```

## Autopilot Configuration

```javascript
mcp_ruflo_autopilot_enable()
mcp_ruflo_autopilot_config({
  maxIterations: 50,
  timeoutMinutes: 240,
  taskSources: ["swarm-tasks", "file-checklist"]
})
```

## Bootstrap Integration (prefill_boot.md)

On every Hermes boot, Section 2b of the bootstrap checks for optimization reports:
1. Look for `scripts/optimization_report_YYYY-MM-DD.txt` for today
2. If found: parse score + suggestions → store to AgentDB episodic tier
3. Delete the report file after ingestion
4. Check autopilot status for pending optimization goals