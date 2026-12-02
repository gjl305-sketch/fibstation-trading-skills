# Alpaca API Data Parsing Patterns

## Fills/Activity API — Large Response Handling

The `mcp_alpaca_get_account_activities` endpoint with `activity_types=["FILL"]` returns massive single-line JSON (100KB+) with double-escaped strings. This is the hardest endpoint to parse in a terminal context.

### Key constraints
- **`execute_code` is BLOCKED in cron jobs** — no Python parsing available
- The response mixes double-escaped (`\\\"`) and clean JSON (`"`) formats in the same payload
- `search_files` regex fails on the escaped format

### Techniques that work
```bash
# Split the JSON array into one record per line for grep
cat <result_file> | sed 's/},{/},\n{/g' | grep "SYMBOL" | head -5

# Extract context around a specific symbol
cat <result_file> | grep -oP 'SYMBOL[^}]{0,300}' | head -5

# Find buy fills for a specific symbol
cat <result_file> | sed 's/},{/},\n{/g' | grep "buy" | grep "SYMBOL" | head -5

# Find sell fills for a specific symbol
cat <result_file> | sed 's/},{/},\n{/g' | grep "SYMBOL" | grep '"side":\\\"sell' | head -5
```

### Alternative approach — avoid fills parsing entirely
If you only need "was this position opened today?", check `unrealized_pl == unrealized_intraday_pl` on the position object. If they're equal, the position was likely opened today (no carryover P/L). This avoids the fills API entirely.

## Bar Data for Volume Dry-Up

Use `mcp_alpaca_get_stock_bars` to get 5-minute bars:
- Set `feed="iex"` to avoid 403 on paper accounts
- Set `timeframe="5Min"` for intraday granularity
- Set `days=1` for today's data only

Entry volume = sum of bar volumes in the 15-min window around entry time.
Current volume = sum of bar volumes in the most recent 15-min window.
Trigger: current_volume < 0.5 * entry_volume AND position up >5%.

## Position Data Fields

Key fields from `mcp_alpaca_get_all_positions`:
- `unrealized_plpc` — total P/L percentage (from entry)
- `unrealized_intraday_plpc` — today's P/L percentage only
- `lastday_price` — previous day's close (for day-change calculation)
- `change_today` — intraday change as decimal (1.0 = 100%)

If `unrealized_pl == unrealized_intraday_pl`, position was opened today.
