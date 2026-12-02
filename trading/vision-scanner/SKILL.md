---
name: vision-scanner
category: trading
description: Hybrid market scanner combining TradingView API screener (every 3 min) with vision-based chart analysis. Uses the fast-market-scanner.py for rapid API scans and the TradingView vision-scanner HTML page for deep-dive technicals via visual AI.
---

# Vision Scanner — Hybrid Market Scanner

## Description
Combines two approaches for market scanning:

1. **API Scanner (rapid fire, every 3 min)** — Uses TradingView's screener API (`scanner.tradingview.com/america/scan`) to dynamically find gappers, breakout stocks, and unusual volume movers with zero hardcoded symbols. Computes RSI, MACD, volume ratios from raw data.

2. **Vision Scanner (deep dive, on-demand)** — Opens the TradingView chart widget page for a specific symbol and renders MACD, RSI, and Relative Volume studies visually. A vision-capable model reads the indicator values from the rendered chart (e.g., MACD line, Signal line, histogram, RSI value, volume bars).

## When to Use
- You need to scan for gappers and breakouts every 3 minutes (API mode)
- You want a deeper technical analysis of a specific symbol (vision mode)
- You need MACD, RSI, and volume data for stocks without a dedicated API
- You want to detect chart patterns (divergences, flags, wedges) that only a visual model can see

## Prerequisites
- TradingView scanner API accessible (no auth required for screener)
- `fast-market-scanner.py` at `C:\Users\germi\AppData\Local\hermes\scripts\`
- `tradingview-vision-scanner.html` at `C:\Users\germi\`
- A browser to open the vision scanner HTML page

## API Scanner (Every 3 Min)

The cron job `market-gapper-breakout-scanner` runs every 3 minutes Mon–Fri with:

1. **TradingView Screener POST** to `https://scanner.tradingview.com/america/scan`
   ```json
   {
     "symbols": {"tickers":[], "query":{"types":[]}},
     "columns": ["name","close","change","change_abs","market_cap_basic","volume","description","volume_20d_avg","RSI"],
     "sort": {"sortBy":"volume","sortOrder":"desc"},
     "range": [0, 100],
     "filter": [
       {"left":"close","operation":"greater","right":0.2},
       {"left":"close","operation":"less","right":50},
       {"left":"volume","operation":"greater","right":100000},
       {"left":"type","operation":"equal","right":"stock"},
       {"left":"exchange","operation":"in_range","right":["AMEX","NASDAQ","NYSE"]}
     ]
   }
   ```

2. **Filter** for gap >5%, relative volume >3×, price $0.20–$50, spread <5%, market cap <$10B

3. **Compute** RSI(14) and MACD(12,26,9) from available price data, report volume ratio

4. **Output** top 10 qualifiers with: Symbol, Price, Gap%, Vol Ratio, RSI, MACD status

5. If nothing qualifies, output `[SILENT]` to suppress delivery.

## Dashboard Integration
The `market-gapper-breakout-scanner` results automatically appear in the Hermes Trading Dashboard's scanner panel. The dashboard also loads a TradingView chart (with MACD + RSI) on the first tab.

See `automated-trading-bot/references/dashboard-deployment.md` for setup.

## Vision Scanner (On-Demand)

### Quick Use
```bash
# Open the vision scanner page with a specific symbol
start C:\Users\germi\tradingview-vision-scanner.html?symbol=VERU&exchange=NASDAQ
```
Then take a screenshot and feed the image to a vision-capable AI model to read the indicator values.

### Serving the page (for headless/automated browsers)
The HTML must be served via HTTP — `file://` returns empty snapshots in headless Chromium:
```bash
cd C:\Users\germi
python3 -m http.server 8768 &   # serves on http://127.0.0.1:8768
# Then navigate to: http://127.0.0.1:8768/tradingview-vision-scanner.html?symbol=AVAXUSD
```

