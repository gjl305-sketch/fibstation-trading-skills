# Premarket Session Log — 2026-06-07 (Sunday 8 PM ET)

## Account State (Pre-Session)
- Portfolio: $108,171.86
- Cash: $101,946.01
- Buying Power: $221,014.81 (4× margin, daytrading)
- Existing Positions: 5 crypto (AVAX, DOGE, ETH, LINK, PEPE) — $6,225.85
- Daytrades: 0 / 5 (PDT: false)
- Open positions: 5/10 max | Unique stocks today: 0/15 | Orders today: 0/15

## Scanner Sources
- Benzinga Premarket Movers (benzinga.com/premarket)
- StockAnalysis Premarket Gainers (stockanalysis.com/markets/premarket/gainers/)
- TradingView Pre-Market Gappers (tradingview.com/markets/stocks-usa/market-movers-pre-market-gappers/)

## Scanner Results (Top Gap-Ups from TradingView Gappers)

| Symbol | Company | Gap | Premkt Price | Premkt Vol | Prev Close | Rel Vol (est) |
|--------|---------|-----|--------------|------------|------------|---------------|
| **BGMS** | Bio Green Med Solution | **+159.43%** | $2.72 | 33.81M | $1.06 | **~148×** |
| HKIT | Hitek Global Inc | +55.33% | $0.379 | 22.63M | $0.352 | ~2.6× (pulled back) |
| MRLN | Merlin Inc | +46.24% | $9.18 | 5.44M | $7.20 | ~6× |
| **RMSG** | Real Messenger Corp | **+45.45%** | $3.27 | 77.73M | $1.10 | **~10.5×** |
| SMTK | SmartKem Inc | +27.56% | $0.591 | 134.99M | $0.33 | ~202× (no ask) |
| DEVS | DevvStream Corp | +9.85% | $0.689 | 34.05M | $0.58 | ~1.9× |
| BESS | Bimergen Energy | +6.23% | $4.56 | 6.91M | $3.52 | ~17× |

## Verification via Alpaca Snapshots (Real-Time)

| Symbol | Prev Close (Alpaca) | Last Trade | Ask/Bid | Gap | Today Vol | Avg Vol (est) | Rel Vol | Spread |
|--------|---------------------|------------|---------|-----|-----------|---------------|---------|--------|
| **BGMS** | $1.06 | $1.70 | $1.72/$1.69 | **+60.4%** | 252K | ~1.7K | **148×** | **1.76%** ✓ |
| **RMSG** | $1.10 | $1.60 | $1.61/$1.57 | **+45.5%** | 607K | ~57.6K | **10.5×** | **2.5%** ✓ |
| SMTK | $0.33 | $0.42 | No ask | +27.5% | 566K | ~2.8K | 202× | N/A ✗ |
| HKIT | $0.35 | $0.26 | No ask | -26% | 167K | ~63K | N/A | N/A ✗ |
| MRLN | $7.20 | $8.60 | No ask / $7.41 | +19.4% | 548K | ~91K | 6× | N/A ✗ |
| DEVS | $0.58 | $0.69 | -/- | +19% | - | ~18M | <5× | - ✗ |
| BESS | $2.97 | $3.59 | $4.13/$3.04 | +21% | 104K | ~139K | <1× | 26% ✗ |

**Selected (2):** BGMS, RMSG — both meet ALL v2.2 penny stock criteria
**Rejected (5):** SMTK (no ask liquidity), HKIT (pulled back, no ask), MRLN (no ask, >$5, small cap not penny), DEVS (rel vol <5×), BESS (rel vol <5×, spread 26%)

## Orders Placed (Sequential Limit Buys — Fallback Pattern)

| Symbol | Qty | Limit | Order ID | Client Order ID | Notional | Status |
|--------|-----|-------|----------|-----------------|----------|--------|
| BGMS | 2900 | $1.72 | 6d82aa44-c9d0-48ec-a676-35e4efdbc3ee | e6671225-a7cb-46a5-8211-a2b578c4aee7 | ~$4,988 | accepted |
| RMSG | 3100 | $1.61 | 260995c0-b542-41f8-9652-5e91ce717f28 | f95fd2d7-9979-4111-9257-813c0f7a38a3 | ~$4,991 | accepted |

Both placed with: `extended_hours: true`, `type: "limit"`, `time_in_force: "day"`, `side: "buy"`
Qty rounded to nearest 100 shares (starter = 5% portfolio / limit_price)

## Failed Stop/Stop_Limit Attempts (Wash Trade Protection)

| Symbol | Attempt | Error |
|--------|---------|-------|
| BGMS | stop_limit sell $1.62/$1.63 (5% below entry) | `potential wash trade detected... sell limit price should be greater than existing buy limit price ($1.72)` |
| BGMS | stop_limit sell $1.63/$1.64 (4.7% below entry) | Same wash trade rejection |

**Root Cause:** Alpaca rejects ANY sell-side order (stop, stop_limit) where the sell limit/stop price is **below** an existing buy limit price for the same symbol, even if the buy is unfilled (`accepted` status). This applies in both extended and regular hours.

## Workaround Strategy (For This Session)
1. **Wait for fills** — Monitor `mcp_alpaca_get_all_positions` for position creation
2. **At 9:30 AM ET (market open)** — Place stop loss orders at 5% below avg fill using `type: "stop"` (no extended_hours, regular session)
3. **Alternative (if bracket not used)** — Cancel premarket limit buys, then place bracket orders (but lose queue position)

## Portfolio Impact (If Both Fill)
- BGMS: ~$4,988 (4.6% of portfolio)
- RMSG: ~$4,991 (4.6% of portfolio)
- Total new exposure: ~$9,979 (9.2% of portfolio) — under 10% cap
- Remaining buying power: ~$211K
- Positions: 5 crypto + 2 stock = 7/10 max
- Unique stocks today: 2/15 max
- Orders placed: 2/15 max

## Penny Stock Circuit Breaker
- 0 penny losses so far
- Threshold: 2 penny losses → no more pennies today
- Pennies in play: BGMS, RMSG (2 symbols)

## Key Lessons Reinforced
1. **Sequential limit + delayed stops still blocked by wash trade protection** — Cannot place stop_limit below unfilled buy limit
2. **Bracket order remains the only reliable premarket pattern** — Single atomic order bypasses wash trade check entirely
3. **TradingView Gappers > Gainers** — Gappers shows true gap% (prev close → premarket open); Gainers shows % change from prev close (can include afterhours drift)
4. **Alpaca snapshot essential for real spread/volume** — Web sources show stale/aggregate data; Alpaca gives live tight spreads and actual premarket volume
5. **Parameter types matter** — `qty` and `limit_price` must be **strings**, not numbers
6. **Qty rounding to 100s** — Alpaca may reject odd lots for micro-cap symbols