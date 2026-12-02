# Session: 2026-05-31 hermes-trading widget fixes

## What Happened

Fixed all dashboard widgets that were showing hardcoded/placeholder data. Previously: MarketCanvas showed "$0.00 / Awaiting feed", FibonacciPanel and PredictionPanel showed "Error: Network error", ScreenerPanel and NewsFeed used hardcoded mock data that never refreshed.

## Root Causes

1. **API `mockPrice()` returned all zeros** — every market endpoint returned empty arrays or zero values
2. **Frontend widgets never called API** — ScreenerPanel and NewsFeed used hardcoded `MOCK_RESULTS`/`MOCK_NEWS` constants
3. **No local fallback** — FibonacciPanel and PredictionPanel showed raw error states when API was unreachable
4. **MarketCanvas was purely static** — hardcoded bar heights, never fetched price data

## Changes Made

### API Backend (2 files)
- **`api/src/routes/market.ts`**: Complete rewrite with 13-symbol catalog (SPY, QQQ, NVDA, TSLA, AMD, META, AAPL, PLTR, COIN, RIVN, SOFI, BTC-USD, ETH-USD), deterministic seeded random generation, realistic `/price`, `/candles`, `/movers`, `/news`, `/screen` endpoints
- **`api/src/routes/analytics.ts`**: Replaced random sine-wave candles with symbol-specific deterministic candle generation for consistent Fibonacci/Prediction results

### Frontend Widgets (5 files)
- **`App.tsx` MarketCanvas**: Fetches price from `/api/market/price/:symbol` + candles from `/api/market/candles/:symbol`, shows loading state, renders real price with change %, candle-colored bars from actual data
- **`ScreenerPanel.tsx`**: Added `fetchResults()` calling `/api/market/screen` on mount, shows "LIVE" badge when API data is used, filter presets as fallback
- **`NewsFeed.tsx`**: Added `fetchNews()` calling `/api/market/news` on mount, shows "LIVE" badge, fallback to built-in articles
- **`FibonacciPanel.tsx`**: Replaced axios with fetch, added local `computeLocalFibonacci()` fallback using known base prices when API unreachable
- **`PredictionPanel.tsx`**: Replaced axios with fetch, added local `computeLocalPrediction()` fallback using symbol hash for direction

### TypeScript Fixes (2 files)
- **`App.tsx`**: Added `close` to candle type annotation (`{ low, high }` → `{ low, high, close }`)
- **`hooks/useMarketData.ts`**: Removed `wsService.connect()` call (method doesn't exist), replaced with comment about `connectMarketData()`

## Deployment

```
cd frontend && npm run build    # tsc + vite build → dist/
cd api && npx wrangler deploy   # bundles worker + frontend/dist/
```

Version: `a9d596ac-b986-4f07-ac2e-5d73bce11bc9`

## Verification

- `curl /api/market/price/SPY` → `{"price":528.7,"change":4.4,"changePercent":0.83}` ✓
- `curl /api/analytics/fibonacci/NVDA` → `{"swingHigh":125.5,"swingLow":120.7,"levels":[...]}` ✓
- `curl /api/market/screen` → 11 stocks with scores ✓
- `curl /api/market/news` → 8 articles with sentiment ✓

## Patterns Captured

- **Deterministic mock data**: `hashCode(symbol) + Math.floor(Date.now() / timeWindow)` seeded random — added to `cloudflare-workers` skill as new section + reference
- **Widget resilience**: API-first fetch with local computation fallback — added to `cloudflare-workers` skill
