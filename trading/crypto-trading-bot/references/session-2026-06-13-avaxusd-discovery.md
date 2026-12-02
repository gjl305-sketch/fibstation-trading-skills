# Session 2026-06-13: AVAXUSD Asset Lookup 404 Discovery

## Summary
AVAX/USD is a major crypto pair on Alpaca that returns 404 from `mcp_alpaca_get_asset(symbol="AVAXUSD")` but works fine with the bars endpoint.

## Evidence

### Asset Lookup (Fails)
```
mcp_alpaca_get_asset(symbol="AVAXUSD")
→ HTTP error 404: Not Found - {'code': 40410000, 'message': 'asset not found for {symbol_or_asset_id}'}
```

### Bars Endpoint (Works)
```python
# REST API with AVAX/USD (slash format) returns data
url = "https://data.alpaca.markets/v1beta3/crypto/us/bars?symbols=AVAX%2FUSD&timeframe=1Hour&limit=5&start=..."
# Returns bars with OHLCV data
```

### Volume Spike Detection
- AVAX/USD showed 9.08x volume spike on last bar vs previous
- MACD was bullish (histogram positive)
- Only pair meeting the 1.5x volume threshold on a quiet Saturday

## Implications

1. **Asset lookup is NOT a reliable tradability check** for some crypto pairs
2. **Bars endpoint is the authoritative test** — if bars return data, the pair is tradeable
3. **Volume spike detection can still work** even when asset lookup fails
4. **Rule**: If `get_asset` returns 404 but bars return data, the pair IS tradeable

## Action for Scanner Cycles

When a candidate from CoinGecko passes initial filters:
1. First try `mcp_alpaca_get_asset(symbol)` — if 200, pair is tradeable
2. If 404, **don't skip immediately** — try fetching bars with `mcp_alpaca_get_crypto_bars(symbols=...)` using slash format
3. If bars return data, the pair IS tradeable — proceed with MACD/volume analysis
4. Only skip if BOTH asset lookup AND bars return errors

## Related: Vision Scanner Exchange Selection

When vision-verifying AVAX/USD on the TradingView chart:
- The HTML defaults to NASDAQ exchange for any symbol
- Must click "Change symbol" in chart toolbar and select `COINBASE:AVAXUSD`
- If toolbar shows "NASDAQ:AVAXUSD" with "Invalid symbol", exchange needs changing
