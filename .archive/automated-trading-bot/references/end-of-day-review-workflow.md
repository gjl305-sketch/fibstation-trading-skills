# End-of-Day Trading Review Workflow

**Cron Job:** `trading-day-review` — `0 20 * * 1-5` (8:00 PM ET, Mon-Fri, after market close)

**Agent-driven** — Full Hermes agent context with Alpaca MCP tool access. Produces comprehensive daily performance analysis.

---

## Workflow Steps

### 1. Market Status Verification
```python
clock = mcp_alpaca_get_clock()
# Confirm market is closed, capture next_open/next_close
```

### 2. Today's Executed Trades (Fills)
```python
fills = mcp_alpaca_get_account_activities_by_type(
    activity_type="FILL",
    after="2026-06-08T00:00:00-04:00",
    until="2026-06-09T00:00:00-04:00",
    direction="desc",
    page_size=100
)
# Filter for side="sell" (exits) and side="buy" (entries)
# Group by symbol to identify round-trips
```

### 3. Portfolio History (Daily P&L)
```python
portfolio = mcp_alpaca_get_portfolio_history(
    after="2026-06-08T00:00:00-04:00",
    until="2026-06-09T00:00:00-04:00"
)
# equity, profit_loss, profit_loss_pct arrays
```

### 4. Market Movers — Missed Opportunities
```python
# Stocks
movers = mcp_alpaca_get_market_movers(market_type="stocks", top=20)
# gainers: percent_change > 10% that were NOT traded
# losers: percent_change < -10% for context

# Crypto
crypto_movers = mcp_alpaca_get_market_movers(market_type="crypto", top=10)
```

### 5. Most Active Stocks (Volume Confirmation)
```python
actives = mcp_alpaca_get_most_active_stocks(market_type="stocks", by="volume", top=20)
# Cross-reference with movers for conviction
```

### 6. Current Prices vs Exit Prices (Premature Exit Analysis)
```python
# For every symbol SOLD today:
latest = mcp_alpaca_get_stock_latest_trade(symbols="SYMBOL1,SYMBOL2,...")
# Compare current price to exit price
# Calculate $ left on table
```

### 7. Catalyst Investigation (News)
```python
news = mcp_alpaca_get_news(
    symbols="SYM1,SYM2,...",  # Top movers + traded symbols
    start="2026-06-08",
    end="2026-06-09",
    limit=20
)
# Identify fundamental catalysts: earnings, FDA, contracts, mergers, sector momentum
```

### 8. Current Positions (Unrealized P&L)
```python
positions = mcp_alpaca_get_all_positions()
# Open positions carried overnight
```

---

## Report Structure (Produced by This Workflow)

### Section 1: Today's Executed Trades
- Round-trip stocks: entry/exit time, price, qty, P/L ($, %), hold time
- Crypto scaling summary: total qty sold, avg price, range
- New positions opened
- Net realized P/L

### Section 2: Missed Opportunities — Movers NOT Traded (>10% gain)
- Symbol, % change, price, volume
- Catalyst (from news)
- Technical signals pre-move

### Section 3: Premature Exits — Unrealized Gains Left on Table
- Symbol, exit price, current price, post-exit move
- $ left on table per symbol + total

### Section 4: Post-Sale Price Action Analysis
- 15-min bar analysis from exit to now
- Classification: continued climb / reversed (good exit) / sideways / explosive later

### Section 5: Catalyst Investigation (Top 5 Movers)
- News headlines + summaries
- Fundamental catalyst type
- Pre-move technical indicators

### Section 6: Key Lessons & Tomorrow's Prep
- Patterns worked / failed
- New rules / adjustments
- Watchlist for tomorrow

---

## Key Metrics Calculated

| Metric | Formula | Target |
|--------|---------|--------|
| Win Rate | winners / total round-trips | > 50% |
| Avg Winner | mean P&L of winners | > 2× avg loser |
| Risk/Reward | avg winner / abs(avg loser) | > 2:1 |
| Premature Exit $ | Σ (current - exit) × qty for winners sold early | Minimize |
| Missed Mover % | untraded >10% movers / total >10% movers | < 20% |

