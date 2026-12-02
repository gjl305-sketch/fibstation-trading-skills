# Alpaca-based Fast Crypto Scanner Scoring

## Implementation Details (2026-06-22)

The current `fast-crypto-scanner.py` uses Alpaca Market Data API v1beta3 for 20 major crypto pairs.

**Scoring Formula (0-100 points):**

```python
# From fast-crypto-scanner.py lines 58-132
# 1h momentum (max 40)
if abs(pct_1h) >= 5: score += 40
elif abs(pct_1h) >= 3: score += 30
# ... etc

# 4h confluence (max 20)
if abs_1h >= 1 and abs_4h >= 2 and same_direction: score += 20

# 24h context (max 15)
if pct_24h >= 10: score += 15
# ... etc

# Volume surge (max 20)  
if vol_ratio >= 3.0: score += 20
elif vol_ratio >= 2.0: score += 14
# ... etc

# Positive momentum bonus (max 5)
if pct_1h > 0: score += 5
```

## Score Thresholds

| Range | Meaning |
|-------|---------|
| 0-15 | Quiet — no momentum |
| 15-30 | Warm — watch but don't chase |
| 30-50 | Moderate — consider if aligned |
| 50+ | Hot — immediate alert needed |

## Delivery Rules

Based on scanner output:
- **Hot signals (score ≥50)**: Generate voice via `text_to_speech`, send text + voice to Telegram
- **No hot signals**: Text-only to Telegram (no voice alert)

## Example Output (2026-06-22 Run)

```json
{
  "timestamp": "2026-06-22 21:25 UTC",
  "total_scanned": 20,
  "hot_count": 0,
  "warm_count": 0
}
```

Market was quiet — most assets showing minor negative hourly movement with low volume surge ratios.