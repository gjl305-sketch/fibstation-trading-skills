# Scanner Adjunct Tools (2026-06-27)

Two new scanner tools augment the primary momentum scalping pipeline: gap-direction
classification and intraday pattern detection. Neither replaces ross-scalper.py — they
complement it by providing additional signal layers.

## 1. Gap Direction Filter (`gap-scanner.py`)

### What it does
Scans TradingView's biggest gap % movers and classifies each as bullish or bearish
based on gap direction. Lets the scanner narrow its view to only bullish gaps during
pre-market or only bearish during late-session fade plays.

### Usage
```bash
# All gaps (default, same as before)
python gap-scanner.py --top 15

# Bullish gaps only (gap >= 3%)
python gap-scanner.py --direction bullish

# Bearish gaps only (gap <= -3%)
python gap-scanner.py --direction bearish
```

### How it works
- `classify_gap(gap_pct)` → `("bullish", "⬆️")` if gap ≥ 3%, `("bearish", "⬇️")` if ≤ -3%
- `shared_scoring(gap_pct=..., rel_volume=..., ...)` → score 0-100 + quality (HIGH/MEDIUM/LOW)
- Filtering is step 2 (after parsing), not in the API payload — TradingView always
  returns all gaps, and the script filters server-side

### Display enhancement
Added quality tag to output:
```
🟢 1. XYZ ⬆️ (bullish)
   Price: $15.20 | Gap: +35.0% | Chg: +32.10%
   Vol: 2.5M | RelVol: 8.5x | MCap: $1.2B
   Score: 100/100 — HIGH
```

### Cron jobs updated
All existing gap-scanner cron jobs (`gap-scanner-premarket`, `gap-scanner-market`,
`gap-scanner-sunday`) automatically benefit — they pick up the new code since the
script path didn't change.

### Verification
```bash
python gap-scanner.py --direction bullish --top 5
# Returns only bullish-gap stocks with gap >= 3%
# Empty? Market closed (Saturday) → "[SILENT]" is correct
```

## 2. Intraday Pattern Scanner (`intraday-scanner.py`)

### What it does
Scans stocks for 4 momentum patterns using intraday price/volume heuristics. No
external TA libraries — all stdlib.

### 4 Pattern Detectors

| Detector | Triggers | Emoji |
|----------|----------|-------|
| `bull_flag` | change ≥ 3%, rel vol 1.5-8x, price ≥ $1 | 🚩 |
| `volume_breakout` | change ≥ 3%, rel vol ≥ 3x, volume ≥ 100K | 💥 |
| `momentum_runner` | change ≥ 5%, rel vol ≥ 2x | 🏃 |
| `v_reversal` | change ≥ 4%, rel vol ≥ 4x | 🔀 |

### Usage
```bash
# Default scan (top 20 candidates)
python intraday-scanner.py

# Adjust filters
python intraday-scanner.py --top 30 --min-price 2.0 --min-volume 500000
```

### Cron job: `intraday-pattern-scan`
| Setting | Value |
|---------|-------|
| Schedule | `*/10 9-16 * * 1-5` (every 10 min, market hours) |
| Script | `intraday-scanner.py` |
| Deliver | Telegram (no_agent) |
| Next run | Mon Jun 29 @ 9:00 AM ET |

### Output format
```
🔍 INTRADAY PATTERN SCANNER
⏰ 10:30 AM ET | 5 patterns found
━━━━━━━━━━━━━━━━━━━━━

🟢 1. XYZ
   $15.20  +5.30%  |  Vol: 2.5M (5.5x)
   🚩 Bull Flag | 🏃 Momentum Runner  |  Score: 85/100

━━━━━━━━━━━━━━━━━━━━━
📊 🚩 Flags: 3 | 🏃 Runners: 2 | 💥 Breakouts: 1
```

## 3. Shared Scoring Function (`scanner_utils.shared_scoring()`)

### What it does
Centralized trade candidate scoring used by both gap-scanner and intraday-scanner.
Eliminates duplicate scoring logic across scanner scripts.

### Scoring breakdown

| Component | Max pts | How it's calculated |
|-----------|---------|---------------------|
| Price movement | 50 | min(abs(gap %) × 2, 50) — 25% gap maxes out |
| Float | 30 | <10M=30, <50M=20, <200M=10, >200M=0 |
| Volume | 20 | min(rel_vol × 4, 20) — 5x vol maxes out |
| Dollar vol (bonus) | +10 | ≥$5M=+10, ≥$1M=+5 |

### Return value
```python
{
    "score": 85,          # 0-100
    "quality": "HIGH",    # ≥60=HIGH, ≥35=MEDIUM, else LOW
    "direction": "bullish", # or "bearish"
    "breakdown": {
        "price_movement": 50.0,
        "float": 30,
        "volume": 20.0,
        "dollar_vol_bonus": 5
    }
}
```

### Location
`C:\\Users\\germi\\AppData\\Local\\hermes\\scripts\\scanner_utils.py` — function `shared_scoring()`

### None-input guardrail (2026-06-29)
TradingView sometimes returns `None` for `relative_volume_10d_calc` on stocks with sparse history. This crashes `shared_scoring()` with `TypeError: unsupported operand type(s) for *: 'NoneType' and 'int'` at line 275 (`rel_volume * 4`).

**Fix applied in both callers and function boundary:**
- Caller fix (`market-movers-scanner.py`): `relvol = vals[5] if len(vals) > 5 and vals[5] is not None else 0`
- Function-level fallback (preferred for all future callers): add `rel_volume = rel_volume or 0` at the top of `shared_scoring()` before the multiplication

When writing new scanners that call `shared_scoring()`, always sanitize inputs at the caller level or ensure the function itself guards against None.

### Verified examples
| Input | Score | Quality |
|-------|-------|---------|
| 35% gap, 8x vol, 5M float, $10M dv | 100 | HIGH |
| -5% gap, 1.5x vol, 200M float | 40 | MED |
| 0% gap, 1x vol | 15 | LOW |