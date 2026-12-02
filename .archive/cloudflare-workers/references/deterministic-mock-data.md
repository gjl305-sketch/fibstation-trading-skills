# Deterministic Mock Data for Trading Dashboard APIs

Full implementation template from the hermes-trading project. Use when building trading dashboards before real data sources are connected.

## Symbol Catalog

```typescript
interface SymbolProfile {
  basePrice: number;
  dayRange: [number, number];
  avgVolume: number;
  marketCap: number;
  sector: string;
}

const SYMBOLS: Record<string, SymbolProfile> = {
  SPY:   { basePrice: 532.80, dayRange: [528.10, 535.40], avgVolume: 52_000_000, marketCap: 0, sector: 'ETF' },
  QQQ:   { basePrice: 458.20, dayRange: [454.60, 461.90], avgVolume: 42_000_000, marketCap: 0, sector: 'ETF' },
  NVDA:  { basePrice: 118.42, dayRange: [114.80, 120.50], avgVolume: 280_000_000, marketCap: 2_910e9, sector: 'Technology' },
  TSLA:  { basePrice: 248.50, dayRange: [241.20, 253.80], avgVolume: 98_000_000, marketCap: 790e9, sector: 'Automotive' },
  AMD:   { basePrice: 164.30, dayRange: [159.90, 167.20], avgVolume: 65_000_000, marketCap: 265e9, sector: 'Technology' },
  META:  { basePrice: 505.75, dayRange: [498.30, 510.60], avgVolume: 18_000_000, marketCap: 1_280e9, sector: 'Technology' },
  AAPL:  { basePrice: 192.35, dayRange: [189.80, 194.10], avgVolume: 55_000_000, marketCap: 2_960e9, sector: 'Technology' },
  PLTR:  { basePrice: 24.85, dayRange: [23.60, 25.50], avgVolume: 120_000_000, marketCap: 55e9, sector: 'Technology' },
  COIN:  { basePrice: 225.60, dayRange: [218.40, 230.80], avgVolume: 15_000_000, marketCap: 54e9, sector: 'Finance' },
  'BTC-USD': { basePrice: 104_280, dayRange: [102_500, 105_800], avgVolume: 0, marketCap: 0, sector: 'Crypto' },
  'ETH-USD': { basePrice: 2_540, dayRange: [2_480, 2_590], avgVolume: 0, marketCap: 0, sector: 'Crypto' },
};
```

## Candle Generation

```typescript
function generateCandles(symbol: string, profile: SymbolProfile, count: number) {
  const rand = seededRandom(hashCode(symbol));
  const candles = [];
  let price = profile.basePrice * (0.93 + rand() * 0.07);

  for (let i = 0; i < count; i++) {
    const time = Math.floor(Date.now() / 1000) - (count - i) * 900;
    const volatility = profile.basePrice * 0.008;
    const open = price;
    const change = (rand() - 0.48) * volatility * 2;
    const close = open + change;
    const high = Math.max(open, close) + rand() * volatility;
    const low = Math.min(open, close) - rand() * volatility;
    const volume = Math.floor(profile.avgVolume * (0.3 + rand() * 1.4) / 78);
    candles.push({ time, open, high, low, close, volume });
    price = close;
  }
  return candles;
}
```

## Key Design Decisions

- **Time bucketing:** Price changes every 30s, screener every 2min, candles are static per symbol
- **Bullish bias:** `(rand() - 0.48)` makes default direction slightly up (realistic for dashboards)
- **Candle drift:** Starting price at `basePrice * 0.93-1.00` makes Fibonacci levels unique per symbol
- **Volume scaling:** `avgVolume / 78` converts daily to 15-min candle volume

## Pitfalls

- `Math.random()` instead of seeded random → inconsistent Fibonacci vs Prediction results
- No `Date.now() / timeWindow` multiplier → prices never change
- Time window <10s → visible flickering that looks like a bug
