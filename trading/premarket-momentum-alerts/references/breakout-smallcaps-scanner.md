# Breakout Small-Caps Scanner

**Date:** 2026-06-23
**Purpose:** Alternative for when premarket-alert.py is silent (outside 4-10 AM ET window)

## Script Path
`breakout-smallcaps.py`

## When to Use It
- Outside premarket window (4-10 AM ET) when `premarket-alert.py` returns silent
- After-hours scanning for next-day gappers
- Any time you need a quick view of big momentum movers

## Parameters
```bash
python breakout-smallcaps.py --limit 12 --min-change 5 --max-price 20 --max-mcap 5000000000
```

| Arg | Default | Description |
|-----|---------|-------------|
| `--limit` | 12 | Max results per side (gainers + losers) |
| `--min-change` | 0 | Minimum % change filter |
| `--max-price` | 20 | Max stock price filter |
| `--max-mcap` | 5B | Max market cap filter |

## Sample Output (2026-06-23 10:34 AM ET)
```
📊 BREAKOUT SMALL-CAPS — 10:34 AM ET
   Filters: <$20, <$5B mcap | Data: TradingView

📈  GAINERS  (12)
--------------------------------------------------------------------------------
SYMBOL             CHG%    PRICE      CHG       MCAP  NAME
--------------------------------------------------------------------------------
NASDAQ:ATLN     168.53% $  1.18  $  0.74      $33.5M  ATLN
NASDAQ:FCUV     157.37% $  5.59  $  3.42       $1.1M  FCUV
NASDAQ:BOLD      73.21% $  2.42  $  1.02      $54.5M  BOLD
NASDAQ:HSCS      55.36% $  2.75  $  0.98       $8.8M  HSCS
NASDAQ:CIIT      51.08% $  0.74  $  0.25       $5.7M  CIIT
```

## Key Observation
Use this as a fallback scanner during regular market hours. The premarket-alert script is intentionally silent outside its time window — that's correct behavior, not a failure.

## Integration with Premarket Alerts Skill
- `premarket-alert.py`: Focuses on quality setups (score ≥50) during 4-10 AM ET
- `breakout-smallcaps.py`: General gapper scan, no time restriction
- Both use TradingView scanner API via `https://scanner.tradingview.com/america/scan`