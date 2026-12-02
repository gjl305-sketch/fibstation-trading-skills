# Premarket Session Log — 2026-06-08 (Sunday 8 PM ET)

## Account State (Pre-Session)
- Portfolio: $108,169.98
- Cash: $101,946.01
- Buying Power: $407,784.04 (4× margin)
- Existing Positions: 5 crypto (AVAX, DOGE, ETH, LINK, PEPE) — $6,223.97
- Daytrades: 0 / 5 (PDT: false)

## Scanner Results (StockAnalysis.com Premarket)

| # | Symbol | Company | Gap | Price | Volume | Mkt Cap |
|---|--------|---------|-----|-------|--------|---------|
| 1 | RMSG | Real Messenger Corp | +183.64% | $3.12 | 89.0M | $19.1M |
| 2 | BGMS | Bio Green Med Solution | +162.26% | $2.78 | 39.4M | $8.3M |
| 3 | STI | Solidion Technology | +96.17% | $44.55 | 17.3M | $276.7M |
| 4 | SMTK | SmartKem Inc | +84.06% | $0.59 | 140.1M | $8.8M |
| 5 | BESS | Bimergen Energy | +56.72% | $4.78 | 8.2M | $24.9M |
| 6 | DEVS | DevvStream Corp | +50.83% | $0.69 | 35.5M | $7.7M |
| 7 | BBCP | Concrete Pumping | +42.86% | $11.40 | 344K | $525.6M |
| 8 | MASK | 3 E Network Tech | +34.63% | $4.86 | 10.2M | $4.2M |
| 9 | BCDA | BioCardia Inc | +28.40% | $1.18 | 43.8M | $11.7M |
| 10 | MRLN | Merlin Inc | +27.72% | $9.17 | 7.5M | $830.1M |

**Selected (7):** RMSG, BGMS, SMTK, DEVS, MASK, BCDA, MRLN  
**Skipped:** STI (price >$20), BESS (lower volume), BBCP (large cap, low volume)

## Orders Placed (All `extended_hours: true`, `type: "limit"`, `time_in_force: "day"`)

| Symbol | Qty | Limit | Status | Order ID | Client Order ID | Notional |
|--------|-----|-------|--------|----------|-----------------|----------|
| RMSG | 1700 | 3.13 | accepted | 5f971460-38ea-4394-b912-a3b66425359f | 5960c33e-3543-4a3d-a538-0956f0bdfc02 | $5,321 |
| BGMS | 1940 | 2.79 | accepted | b44186f6-2c4f-40a5-ae15-819d8aa84d05 | 5d8c2e56-82bc-4348-91aa-10352f2d29a1 | $5,413 |
| SMTK | 9150 | 0.60 | accepted | 12041d08-f674-4159-81ca-c22671d44b9c | 8f68bc7e-3858-4532-a26b-3fadcbca862e | $5,490 |
| DEVS | 7800 | 0.70 | accepted | eaad3b61-dd7f-4091-8a46-839b6375e8ca | 50c8eb09-15e7-4166-85ef-fd3d3fbe0a2e | $5,460 |
| MASK | 1100 | 4.87 | accepted | e7a53744-1fbc-4b5a-9a79-b8f424d9aa26 | 4c58af6c-31f7-442b-92d8-5758687fbe98 | $5,357 |
| BCDA | 4550 | 1.19 | accepted | fc7d93c9-6143-4d25-8722-b08bd675f1f6 | 1764f782-ffd6-4e0c-9def-87637736c466 | $5,415 |
| MRLN | 590 | 9.18 | pending_new | db249e6f-cc2d-4275-a6bf-e7917ecd18d6 | 669d59ad-bc96-43fa-a1b6-6ed58743fe46 | $5,416 |

**Total Potential Allocation:** ~$37,872 (35% portfolio, 7 new symbols)

## Failed Stop/Stop_Limit Attempts

All rejected with wash trade protection (buy limit exists, sell limit < buy limit):

| Symbol | Attempted Stop | Error |
|--------|----------------|-------|
| RMSG | stop 2.97 | `stop orders not eligible for extended hours` |
| BGMS | stop 2.65 | wash trade / opposite side limit exists |
| SMTK | stop 0.57 | wash trade / opposite side limit exists |
| DEVS | stop_limit 0.69/0.68 | sell limit (0.68) < buy limit (0.70) |
| MASK | stop_limit 4.63/4.62 | sell limit (4.62) < buy limit (4.87) |
| BCDA | stop_limit 1.13/1.13 | sell limit (1.13) < buy limit (1.19) |

## Next Actions (Market Open 9:30 AM ET)

1. Monitor fills via `mcp_alpaca_get_all_positions` or order status
2. For each fill: place stop loss at 5% below avg fill price using `type: "stop"` (regular hours, no `extended_hours`)
3. Scale-out plan: 50% at +5%, 30% at +10%, trail rest
4. Quick flip window: 3-min scalps if gap + volume confirms

## Penny Stock Circuit Breaker
- 0 penny losses so far
- Threshold: 2 penny losses → no more pennies today
- Pennies in play: RMSG, BGMS, SMTK, DEVS, BCDA (5 symbols)