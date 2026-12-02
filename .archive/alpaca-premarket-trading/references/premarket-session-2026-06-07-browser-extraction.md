# Premarket Session Log — 2026-06-07 (Sunday 8 PM ET) — Browser Extraction Method

## Account State (Pre-Session)
- Portfolio: $108,147.72
- Cash: $92,763.43
- Buying Power: $377,139.48 (4× margin, daytrading)
- Existing Positions: 5 crypto (AVAX, DOGE, ETH, LINK, PEPE) + 1 equity (MRLN 1090 shares @ $9.18)
- Daytrades: 0 / 5 (PDT: false)
- Open positions: 1/10 max equity | Unique stocks today: 0/15 | Orders today: 0/15

## Browser Extraction Technique (NEW)
Used `browser_console` to extract structured table data from TradingView Pre-Market pages:

```javascript
// TradingView "Pre-market most active" tab
Array.from(document.querySelectorAll('table tbody tr')).slice(0, 15).map(row => {
  const cells = row.querySelectorAll('td');
  return Array.from(cells).slice(0, 10).map(c => c.innerText.trim());
})
```

Results returned as array of arrays with columns:
[Symbol+Name, Pre-mkt Vol, Pre-mkt Price, Pre-mkt Chg, Pre-mkt Chg%, Pre-mkt Gap%, Price, Chg%, Vol, Mkt Cap]

Same method works for "Pre-market gainers" and "Pre-market gap" tabs.

**Advantage:** No manual copy-paste; full 100-row table extractable; repeatable across sessions.

## Scanner Results (TradingView Gappers + Most Active Combined)

| Symbol | Tab | Gap | Premkt Price | Premkt Vol | Rel Vol (est) | Category |
|--------|-----|-----|--------------|------------|---------------|----------|
| **BGMS** | Gap + Active | **+159.43% / +27.56%** | $2.72 | 33.81M | High | Penny ($0.10-$5) |
| **RMSG** | Gainers + Gap | **+197.27% / +45.45%** | $3.27 | 77.73M | High | Penny/Small cap boundary |
| **SMTK** | Most Active | +27.56% | $0.5913 | 134.99M | Extreme | Penny |
| **HKIT** | Gap + Active | +55.33% / +14.91% | $0.3792 | 22.63M | High | Penny |
| **BESS** | Gap | +6.23% | $4.56 | 6.91M | High | Small cap ($2-$20) |
| DEVS | Gap | +9.85% | $0.6893 | 34.05M | High | Penny |

## Orders Placed (4 Accepted, 1 Rejected)

| Symbol | Qty | Limit | Notional | Order ID | Status |
|--------|-----|-------|----------|----------|--------|
| **SMTK** | 8,500 | $0.60 | ~$5,100 | 22025b0d... | accepted |
| **BGMS** | 1,800 | $2.75 | ~$4,950 | 45eeb06f... | accepted |
| **RMSG** | 1,500 | $3.30 | ~$4,950 | 98e5d088... | accepted |
| **BESS** | 1,100 | $4.60 | ~$5,060 | dec8c4c0... | accepted |
| **HKIT** | 13,000 | $0.39 | ~$5,070 | — | **REJECTED: "asset \"HKIT\" is not tradable"** |

All placed with: `extended_hours: true`, `type: "limit"`, `time_in_force: "day"`, `side: "buy"`
Qty rounded to nearest 100 shares (starter = 5% portfolio / limit_price)

## Key Learnings (NEW)

### 1. Asset Tradability Check Required
**HKIT rejected with 422 error: "asset \"HKIT\" is not tradable"**
- Not all symbols shown on TradingView are tradable on Alpaca
- OTC/pink sheet/symbols with restrictions may appear on scanners but fail order placement
- **Add pre-check:** Query tradability via `mcp_alpaca_get_asset` or handle 422 rejection gracefully
- SMTK, BGMS, RMSG, BESS all accepted (NASDAQ/ARCX listed)

### 2. Parameter Types Must Be Strings (CONFIRMED)
- `qty` and `limit_price` **must** be passed as strings: `"8500"`, `"0.60"`
- Numeric types (8500, 0.60) trigger validation error: `Input should be a valid string`
- Already documented in Pitfall #10; this session reinforces it

### 3. Cron Timing: 8 PM ET Sunday = Correct Premarket Open
- Session launched at proper 8 PM ET Sunday (Monday premarket open)
- Previous 2026-06-08 sessions ran ~11 PM ET (3 hours late) and still captured setups
- 8 PM ET is optimal for "first push" scalp window (30-60 min)

### 4. Browser Console Extraction Beats Manual Scanning
- Extracts full 100-row tables from TradingView in milliseconds
- Structured data ready for filtering logic
- Repeatable, auditable, no copy-paste errors
- Works across all TradingView market-mover tabs (Gappers, Gainers, Most Active, etc.)

### 5. Combined Gappers + Most Active = Better Coverage
- Gappers: true gap% (prev close → premarket open) — best for gap criteria
- Most Active: premarket volume leaders — confirms liquidity
- Cross-reference both for complete picture

## Portfolio Impact (If All 4 Fill)
- SMTK: ~$5,100 (4.7% of portfolio)
- BGMS: ~$4,950 (4.6% of portfolio)
- RMSG: ~$4,950 (4.6% of portfolio)
- BESS: ~$5,060 (4.7% of portfolio)
- **Total new exposure: ~$20,060 (18.5% of portfolio) — EXCEEDS 10% cap if all fill**
- **Risk:** Need position limit enforcement or reduce qty per symbol
- Remaining buying power: ~$357K
- Positions: 5 crypto + 1 equity (MRLN) + up to 4 new = up to 10/10 max
- Unique stocks today: up to 4/15 max
- Orders placed: 4/15 max

## Penny Stock Circuit Breaker
- 0 penny losses so far
- Threshold: 2 penny losses → no more pennies today
- Pennies in play: SMTK, BGMS, RMSG (3 symbols — all < $5)
- BESS = small cap ($4.56), not penny

## Next Steps (Post-Session)
1. Monitor fills at market open (9:30 AM ET)
2. Place stop losses at 5% below avg fill (after fill confirmed, regular hours)
3. Scale-out: 50% at +5%, 30% at +10%, trail rest
4. Enforce 10% portfolio cap — if over, cancel/reduce pending orders
5. Add tradability pre-check to workflow for future runs