# Alpaca MCP Options Scanning Workflow

## When to Use
When the Python scanner fails (missing script, $0.00 price bug, missing deps) or when you need real-time options data with Greeks.

## Step-by-Step Workflow

### 1. Get Stock Momentum
```python
# Via MCP tool
get_stock_bars(symbols="AMD,QQQ,NVDA,TSLA,AAPL,META,AMZN,AMD", timeframe="1Day", days=5, feed="iex")
```

**Filter criteria:**
- 3%+ daily move (lowered from 5% for mega-caps)
- Strong recovery pattern (V-shape, support bounce)
- Volume confirmation (2x+ average)

### 2. Get Option Chain with Greeks
```python
# Via MCP tool — this is the KEY endpoint
get_option_chain(
  underlying_symbol="AMD",
  expiration_date_gte="2026-07-17",  # ~35 DTE from today
  expiration_date_lte="2026-08-07",  # ~56 DTE from today
  strike_price_gte=515,              # OTM calls above spot
  strike_price_lte=560,              # within 10% OTM
  type="call",
  limit=200
)
```

**Response includes:**
- `greeks`: delta, gamma, theta, vega, rho
- `impliedVolatility`: IV percentage
- `latestQuote`: bid/ask with sizes
- `latestTrade`: last trade price
- `dailyBar`: OHLCV for the day
- `prevDailyBar`: previous day's OHLCV

### 3. Parse and Filter

**DTE Calculation:**
```python
from datetime import datetime
today = datetime.now()
exp_date = datetime.strptime("2026-07-31", "%Y-%m-%d")
dte = (exp_date - today).days  # Should be 49
```

**Filter Criteria:**
- DTE: 35-60 days
- Delta: 0.35-0.55 (slightly OTM)
- IV: >70%
- Bid/Ask spread: <15%
- Prefer higher volume contracts

### 4. Output Format

```
🎯 [SYMBOL] — [Company Name]
======================================================================
  Stock: $[PRICE] ([+X.X%] today)
  5-day: [LOW] → [HIGH] (recovery pattern)

  📋 OPTION: [STRIKE][C/P]
  ──────────────────────────────────────────────────
  Contract: [SYMBOL][DATE][TYPE][STRIKE]
  DTE: [X] days | Status: OTM by [X]%

  💰 PREMIUM:
    Bid: $[X] | Ask: $[X]
    Mid: $[X] | Spread: [X]%

  📊 GREEKS:
    Δ Delta:  [X]  → [interpretation]
    Γ Gamma:  [X]  → [interpretation]
    Θ Theta:  [X]  → daily decay: $[X]
    ν Vega:   [X]  → IV expansion benefit

  📈 VOLATILITY:
    IV: [X]% [interpretation]

  🎯 ENTRY PLAN:
    Entry: $[X] (limit at mid)
    Position: [X] contracts = $[X]
    Max Loss (30%): $[X]

  🎯 EXIT TARGETS:
    T1: $[X] (+60%) → sell half
    T2: $[X] (+100%) → trail stop
    T3: $[X] (+120%) → exit remainder
    Stop: $[X] (-25%)
```

## Key MCP Tool Differences

| Tool | Use Case | Data Quality |
|------|----------|--------------|
| `get_option_contracts` | List available contracts | Limited (100 max, often today only) |
| `get_option_chain` | Scan with filters | **BEST** — includes greeks, IV, quotes |
| `get_option_snapshot` | Full data for specific contracts | Complete but need symbol list first |

## Common Pitfalls