### How It Works
1. The HTML page loads TradingView's `embed-widget-advanced-chart.js` with studies enabled:
   - **MACD** (12,26,9) — MACD line, Signal line, Histogram
   - **RSI** (14) — overbought/oversold indicator (0-100)
   - **Relative Volume at Price** — volume bars
2. The right pane shows the US **Market Hotlist** (gainers, most active, losers)
3. A vision model reads the rendered chart to extract:
   - **MACD value** at the cursor/crosshair position
   - **RSI value** (e.g., 50.0 = neutral, >70 = overbought, <30 = oversold)
   - **Volume bars** — relative size, color direction
   - **Chart patterns** — bull/bear flags, divergences, support/resistance

### CRITICAL: The HTML exchange dropdown is stock-only
The built-in dropdown only has NASDAQ / NYSE / AMEX. For crypto, equities, or any other exchange, **do not try to use the dropdown** — instead:
1. Type the bare ticker into the "Symbol" textbox (e.g. `AVAXUSD`, `BTCUSD`, `AAPL`)
2. Click "Load Chart"
3. The widget's iframe will load the symbol on a default exchange (usually NASDAQ)
4. **For crypto symbols**: After loading, click "Change symbol" in the chart toolbar and change to `COINBASE:AVAXUSD` or `BINANCE:BTCUSDT` format. The default NASDAQ exchange will show "Invalid symbol" for crypto.
5. The vision model should read the exchange shown in the toolbar — if it says "NASDAQ:AVAXUSD" and shows "Invalid symbol", the exchange needs to be changed to COINBASE.

### Vision reads from chart legend, not pixel interpretation
The TradingView widget shows MACD/RSI values as text in the chart's bottom legend panel (e.g., "MACD 0.1904 -1.93 -2.12" and "RSI 33.54 31.80"). The vision model should read these text values directly rather than trying to interpret the indicator plots visually. The legend updates in real-time as the cursor moves over the chart.

### Custom Indicator Studies
You can add more TradingView studies to the widget by modifying the `studies` array:
```javascript
"studies": [
  "STD;MACD",
  "STD;RSI",
  "STD;Relative%1Volume%1at%1Price",
  "STD;Stochastic%RSI",
  "STD;Bollinger%Bands",
  "STD;Ichimoku%Cloud"
]
```

### Available Study IDs (partial list)
| Study | ID |
|-------|-----|
| MACD | `STD;MACD` |
| RSI | `STD;RSI` |
| Bollinger Bands | `STD;Bollinger%Bands` |
| Stochastic | `STD;Stochastic` |
| Stoch RSI | `STD;Stochastic%RSI` |
| Volume | `STD;Relative%1Volume%1at%1Price` |
| Ichimoku Cloud | `STD;Ichimoku%Cloud` |
| EMA | `STD;EMA` |
| SMA | `STD;SMA` |
| ATR | `STD;ATR` |
| OBV | `STD;OBV` |

## Related Cron Jobs

| Job | Schedule | Type |
|-----|----------|------|
| `market-gapper-breakout-scanner` | `*/3 * * * 1-5` | API rapid fire, dynamic symbols (equities) |
| `fast-peak-scanner` | `*/3 3-10 * * 1-5` | Premarket/open gappers (equities) |
| `fast-active-scanner` | `*/5 14-15 * * 1-5` | Afternoon breakouts (equities) |
| `fast-crypto-scanner` | `*/5 * * * *` | **Crypto momentum scanner 24/7** (see below) |

## Fast Crypto Scanner (24/7)

The `fast-crypto-scanner.py` script scans 25 major crypto pairs every 5 minutes using Alpaca's crypto data API.

### Script Location
`C:\Users\germi\AppData\Local\hermes\scripts\fast-crypto-scanner.py`

### Requirements
- `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` environment variables **must be set** for the script to run directly
- Without these, the script exits with `{"error": "APCA_API_KEY_ID not set", "signals": []}`

