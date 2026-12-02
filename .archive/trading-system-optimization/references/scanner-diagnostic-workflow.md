# Scanner Diagnostic Workflow

Full trace procedure for investigating scanner attribution issues and system health,
as applied on 2026-06-21 during a system-wide audit.

## Audit Checklist

When investigating "unknown" scanner entries or suspicious trade data:

```
[ ] 1. Check cron jobs → all enabled? delivery errors?
[ ] 2. Check trade_outcomes.json → date range of "unknown" entries
[ ] 3. Check scanner_log.json → what dates/symbols are tracked?
[ ] 4. Check attribution code → does the lookup format match the data format?
[ ] 5. Check learned_patterns.json → do parameter suggestions match actual code?
[ ] 6. Verify Telegram delivery → cron jobs show last_delivery_error: null
```

## Step-by-Step

### 1. Cron Job Health Check
- `cronjob(action='list')` to get all jobs
- Key fields: `enabled`, `last_status`, `last_delivery_error`, `deliver`
- Expected: all `last_delivery_error: null`, `last_status: ` mostly "ok"
- Errors in `last_status` (not delivery) mean the script itself failed — check the script path and file existence

### 2. Trace "unknown" Scanner Attribution
Start in `trade_outcomes.json` — find trades with `"scanner": "unknown"`:

```
1. Read trade_outcomes.json → note buy_time for each "unknown" trade
2. Check date of buy_time vs June 15, 2026 (when scanner_log was introduced)
   - Date < 2026-06-15 → EXPECTED "unknown". Scanner_log didn't exist yet.
   - Date >= 2026-06-15 → POTENTIAL BUG: scanner didn't log the signal
3. Read scanner_log.json → does that date + symbol exist?
   - YES and value matches scanner name → attribution code is working
   - NO → the scanner script that placed the trade lacks log_scanner_signal() call
```

### 3. Verify Attribution Code
The lookup in `trade-outcome-tracker.py` (~line 159):

```python
"scanner": load_scanner_log().get(
    buy.get("transaction_time", "")[:10], {}
).get(sym, "unknown"),
```

- `transaction_time` from Alpaca is ISO format: `"2026-06-15T14:00:00.123Z"`
- `[:10]` extracts YYYY-MM-DD: `"2026-06-15"`
- scanner_log.json keys are also YYYY-MM-DD strings
- The format **matches** — if `load_scanner_log()` returns valid data, the lookup works

### 4. Validate learned_patterns.json vs Code Constants
Parameter_suggestions in learned_patterns.json may come from a DIFFERENT analysis
context (different scanner, different config version).

**Cross-check table** (as of 2026-06-21):

| Parameter | learner 'from' | code actual | Match? |
|-----------|---------------|-------------|--------|
| min_price_movement | 5 | 1.5 (MIN_GAP_PCT) | NO |
| min_volume_ratio | 3 | 1.0 (MIN_REL_VOL) | NO |
| min_dollar_volume_k | 500 | 25 (MIN_DOLLAR_VOL) | NO |
| max_spread_pct | 1.5 | 5.0 (MAX_SPREAD_PCT) | NO |

If the "from" values don't match code, the suggestion is from a different context.
**Do not apply blindly** — verify the source before acting.

### 5. Telegram Delivery Verification
All cron jobs should show:
- `deliver: "telegram"`
- `last_delivery_error: null`
- If errors appear, check the telegram platform config in config.yaml
  (telegram.reactions, telegram.allowed_chats, telegram.channel_prompts sections)
