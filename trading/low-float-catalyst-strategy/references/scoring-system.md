# Low-Float Scanner Scoring System

## Overview
The low-float scanner scores stocks based on three factors, with PRICE MOVEMENT as the primary indicator.

## Score Weights (Total: 100 pts max)

### Price Movement (PRIMARY - 50 pts max)
- +50% or more: 50 pts (🚀🚀 MASSIVE MOVE)
- +30-49%: 40 pts (🚀 HUGE MOVE)
- +20-29%: 30 pts (💰 STRONG MOVE)
- +10-19%: 20 pts (📈 GOOD MOVE)
- +5-9%: 10 pts (📊 MOVING)

### Float (SECONDARY - 30 pts max)
- Under 3M: 30 pts (🔥 MICRO FLOAT)
- 3-5M: 25 pts (🔥 ULTRA LOW FLOAT)
- 5-10M: 20 pts (⭐ PREFERRED FLOAT)
- 10-15M: 10 pts (✅ LOW FLOAT)
- 15-20M: 5 pts (📊 UNDER 20M FLOAT)

### Volume Confirmation (TERTIARY - 20 pts max)
- 10x+ average: 20 pts (🚀 MASSIVE VOL)
- 5-10x: 15 pts (🔥 HIGH VOL)
- 3-5x: 10 pts (📈 ELEVATED VOL)

## Key Principle
**PRICE MOVEMENT IS THE PRIMARY INDICATOR** — everything else is confirmation.

The user corrected this explicitly: "main targets is always price movement." Don't lead with float/volume filters, lead with "is it moving?"

## Output Format
```
🎯 LOW-FLOAT CATALYST SCANNER
🌙 EXTENDED HOURS — 07:10 PM ET
⏰ Tuesday, June 09

📊 PRICE MOVEMENT > Everything Else
Strategy: Low Float + Volume Spike + Price Action
Target: 8-15% | Stop: -3.5% | Scale: 50% at +8-10%

🔥 TIER 1 — FLOAT UNDER 10M (68 stocks)

  1. NASDAQ:INHD +3661.0%  $39.49
     Float: 2.5M | MCap: $99.5M | Vol: 278.9M
     RelVol: 3040.3x | Score: 100
     🚀🚀 MASSIVE MOVE (+3661.0%) | 🔥 MICRO FLOAT | 🚀 MASSIVE VOL (3040.3x)
```

## Session Notes
- Extended hours goes until 8 PM ET, not 4 PM
- Scanner runs every 3 min premarket, every 5 min market hours
- The edge is in EARLY entries (premarket), not chasing after-hours spikes
