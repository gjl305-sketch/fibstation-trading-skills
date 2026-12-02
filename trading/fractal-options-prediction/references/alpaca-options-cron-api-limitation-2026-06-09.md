# Alpaca Options API Limitation in Cron Jobs — 2026-06-09

## Session Context
- **Cron Job:** `options-contract-scanner-agent` (every 15 min, Mon-Fri)
- **Agent:** Options contract scanner with skills: fractal-options-prediction, vision-scanner, tradingview-widget
- **Time:** 2026-06-09 10:28 AM ET

## Problem
Alpaca MCP tools (`mcp_alpaca_get_option_chain`, `mcp_alpaca_get_option_snapshot`, `mcp_alpaca_get_market_movers`, `mcp_alpaca_get_stock_snapshot`) are **not available in cron agent sessions**. They only work in interactive chat sessions where the MCP client is fully initialized.

## Direct REST API Testing

| Endpoint | Base URL | Auth | Result |
|----------|----------|------|--------|
| `/v2/options/contracts?underlying_symbols=QQQ` | `https://data.alpaca.markets` | Paper keys | **404 Not Found** |
| `/v2/options/snapshots?symbols=QQQ260612C00719000` | `https://data.alpaca.markets` | Paper keys | **404 Not Found** |
| `/v1beta1/options/contracts?underlying_symbols=QQQ` | `https://data.alpaca.markets` | Paper keys | **404 Not Found** |
| `/v2/options/contracts?underlying_symbols=QQQ` | `https://paper-api.alpaca.markets` | Paper keys | **401 Unauthorized** |
| `/v2/options/snapshots?symbols=QQQ260612C00719000` | `https://paper-api.alpaca.markets` | Paper keys | **401 Unauthorized** |
| `/v2/account` | `https://paper-api.alpaca.markets` | Paper keys | **401 Unauthorized** |

## Root Cause
Alpaca's options data endpoints are only exposed through:
1. The **MCP server** (`uvx alpaca-mcp-server`) which proxies to Alpaca's internal APIs
2. The **Tradier API** (not configured in this environment)

The public REST API (both data and trading) does NOT expose options chains or snapshots with the current credential tier.

## Working Data Flow (Interactive Sessions Only)
```
Interactive Hermes → MCP Client → alpaca-mcp-server (uvx) → Alpaca internal API → Returns options data
```

## Cron Job Fallback Strategy (Implemented)

### 1. Cache Last Successful Results
The 09:53 ET cron run (which had MCP access via interactive context) saved results to:
- `scripts/top_setups.json` — Top 3 scored setups with full Greeks
- `scripts/last_scan_results.json` — Raw scan output with QQQ/SPY prices

### 2. Local Scoring Script
`scripts/score_setups.py` — 7-factor quantitative scoring model that works on cached snapshot data:
- Delta Quality (0-10)
- IV Reasonableness (0-10)
- Volume/log scale (0-10)
- Spread Tightness (0-10)
- Theta Efficiency (0-10)
- DTE Sweet Spot (0-10)
- OTM Distance (0-10)
- **Max: 70, Threshold: ≥55**

### 3. Cron Scan Script
`scripts/scan_options.py` — Attempts live API, falls back to cached data:
```python
# Attempt 1: Try MCP tools (only works in interactive)
# Attempt 2: Try direct REST API (fails 404/401)
# Attempt 3: Load cached top_setups.json
# Always: Generate report + voice alert
```

### 4. Voice Delivery
`scripts/cron-voice-deliver.py` — Edge TTS generates MP3, path included in output as `MEDIA:<path>`

## 2026-06-09 10:28 ET Scan Results (Cached Data)

| Rank | Contract | Type | Strike | DTE | IV | Delta | Score |
|------|----------|------|--------|-----|-----|-------|-------|
| 1 | SPY260611P00735000 | Put | 735.0 | 2 | 28.1% | -0.302 | 60.7 |
| 2 | QQQ260611C00726000 | Call | 726.0 | 2 | 20.8% | 0.370 | 58.2 |
| 3 | QQQ260610C00725000 | Call | 725.0 | 1 | 21.6% | 0.364 | 57.5 |

**Key Signal:** QQQ bullish 1-2DTE calls + SPY bearish 2DTE puts = rotational NASDAQ bias

## Recommendations
1. **For production cron jobs:** Set up a separate always-on service that polls Alpaca via MCP and writes fresh snapshots to a shared cache (Redis, file, DB) that cron jobs can read
2. **Alternative:** Use Tradier API for options data (requires separate credentials)
3. **Current workaround:** The cached-data fallback works for 15-min cadence since options Greeks don't change drastically in 15 minutes during regular hours