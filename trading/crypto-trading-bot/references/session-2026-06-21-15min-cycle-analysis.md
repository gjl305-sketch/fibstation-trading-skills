# Session 2026-06-21 15-Minute Cycle Analysis

**Timestamp:** 2026-06-21T21:17:00-05:00 (cron run)

## Cycle Summary

| Component | Status |
|-----------|--------|
| crypto-stop-monitor-1min cron | ✅ ACTIVE (last run: 20:18:12 ok) |
| Positions retrieved | ✅ 4 positions (3 crypto, 1 equity) |
| Open orders | ✅ 39 orders |
| 1h bars fetched | ✅ Individual queries (BTC/USD, AAVE/USD, DOT/USD, XRP/USD) |
| MACD computed | ✅ MACD(6,13,5) for all crypto |
| Scale-out validation | ⚠️ **FAILED** - DOT orders sum to 100% not 80% |
| CoinGecko scan | ✅ No significant candidates |
| Equity stops | ⚠️ **BLOCKED** - ALOT stop in pending_cancel state |

## Crypto Positions & MACD Analysis

| Symbol | Qty | Price | Entry | P&L | MACD | Signal | Hist | Vol Ratio | Scale-Out Status |
|--------|-----|-------|-------|-----|------|--------|------|-----------|------------------|
| AAVEUSD | 27.1955 | $75.72 | $78.26 | -3.25% | 0.256 | 0.045 | rising | HIGH | ✅ 80.0% OK |
| DOTUSD | 422.61 | $0.9607 | $0.9761 | -1.58% | -0.001 | -0.003 | stable | NORMAL | ❌ **100% BUG** |
| XRPUSD | 0.3528 | $1.141 | $1.197 | -4.71% | -0.001 | -0.002 | stable | LOW | ✅ 79.9% OK |

## Scale-Out Bug Details

### DOT/USD Orders
- `scaleout-dot-30pct`: qty=158.48 (expected ~126.78)
- `scaleout-dot-50pct`: qty=264.13 (expected ~211.30)
- **Sum = 422.61 = 100% of position** instead of 80%

**Root cause:** Same pattern as XRP bug (session 2026-06-17) - incorrect quantity calculation. The 30% order should be ~126.78 but holds 158.48 (~60% of position).

**Fix required:** Cancel both orders, place 50% first (211.30), then 30% second (126.78).

## Equity Position Alert

**ALOT:** Position 5224 shares @ $28.57 (+0.74% P&L)
- Stop order `e0a6b83c-6292-4f9a-8651-5c6aad453e25` in `pending_cancel` state
- Position blocked for new stop placement
- Cancellation initiated but stuck - requires 24+ hours or manual intervention

## Market Conditions

- CoinGecko top 50: No coins >5% 1h change
- All major pairs (BTC, ETH, SOL, XRP, DOT) showing flat/negative momentum
- Volume ratios all < 2.0x (low activity)

## Tool Used

- `mcp_alpaca_get_crypto_bars` with `timeframe='1Hour'` (individual symbol queries)
- `curl` to Paper API REST for positions/orders (MCP tools for real-time data, REST for control)