1. **`get_option_contracts` returns only today's expiration** — use `get_option_chain` with date filters instead
2. **Strike parsing**: Symbol format is `AMD260731C00545000` where `00545000` = strike $545.00 (divide by 1000, not 100)
3. **IV varies by expiration**: Jul 17 might have different IV than Jul 31 — compare across expirations
4. **Spread matters**: A $41.57/$46.74 spread (12.3%) is acceptable for momentum plays; >20% is too wide
5. **Volume filter**: Mega-cap options often have 10-100 daily volume; small caps need 200+
6. **`option_snapshot(feed="iex")` REJECTED** — "invalid option feed: iex". Use `feed="indicative"` or omit
7. **`option_snapshot(feed="opra")` REJECTED** — "HTTP 403: OPRA agreement is not signed". Always use `feed="indicative"`
8. **MCP rate limiting**: After 5-7 rapid `option_snapshot` calls, server becomes unreachable for ~50s. Batch 4-5 symbols per call, wait between batches
9. **Response sizes**: `get_option_contracts` returns 200KB+ for broad queries. Always narrow by symbol + date range + strike range
10. **Phantom scanner files**: `options-momentum-scanner-v3.py` does NOT exist. Use MCP tools directly.
11. **Symbols with no OTM calls in range**: Some stocks (e.g., NVDA at $205) have zero OTM calls in 14-60 DTE due to strike spacing. Always scan 5+ candidates.
12. **Batch queries with `underlying_symbols` (plural)**: Use `underlying_symbols="INTC,NOK,AAL"` to query multiple symbols in one call — more efficient than individual calls.

## Proven Workflow (2026-06-12 — Tested End-to-Step with full Greeks)

### Step 1: Multi-Source Momentum Identification
Use TWO data sources for better candidate selection:
```
get_market_movers(market_type="stocks", top=15)   → biggest % gainers/losers
get_most_active_stocks(by="volume", top=15)       → highest volume stocks
```
Cross-reference: stocks appearing in BOTH lists have momentum + liquidity.

Then get prices:
```
get_stock_snapshot(symbols="INTC,NOK,AAL,NVDA,SPCE")
```
Calculate daily change from `prevDailyBar.c` → `dailyBar.c`. Filter for 3%+ movers.

### Step 2: Pull Option Chains for Top Candidates
```
get_option_contracts(
  underlying_symbols="INTC,NOK,AAL",  # plural! batch multiple symbols
  expiration_date_gte="2026-06-19",   # ~7 DTE minimum
  expiration_date_lte="2026-08-07",   # ~56 DTE maximum
  limit=500
)
```
- Filter OTM calls (strike > spot), 14-60 DTE, OI > 100
- Some symbols may return 0 qualifying contracts — scan 5+ candidates

### Step 3: Get Greeks via Snapshots
```
get_option_snapshot(symbols="INTC260626C00130000,NOK260702C00016000,...", feed="indicative")
```
**CRITICAL**: `feed="opra"` returns 403 "OPRA agreement is not signed". Always use `feed="indicative"`.
Batch 4-5 symbols per call to avoid rate limits.

### Step 4: Score and Rank
Score by: delta proximity to 0.38 (30pts) + IV rank (25pts) + volume (20pts) + OI (15pts) + spread tightness (15pts).

### Step 5: Voice Alert (if quality setup)
```
text_to_speech(text="Options alert! [Symbol] showing strong momentum. [X]% move. Best play: [Strike]C, [DTE] DTE, Delta [X], premium [Y]. Target +60% to +120%.")
```

## Example: AMD Jul 31 $545C Analysis (2026-06-12)

```
Spot: $511.55 (+4.4% today)
Strike: $545 (6.5% OTM)
DTE: 49 days
Delta: 0.47
Gamma: 0.0028
Theta: -$0.60/day
Vega: 0.74
IV: 76.8%
Bid/Ask: $41.57 / $46.74 (12.3% spread)
Mid: ~$44.16

Entry: $44.00 (limit)
Target 1: $60.00 (+36%) — sell half
Target 2: $75.00 (+70%) — exit remainder
Stop: $35.00 (-20%)
```

## Cron Integration

For automated scanning, the cron job should:
1. Call `get_stock_bars` for watchlist
2. Filter for 3%+ movers
3. Call `get_option_chain` for top movers
4. Parse and filter options
5. Generate voice summary if quality setup found
6. Deliver to Telegram

Voice template:
"Options alert! [Symbol] showing strong momentum. [X]% move. Best play: [Strike]C, [DTE] DTE, Delta [X], premium [Y]. Target +60% to +120%."
