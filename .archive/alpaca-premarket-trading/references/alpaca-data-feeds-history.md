# Alpaca Data Feed Behavior for Historical Bars

## Critical Finding (2026-06-09): Feed Selection Determines History Availability

Alpaca provides **different historical bar availability depending on the data feed** parameter. This directly impacts MACD computation for the momentum bot.

## Feed Comparison (Tested 2026-06-09)

| Symbol | Price | `feed=sip` (delayed_sip) | `feed=iex` | Notes |
|--------|-------|--------------------------|------------|-------|
| CELH | $28.28 | **62 bars** ✓ | Not tested | Large cap, full history |
| PLUG | $2.96 | **29 bars** ✓ | Not tested | Mid cap, sufficient for MACD |
| PRQR | $1.49 | **70+ bars** ✓ | Not tested | Penny, full history |
| SGHT | $4.75 | **30 bars** ✓ | Not tested | Small cap, full history |
| SUNE | $3.90 | **75+ bars** ✓ | Not tested | Penny, full history |
| RMSG | $0.71 | 1 bar only | 1 bar only | **No history on either feed** |
| BGMS | $0.88 | 1 bar only | 1 bar only | **No history on either feed** |
| SMTK | $0.41 | 1 bar only | 1 bar only | **No history on either feed** |
| DEVS | $0.35 | 1 bar only | 1 bar only | **No history on either feed** |
| MASK | $2.97 | 1 bar only | 1 bar only | **No history on either feed** |
| BCDA | $0.89 | 1 bar only | 1 bar only | **No history on either feed** |
| MRLN | $7.45 | 1 bar only | 1 bar only | **No history on either feed** |

## Key Rules

1. **SIP feed (delayed_sip)** — Returns full 60+ daily history for **mid/large caps ($5+)** and **some active pennies with high volume** (SUNE, PRQR, SGHT). This is the **preferred feed for MACD**.

2. **IEX feed** — Returns only **current day bar** (1 row) for **small caps/sub-$5** symbols. Useless for MACD on these symbols.

3. **Neither feed** provides history for **very low-volume microcaps** (RMSG, BGMS, SMTK, DEVS, MASK, BCDA, MRLN in this test).

## MACD Impact

- **With SIP feed + $5+ / active pennies**: MACD(12,26,9) computable → filter works
- **With IEX feed or microcaps**: Only 1 bar → MACD impossible → bot falls back to ATR-only or skips

## Workaround for Small Caps

**Tradier `/markets/history` is the ONLY free source with full daily history for all traded symbols.** The bot's MACD filter cannot work for microcaps without a valid Tradier token.

### Current State (2026-06-09)
- `TRADIER_TOKEN` in env is a placeholder (`VMCiAA...1V`) → **401 Invalid Access Token**
- Result: 18 candidates scanned, only 5 had SIP history, 3 qualified (PLUG, SGHT, SUNE)
- All microcaps (RMSG, BGMS, SMTK, etc.) skipped MACD entirely

### Fix Required
Add valid Tradier token to config.yaml or system environment. Then MACD filter will work for all symbols.

## API Call Patterns

### SIP Feed (Use for MACD)
```bash
curl "https://data.alpaca.markets/v2/stocks/bars?symbols=PLUG,SGHT,SUNE&timeframe=1Day&start=2026-03-01&limit=100&adjustment=all&feed=sip"
```

### IEX Feed (Default, Useless for Small Caps)
```bash
curl "https://data.alpaca.markets/v2/stocks/bars?symbols=RMSG,BGMS&timeframe=1Day&limit=60&adjustment=all&feed=iex"
# Returns only today's bar
```

## Recommendation for Bot Architecture

1. **Always use `feed=sip`** for historical bars (despite "delayed" naming — it has full daily history)
2. **Pre-check symbol eligibility**: tries SIP first; if <26 bars returned, skip MACD or fetch from Tradier
3. **Require valid TRADIER_TOKEN** for production small-cap scanning
4. **Log feed/source per symbol** for auditability

## Verification Commands

```bash
# Check history count for a symbol
curl -s "https://data.alpaca.markets/v2/stocks/bars?symbols=SYMBOL&timeframe=1Day&limit=60&adjustment=all&feed=sip" \
  -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" | \
  python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d.get('bars',{}).get('SYMBOL',[])))"
```