# TRADIER_TOKEN Missing / Placeholder — MACD Filter Disabled (2026-06-09)

## Summary
The `TRADIER_TOKEN` environment variable is set but contains a placeholder value (`VMCiAA...1V`), not a valid Tradier API token. This completely disables the MACD filter for small-cap/penny stocks because:

- **Alpaca IEX feed has NO historical daily bars** for small caps (SUNE, NPT, BYAH, TDIC, SMTK, MTEN, ITOC, etc.)
- **Alpaca delayed_sip feed has LIVE quotes but NO historical bars** for small caps
- **Only Tradier `/markets/history` provides full daily history** for all traded symbols

## Impact on Trading Bot (2026-06-09 Cycle)

| Aspect | Without Valid TRADIER_TOKEN |
|--------|----------------------------|
| MACD filter (daily 12,26,9) | **SKIPPED** for all small-cap candidates |
| Relative volume (20-day avg) | **SKIPPED** — no historical volume data |
| Dollar volume check | **SKIPPED** — no bars = no volume |
| MACD check result | "No bar data on any feed - SKIPPING MACD, using fallback" |
| ATR calculation | Fallback: 5% of price (<$5) or 3% (>$5) |
| Qualified candidates | 0 (all rejected: no bars + daily BUY limit reached) |

## Candidates Scanned (All Rejected for MACD)
```
CCTG @ $5.22 | REJECTED - MACD: SKIPPED (no bars)
PAVS @ $4.83 | REJECTED - MACD: SKIPPED (no bars)
CHAI @ $3.33 | REJECTED - MACD: SKIPPED (no bars)
AZI  @ $4.46 | REJECTED - MACD: SKIPPED (no bars)
RGNT @ $4.54 | REJECTED - MACD: SKIPPED (no bars)
SLGB @ $1.33 | REJECTED - MACD: SKIPPED (no bars)
AHMA @ $2.52 | REJECTED - MACD: SKIPPED (no bars)
ELPW @ $1.40 | REJECTED - MACD: SKIPPED (no bars)
...and 7 more
```

## Workaround Attempted
- `mcp_alpaca_get_stock_bars(feed="iex", limit=60)` → 0 bars for all small caps
- `mcp_alpaca_get_stock_bars(feed="delayed_sip", limit=60)` → also 0 bars for small caps
- `mcp_alpaca_get_stock_bars(feed="sip", limit=60)` → requires paid SIP subscription

## Fix Required
Add a **valid Tradier API token** to one of:
1. `config.yaml` → `mcp_servers.tradier.env.TRADIER_TOKEN`
2. `~/.hermes/scripts/tradier_config.sh` → `export TRADIER_TOKEN=<valid_token>`
3. Windows Environment Variables → `TRADIER_TOKEN=<valid_token>`

**Token Format**: Tradier tokens are typically 20+ characters, not starting with `VMCiAA...`

## Verification
```bash
# Test token validity
curl -s "https://api.tradier.com/v1/markets/quotes?symbols=QQQ" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
# Should return: {"quotes":{"quote":[{"symbol":"QQQ","last":...,...}]}}
# If 401 Unauthorized → token invalid/expired
```

## Once Fixed
- MACD filter will compute for ALL symbols (60 daily bars from Tradier)
- Relative volume will use real 20-day average
- Dollar volume check will use real data
- Small-cap/penny movers will pass/fail MACD properly
- Bot will find qualified candidates instead of rejecting all

## Alternative (Not Recommended)
Upgrade Alpaca subscription to **SIP feed** (`feed="sip"`) for historical bars — but Tradier is free and works.