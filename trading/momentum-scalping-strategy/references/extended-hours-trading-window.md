# Extended Hours Trading Window

## Key Times (ET)
- **Premarket**: 4:00 AM - 9:30 AM
- **Regular Hours**: 9:30 AM - 4:00 PM
- **Extended Hours**: 4:00 PM - 8:00 PM
- **Overnight**: 8:00 PM - 4:00 AM

## Extended Hours Characteristics
- Lower volume, wider spreads
- Price moves can be explosive (MSW +113% AH)
- Fewer participants, more volatile
- Good for catching after-hours catalyst plays
- Risky for new entries — often chasing

## Best Practices
1. **Scanner runs every 3 min** during extended hours
2. **Voice alerts** on quality setups (score 50+)
3. **Watch for fading** — stocks that spike AH often fade at open
4. **Don't chase** — if it already moved 100%+, the move is spent
5. **Focus on premarket** — that's where the real scalps are

## Example: MSW (2026-06-09)
- Close: $1.50
- AH High: $2.82 (+113%)
- Float: 4.5M
- Volume: 23.9M (28.5x average)
- Entry at $2.82 is chasing — better entry was during premarket

## Scanner Coverage
- `low-float-scanner-market`: Every 5 min, 9AM-8PM CT
- `market-gapper-breakout-scanner`: Every 3 min, 10AM-8PM CT
- `fast-quiet-scanner`: Every 10 min, 10AM-7PM CT
