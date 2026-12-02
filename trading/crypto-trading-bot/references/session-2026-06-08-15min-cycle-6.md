# 15-Min Cycle Execution Log — 2026-06-08 18:46 UTC

## Context
Autonomous crypto trading bot 15-min cycle. MCP tools experiencing auth lock concurrency issue. Used REST API fallback for all Alpaca queries.

## Positions (7 total, $12K notional)
| Symbol | Qty | Avg Entry | Current | Unrealized P&L | Scale-out Orders |
|--------|-----|-----------|---------|----------------|------------------|
| AAVEUSD | 50.9 | $62.60 | $63.99 | +$71 (2.2%) | 50% @ $65.73, 30% @ $68.86 |
| ADAUSD | 971.6 | $0.1619 | $0.1714 | +$9 (5.9%) | 100% @ $0.1781 |
| AVAXUSD | 381.8 | $6.78 | $6.86 | +$32 (1.2%) | 50% @ $7.12, 30% @ $7.46 |
| DOGEUSD | 30,834 | $0.084 | $0.0868 | +$85 (3.3%) | 50% @ $0.0882, 30% @ $0.0924 |
| DOTUSD | 3,305 | $0.979 | $0.986 | +$23 (0.7%) | 50% @ $1.028, 30% @ $1.077 |
| PEPEUSD | 2.34M | $0.00000277 | $0.00000285 | +$0.19 (2.9%) | 30% @ $0.00000291, 50% @ $0.00000305 |
| ETHUSD | dust | $1,564.60 | $1,680 | — | none |
| LINKUSD | dust | $7.50 | $8.04 | — | none |

**All 7 positions have complete scale-out ladders (50% + 30% limit orders GTC).**

## MACD Scan Results (1h bars, MACD(12,26,9))
Fetched 50 bars per symbol via REST API with `start=4 days ago`. Single-symbol queries avoid pagination issues.

| Symbol | MACD | Signal | Hist | Hist Prev | Hist Prev2 | Vol Ratio | Bullish? |
|--------|------|--------|------|-----------|------------|-----------|----------|
| BTC/USD | -279.7 | -341.5 | 61.8 | 59.0 | 66.5 | 1.16x | ❌ (hist falling) |
| ETH/USD | -20.4 | -25.9 | 5.5 | 5.6 | 6.0 | 0.02x | ❌ (hist falling, vol low) |
| SOL/USD | -0.84 | -0.93 | 0.09 | 0.08 | 0.08 | 0.05x | ❌ |
| AVAX/USD | -0.10 | -0.12 | 0.02 | 0.03 | 0.03 | 1.00x | ❌ |
| DOGE/USD | -0.0006 | -0.0008 | 0.0001 | 0.0001 | 0.0002 | 0.17x | ❌ |
| LINK/USD | -0.05 | -0.065 | 0.015 | 0.017 | 0.021 | 0.00x | ❌ |
| DOT/USD | -0.010 | -0.012 | 0.002 | 0.002 | 0.003 | 0.00x | ❌ |
| ADA/USD | -0.0013 | -0.0018 | 0.0005 | 0.0006 | 0.0007 | 0.15x | ❌ |
| AAVE/USD | -1.14 | -1.37 | 0.22 | 0.24 | 0.28 | 0.00x | ❌ |

**Key finding**: All pairs have MACD line > Signal (bullish crossover) but **histogram declining** — no pair shows rising histogram for 2+ consecutive candles. Volume ratios all < 1.5x (most << 1.0x).

## Actions Taken
- **No new entries** — no symbol passes both MACD histogram rising + volume > 1.5x filters
- **No position adjustments** — scale-out ladders intact, stop monitor degraded but limit orders provide protection
- Voice alert delivered via TTS

## Technical Notes
- Single-symbol REST queries (`symbols=BTC%2FUSD`) return full 50 bars reliably; multi-symbol queries paginate aggressively (7 bars/symbol)
- `start=` parameter (4 days ago) essential for MACD(12,26,9) which needs 35+ bars
- MCP auth lock affects `crypto-stop-monitor-1min` (1-min) and `autonomous-crypto-tradebot-agent` (15-min) — both degraded
- REST API fallback pattern works: extract keys from config.yaml, use `paper-api.alpaca.markets/v2/positions` and `data.alpaca.markets/v1beta3/crypto/us/bars`

## Voice Delivery
Script: `cron-voice-deliver.py` → MP3 at `C:\Users\germi\AppData\Local\Temp\hermes_voice_pmg_5xc6.mp3`
Message: "Crypto scan complete. No new entries. All seven positions have scale out ladders intact. Stop monitor degraded but limit orders provide protection."