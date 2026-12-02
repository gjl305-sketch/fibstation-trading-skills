# Session 2026-06-23 Cron Run — Script Resolution

## What Happened
Cron job referenced `fast-crypto-scanner.py` but file did not exist. Agent resolved to `crypto-momentum-scanner.py` as the actual scanner.

## Results (Alpaca Pairs: 23)

**No hot signals found (score < 50)**

| Symbol | Score | 24h Change | 1h Change | Price | Volume |
|--------|-------|------------|-----------|-------|--------|
| AVAX | 37 | +4.3% | +1.1% | $6.48 | $273M |
| OP | 34 | +0.1% | +1.1% | $0.1002 | $41M |
| FIL | 32 | +1.2% | +0.1% | $0.7933 | $88M |

**Top losers:** AAVE (41), NEAR (40), SUI (36) — declining but below hot threshold.

## Key Learning: Script Name Resolution
When `fast-crypto-scanner.py` is absent, use `crypto-momentum-scanner.py`:
- Compatible scoring formula (threshold 50)
- Same Alpaca-tradeable pairs filter
- Outputs `__JSON__:`` for downstream parsing
- Runs without hermes_tools dependency (uses urllib)

## Scoring Formula (crypto-momentum-scanner.py)
```python
chg24 = coin.get("price_change_percentage_24h") or 0
chg1h = coin.get("price_change_percentage_1h_in_currency") or 0
vol_ratio = vol / mcap

price_score = min(abs(chg24) / 15 * 50, 50)
vol_score = min(vol_ratio / 0.15 * 30, 30)  
m1h_score = min(abs(chg1h) / 5 * 15, 15)
total = price_score + vol_score + m1h_score
```

**Hot threshold:** 50 points

## No Telegram Delivery
Telegram credentials not configured (`HERMES_TELEGRAM_TOKEN` and `HERMES_TELEGRAM_CHAT_ID` missing). Text-only report delivered via cron auto-delivery instead.