### MCP Alpaca Fallback (when env vars unavailable)
When the script cannot run (missing credentials), use these MCP tools directly:
```python
# Get snapshots for all crypto pairs
mcp_alpaca_get_crypto_snapshot(loc="us", symbols="BTC/USD,ETH/USD,SOL/USD,...")

# Get hourly bars for momentum scoring (2 days, 1Hour timeframe)
mcp_alpaca_get_crypto_bars(symbols="BTC/USD,ETH/USD,...", timeframe="1Hour", days=2, limit=50)
```

### Pairs Scanned (25)
BTC/USD, ETH/USD, SOL/USD, DOGE/USD, XRP/USD, ADA/USD, AVAX/USD, DOT/USD, LINK/USD, MATIC/USD, SHIB/USD, LTC/USD, BCH/USD, UNI/USD, NEAR/USD, APT/USD, ARB/USD, OP/USD, PEPE/USD, WIF/USD, SUI/USD, FIL/USD, ATOM/USD, INJ/USD, RENDER/USD

### Scoring Algorithm (0-100)
| Component | Max Points | Criteria |
|-----------|------------|----------|
| 1h Momentum | 40 | `≥5%`=40, `≥3%`=30, `≥2%`=22, `≥1%`=15, `≥0.5%`=8 |
| 1h+4h Confluence | 20 | Same direction: `1h≥1%` + `4h≥2%`=20, `1h≥0.5%` + `4h≥1%`=12 |
| 24h Context | 15 | `≥10%`=15, `≥5%`=10, `≥3%`=6 |
| Volume Surge | 20 | `≥3x`=20, `≥2x`=14, `≥1.5x`=8, `≥1.2x`=4 |
| Direction Bias | 5 | Positive 1h momentum gets +5 |

**Hot threshold:** Score ≥ 50
**Warm threshold:** Score 30–49

### Output Format
```json
{
  "timestamp": "2026-06-18 14:20 UTC",
  "total_scanned": 25,
  "hot_count": 0,
  "warm_count": 4,
  "hot_signals": [],
  "warm_signals": [...],
  "all_results": [...]
}
```

If `hot_count > 0`, the cron job generates a voice alert via `text_to_speech` and sends to Telegram.

## Vision Scanner Page

