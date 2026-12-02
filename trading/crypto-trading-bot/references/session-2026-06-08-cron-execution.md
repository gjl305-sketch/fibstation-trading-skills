# Session 2026-06-08 — Crypto Trading Bot 15-min Cron Execution

## Summary
Ran the `crypto-trading-bot-15min` cron job (autonomous 15-min scan cycle). Validated positions, checked MACD on 1h bars, placed scale-out orders.

## Positions at Scan Time (04:20 UTC)

| Symbol | Qty | Entry | Current | P&L | Action |
|--------|-----|-------|---------|-----|--------|
| AVAXUSD | 381.8 | $6.78 | $6.67 | -1.6% (-$41) | Hold |
| DOGEUSD | 30,834 | $0.084 | $0.0856 | +1.9% (+$49) | Hold |
| ETHUSD | 0.0235 | $1,564.60 | $1,679.76 | +7.4% (+$2.70) | ✅ 50% scale-out @ $1,642.83 |
| LINKUSD | 22.76 | $7.50 | $7.85 | +4.7% (+$8.03) | ✅ 50% scale-out @ $7.875 |
| PEPEUSD | 2.34M | $0.00000277 | $0.00000279 | +0.7% (+$0.05) | Hold |
| MRLN (equity) | 1,090 | $9.18 | $9.16 | -0.2% (-$22) | Hold |

## MACD 1h Validation Results

Fetched 23 bars via `mcp_alpaca_get_crypto_bars` (insufficient for full MACD — needs 35+ bars with `start=` parameter):

| Symbol | MACD | Signal | Histogram | Trend | Verdict |
|--------|------|--------|-----------|-------|---------|
| BTC/USD | 429.36 | 355.13 | 74.23 | ▼ Falling | Bullish but weakening |
| ETH/USD | 23.67 | 22.23 | 1.43 | ▼ Falling | Bullish but weakening |
| SOL/USD | 0.72 | 0.71 | 0.015 | ▼ Falling | Bullish but weakening |
| AVAX/USD | — | — | — | — | No data (MCP gap) |
| DOGE/USD | — | — | — | — | No data (MCP gap) |
| LINK/USD | — | — | — | — | No data (MCP gap) |

**No new entries** — histogram rising requirement (2+ consecutive candles) not met.

## Tool Corrections

| Skill Documentation | Actual Tool |
|---------------------|-------------|
| `mcp_alpaca_get_crypto_latest_quote` | `mcp_alpaca_get_crypto_latest_orderbook` (requires `loc="us"`) |
| `mcp_alpaca_get_crypto_bars` | Works with `symbols="BTC/USD"` (slash format) |

## Orders Placed

```json
// ETHUSD 50% scale-out
{
  "symbol": "ETHUSD",
  "side": "sell",
  "type": "limit",
  "qty": "0.011729",
  "limit_price": "1642.83",
  "time_in_force": "gtc"
}

// LINKUSD 50% scale-out
{
  "symbol": "LINKUSD", 
  "side": "sell",
  "type": "limit",
  "qty": "11.3787",
  "limit_price": "7.875",
  "time_in_force": "gtc"
}
```

Both orders accepted as `pending_new` (GTC, expire 2026-09-03).

## Stop Loss Enforcement

The `crypto-stop-monitor-1min` cron runs every minute and enforces stops programmatically via market orders (Alpaca crypto does NOT support stop/stop_limit order types). Verified cron is healthy via `cronjob list`.

## Key Takeaways for Next Cycle

1. **Use Alpaca REST bars with `start=` parameter** for authoritative 1h MACD (50 bars guaranteed)
2. **CoinGecko scanner MACD is unreliable** for 1h timeframe (sparkline resolution unclear)
3. **Scale-out limit orders work** — continue 50% @ +5%, 30% @ +10% pattern
4. **No new entries until histogram rises 2+ candles** — prevents false breakouts
5. **Voice delivery via cron-voice-deliver.py works** — media path returned for Telegram delivery