---

## Alpaca MCP Tools Reference (Complete Set Used)

| Tool | Purpose | Key Parameters |
|------|---------|----------------|
| `mcp_alpaca_get_clock` | Market status | — |
| `mcp_alpaca_get_account_activities_by_type` | Today's fills | `activity_type="FILL"`, `after/until` today |
| `mcp_alpaca_get_portfolio_history` | Daily equity/P&L curve | `after/until` today |
| `mcp_alpaca_get_market_movers` | Gainers/losers | `market_type="stocks\|crypto"`, `top=20` |
| `mcp_alpaca_get_most_active_stocks` | Volume leaders | `by="volume"`, `top=20` |
| `mcp_alpaca_get_stock_latest_trade` | Current price (post-close) | `symbols="..."` |
| `mcp_alpaca_get_news` | Catalyst discovery | `symbols="..."`, `start/end` today |
| `mcp_alpaca_get_all_positions` | Overnight positions | — |

---

## Common Patterns & Pitfalls (2026-06-08 Session)

### Pattern: Premature Full Exit on Momentum Runners
**Observed:** SMTK sold completely at $0.64 avg, continued to $0.696 (+8.8%)
**Fix:** Keep 20-30% runner on >30% intraday winners (scale-out rule already exists but not followed)

### Pattern: Missed News-Driven Super-Movers
**Observed:** INHD (+3,661%), SUNE (+420%) — both had clear catalysts visible pre-market
**Fix:** Pre-market scan MUST flag: reverse mergers, AI deals, public offerings

### Pattern: Chasing Halted Stocks
**Observed:** MRLN -3% in 3 minutes on circuit-breaker volatility
**Fix:** Never chase halted micro-caps — avoid circuit-breaker plays

### Pattern: Sector Momentum Missed
**Observed:** Clean energy sector (SUNE, ENPH, FCEL, FSLR) all moved together
**Fix:** Sector basket approach — buy the sector, not just one name

---

## Python Helper: EOD Review Data Collector

```python
async def collect_eod_data():
    """Collect all data needed for end-of-day review."""
    from datetime import datetime, timezone, timedelta
    
    et = pytz.timezone('US/Eastern')
    today = datetime.now(et).date()
    today_start = et.localize(datetime.combine(today, datetime.min.time())).isoformat()
    today_end = et.localize(datetime.combine(today + timedelta(days=1), datetime.min.time())).isoformat()
    
    data = {}
    
    # 1. Market clock
    data['clock'] = mcp_alpaca_get_clock()
    
    # 2. Fills
    data['fills'] = mcp_alpaca_get_account_activities_by_type(
        activity_type="FILL",
        after=today_start,
        until=today_end,
        direction="desc",
        page_size=200
    )
    
    # 3. Portfolio history
    data['portfolio'] = mcp_alpaca_get_portfolio_history(
        after=today_start,
        until=today_end
    )
    
    # 4. Market movers
    data['movers_stocks'] = mcp_alpaca_get_market_movers(market_type="stocks", top=20)
    data['movers_crypto'] = mcp_alpaca_get_market_movers(market_type="crypto", top=10)
    
    # 5. Most active
    data['actives'] = mcp_alpaca_get_most_active_stocks(
        market_type="stocks", by="volume", top=20
    )
    
    # 6. Current positions
    data['positions'] = mcp_alpaca_get_all_positions()
    
    return data
```

---

## Related Files

- `references/cron-report-template.md` — Intraday monitor report format (every 3 min)
- `references/monitor-session-2026-06-08.md` — 5:20 AM monitor session
- `references/monitor-session-2026-06-08-premarket-v2.md` — 7:58 AM monitor session
- `references/monitor-session-2026-06-08-cron-report.md` — 10:59 AM monitor session
- `references/monitor-session-2026-06-08-crypto-positions.md` — 3:05 PM crypto monitor

---

*Workflow executed: 2026-06-08 20:00 ET (trading-day-review cron)*  
*Produced comprehensive report with 6 sections, 50+ data points*