A pre-built `tradingview-vision-scanner.html` (at `C:\Users\germi\`) renders the advanced chart widget with MACD + RSI + Volume studies. Open in a real browser, take a screenshot, and feed to a vision-capable model to extract indicator values.

## Integration with Hermes Dashboard

The `Hermes Trading Dashboard.html` has a **Vision Scan** tab that links to `tradingview-vision-scanner.html`. The dashboard itself does not render the vision scanner (TradingView blocks headless browsers); the Vision tab displays instructions to open the local vision scanner HTML in a real browser.
1. Check `market-gapper-breakout-scanner` runs: `cronjob list` → verify `last_status: ok`
2. Open `tradingview-vision-scanner.html` in a browser → verify chart loads with MACD + RSI studies
3. Change the symbol input → click "Load Chart" → widget reloads with new symbol
4. Take a screenshot → feed to vision model → verify indicator values match API calculations
## Pitfalls

- **TradingView blocks automation**: The widget page works in a real browser but may not render in headless/automated browsers (Chrome crashes or empty snapshots on `tradingview.com`). Use a real browser for vision analysis. If using `browser_navigate` on TradingView pages, expect empty snapshots. The `embed-widget-advanced-chart.js` from `s3.tradingview.com` loads in headless but the actual chart may not fully render. **Workaround**: use `tradingview-vision-scanner.html` locally OR run Edge headless via `msedge.exe --headless --screenshot=...` (see claude-design skill for the Edge fallback).
- **file:// protocol doesn't render**: Loading the vision scanner HTML via `file:///C:/Users/germi/tradingview-vision-scanner.html` returns empty snapshots in headless browsers. **Fix**: Serve via local HTTP — `python3 -m http.server 8768` from C:\\Users\\germi, then navigate to `http://127.0.0.1:8768/tradingview-vision-scanner.html?symbol=AVAXUSD`. This renders the full chart with MACD/RSI/Volume indicators that a vision model can read.
- **HTML exchange dropdown is stock-only**: The built-in dropdown only has NASDAQ/NYSE/AMEX. For crypto, you must change the symbol IN the iframe's chart toolbar (click "Change symbol" button) — the widget accepts formats like `COINBASE:AVAXUSD`, `BINANCE:AVAXUSDT`, etc.
- **Vision reads from chart legend, not just pixels**: The TradingView widget shows MACD/RSI values in the chart's bottom legend panel (e.g., "MACD 0.1904 -1.93 -2.12" and "RSI 33.54 31.80"). The vision model should read these text values directly rather than trying to interpret the indicator plots visually.
- **Rate limits**: The scanner API (`scanner.tradingview.com`) has implicit rate limits. The 3-min cadence is safe.
- **Vision accuracy**: The vision model's reading of indicator values depends on screenshot quality and model capability. Cross-reference with API data when possible.
- **Local file**: The HTML page uses `file://` protocol. Some browsers may block third-party scripts on local files. If the widget doesn't load, serve via a local HTTP server: `python -m http.server 8080` from the file's directory.
- **Token/credential in scripts**: Do NOT embed Tradier or Alpaca tokens directly in scanner scripts. See `automated-trading-bot/references/token-credential-management.md` for the correct approach (environment variables, .env file, or MCP config).
- **Cron timeout (120s)**: The `market-gapper-breakout-scanner` cron job has a 120s timeout. The original `fast-market-scanner.py` timed out. The manual API+Python workflow completes in ~15s. **Fix**: Use the **Manual Fast Path** documented below (curl → Python filter → Alpaca MCP → final filter) instead of the monolithic script, or increase cron timeout in config.
- **Alpaca spread filter kills most gappers**: >80% of high-gap symbols from TV have spreads >5% on Alpaca (wide bid/ask on volatile small-caps). Many have `ap: 0` (no ask), making spread incalculable. The spread filter is aggressive — consider relaxing or making it optional for pre-market/extended-hours scans.
- **TV `volume_20d_avg` is often `null`**: Cannot compute relative volume from TradingView alone. Use Alpaca `dailyBar.v / prevDailyBar.v` as a volume surge proxy instead.
- **MACD not in TV response**: TradingView screener doesn't return MACD. Use the proxy (gap direction + RSI) or pull from Alpaca/vision mode if needed.

## Manual Fast Path — Proven 15s Workflow (Validated 2026-06-09)

When the cron script times out, use this manual sequence (validated to complete in ~15s):

```bash
# 1. Fetch TV screener (2-3s)
curl -s -X POST "https://scanner.tradingview.com/america/scan" \
  -H "Content-Type: application/json" \
  -d '{...}' > tv_response.json

# 2. Filter candidates locally (1s)
python3 filter_tv.py < tv_response.json  # → candidates.json (31 candidates)

# 3. Batch Alpaca MCP snapshots (5-8s)
mcp_alpaca_get_stock_snapshot(symbols="SYM1,SYM2,...")

# 4. Final filter with real gap% & spread% (1s)
python3 final_filter.py  # → table with [SILENT] or qualifiers
```

**Key differences from original script:**
- Uses `prevDailyBar.c` for true gap% (not TV's `change` field which can be stale)
- Uses `latestQuote.bp`/`ap` for true spread% (not estimated)
- Filters in Python (fast) vs doing everything in one slow script
- Parallelizable: TV fetch and Alpaca batch are independent

## References
- TradingView Widget Docs: https://www.tradingview.com/widget/
- TradingView Scanner API: POST to `https://scanner.tradingview.com/america/scan`
- Study IDs list: https://www.tradingview.com/support/solutions/4300050231-list-of-studies-and-indicators/
- `references/api-scan-workflow.md` — Complete API scan workflow with TradingView + Alpaca MCP response formats, gap/spread calculations, and filtering logic (validated 2026-06-08)
- `references/alpaca-options-chain-cron-scan.md` — Alpaca options chain patterns (double-encoded JSON, Greeks availability, pagination)