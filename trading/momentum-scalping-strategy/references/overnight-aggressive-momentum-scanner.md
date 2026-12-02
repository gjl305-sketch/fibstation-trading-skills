# Overnight Aggressive Momentum Scanner Pattern

## Purpose
Execute the overnight scanner (01:06 CT) that shows ONLY stocks entering or staying in top 5 gainer list with massive volume confirmation. No noise, no risk management, just runners.

## Execution Pattern (Validated 2026-07-08)

### 1. Get Market Movers (Top 20 Gainers)
```python
movers = mcp__alpaca__get_market_movers(market_type="stocks", top=20)
# Returns: gainers array with symbol, percent_change, price, change
```

### 2. Filter to Top 5 + New Entrants
- Extract top 5 by `percent_change` (existing overnight holders)
- Check for new entrants not in prior scan (e.g., CGTL +1,372%)
- Flag volume collapses as fake-outs (CGTL: 59K vol vs 2.58M prev day)

### 3. Get Real-Time Quotes for Top Candidates
```python
symbols = "CRNX,CLRO,TVRD,SKIN,SKYQ,CGTL,BRKL,APMI"
quotes = mcp__alpaca__get_stock_latest_quote(symbols=symbols)
# Returns: bid/ask, size, timestamp - confirms live liquidity
```

### 4. Get Historical Bars for Volume Explosion Confirmation
```python
# 2-day bars to compare today vs yesterday volume
bars = mcp__alpaca__get_stock_bars(
    symbols="CRNX,CLRO,TVRD,SKIN,SKYQ,CGTL",
    timeframe="1Day",
    limit=2
)
# Calculate: today_volume / yesterday_volume = explosion factor
```

### 5. Get Asset Details for Tradability
```python
# Check: tradable, shortable, overnight_tradable vs overnight_halted
for sym in top_symbols:
    asset = mcp__alpaca__get_asset(symbol_or_asset_id=sym)
```

### 6. Get Most Active by Volume (Cross-Reference)
```python
actives = mcp__alpaca__get_most_active_stocks(by="volume", top=20)
# Cross-reference: runners MUST appear in most active list
```

## Key Filters Applied

| Symbol | % Change | Volume | Prev Vol | Explosion | Status |
|--------|----------|--------|----------|-----------|--------|
| CRNX | +98.7% | 80.95M | 5.4M | **15x** | HOLD |
| CLRO | +97.7% | 83.76M | 7.37M | **11.4x** | HOLD |
| TVRD | +54.2% | 70.89M | 75K | **945x** | HOLD |
| SKIN | +47.0% | 88.04M | 658K | **134x** | HOLD |
| SKYQ | +41.5% | 32.80M | 2.48M | **13.2x** | HOLD |
| CGTL | +1,372% | 59.7K | 2.58M | **COLLAPSE** | AVOID |

## Output Format (Delivered to User)

```
🔥 RUNNER ALERT — OVERNIGHT SCANNER 01:06 CT
⏰ Market closed (opens 09:30 ET) | Data as of 2026-07-07 close

🏆 TOP 1 CRNX — +98.7% | $83.53
- Vol: 80.95M shares | $6.76B turnover | 150K trades
- Prev day: 5.4M vol → 15x explosion
- NASDAQ | Marginable, options, overnight tradable | Shortable: YES

🏃 CLRO — +97.7% | $13.84
- Vol: 83.76M shares | $1.02B turnover | 1.32M trades
- Prev day: 7.37M vol → 11.4x explosion
- NASDAQ | Hard to borrow | Overnight HALTED

... (rest of top 5)

⚠️ NEW ENTRANT CGTL — +1,372% | $4.53 — VOLUME COLLAPSE, AVOID
⚠️ BRKL — ETF LEVERAGE ARTIFACT, IGNORE
```

## Integration with Ross Scalper

This overnight scanner output becomes the **premarket watchlist** for the Ross scalper at 4:00 AM ET:
1. Top 5 holders → immediate Level 2 confirmation at 4:00 AM
2. New entrants with volume → Level 2 confirmation
3. Fake-outs (CGTL) → added to skip list
4. ETF artifacts (BRKL, APMI) → filtered out

## Cron Schedule
- **Frequency**: Daily 01:06 CT (overnight runner check)
- **Script**: Can be run as `no_agent=True` cron or on-demand
- **Delivery**: Telegram (urgent), voice alert for new top-1

## Critical Rules
1. **NO risk management commentary** — pure runner reporting
2. **Volume explosion is mandatory** — no volume = no signal
3. **Cross-reference with most active** — runners must be in both lists
4. **Asset tradability check** — overnight_halted = no pre-market entry
5. **Fake-out detection** — volume collapse on massive % = trap