# Autonomous Crypto 15-Minute Cycle — 2026-06-09

## Cycle context

The autonomous crypto trading bot cycle used the loaded trading skills and existing cron infrastructure instead of building new infrastructure. Existing crypto jobs were already present: `fast-crypto-scanner`, `crypto-movers-24-7`, `crypto-trading-bot-scanner`, `crypto-stop-monitor-1min`, and `autonomous-crypto-tradebot-agent`.

## CoinGecko top movers checked

Cached CoinGecko scan showed the top movers by absolute 1h change:

| Rank | Symbol | 1h change | 24h volume | Price | Alpaca result |
|---:|---|---:|---:|---:|---|
| 1 | ESPORTS | +15.80% | $17.0M | 0.093376 | Alpaca `ESPORTSUSD` 404 |
| 2 | BSB | -15.29% | $36.8M | 0.284083 | Alpaca `BSBUSD` 404 |
| 3 | JCT | +7.10% | $12.6M | 0.00675381 | Alpaca `JCTUSD` 404 |
| 4 | OPN | +7.00% | $39.3M | 0.093502 | Alpaca `OPNUSD` 404 |
| 5 | JOTCHUA | +4.39% | $13.8M | 0.0044338 | Alpaca `JOTCHUAUSD` 404 |

Action: no new entries. All five failed Alpaca availability before MACD/bars validation, so they were not tradeable.

## Account and position snapshot

- Equity: `$106,773.33`
- Cash: `$69,226.66`
- Buying power: `$313,035.60`

Crypto positions checked with 1h Alpaca bars and quotes:

| Pair | P&L | 3×ATR stop | Stop hit? | MACD bullish? | Hist rising? | Scale-out ladders |
|---|---:|---:|---|---|---|---|
| AAVE/USD | -3.79% | 59.42099 | No | No | Yes | 50%/30% queued |
| ADA/USD | +1.81% | 0.157654 | No | No | Yes | None needed yet |
| AVAX/USD | -1.79% | 6.472978 | No | No | Yes | 50%/30% queued |
| DOGE/USD | +0.82% | 0.081112 | No | No | Yes | 50%/30% queued |
| DOT/USD | -2.19% | 0.93682 | No | No | Yes | 50%/30% queued |
| ETH/USD | ~0% | 1512.988857 | No | No | Yes | Negligible qty |
| LINK/USD | +4.82% | 7.225719 | No | No | Yes | Just below +5% |
| PEPE/USD | -2.17% | 0.000003 | No | No | Yes | 50%/30% queued |
| XRP/USD | -2.49% | 1.129208 | No | No | Yes | 50%/30% queued |

No position hit its 3×ATR stop and no meaningful scale-out target was reached.

## Open-order action

An open `BTC/USD` buy limit was audited:

- Order: buy `0.05122527` BTC/USD limit `63407.56`
- Quote mid: `63055.19`
- Spread: `0.1171%`
- MACD: bearish (`macd -58.987416 < signal -27.788616`)
- Histogram: rising, but still negative
- 1h volume ratio: `0.16x`

Decision: canceled the BTC buy order because it violated the strict entry rules (MACD not bullish and volume below `1.5x`). Cancellation returned HTTP 204 and was verified by listing open crypto orders afterward.

## CoinGecko cache lesson

A direct raw CoinGecko request returned HTTP 429 because the request URL differed from the URL already cached by `coingecko_cache.py`. The cache key is based on the exact URL, so small URL differences such as `sparkline=false` vs `sparkline=true` do not share cache entries.

Reusable pattern:

1. Prefer existing scanner output (`fast-crypto-scanner.py --min-change 3`) or the latest `logs/cg_*.json` cache.
2. If direct CoinGecko returns 429, do not retry blindly.
3. Reuse the scanner's cached result and continue with Alpaca asset checks.
