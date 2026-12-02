# Low-Float Scanner Output Format

## Example Output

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

  2. NASDAQ:EPSM +72.3%  $2.05
     Float: 2.6M | MCap: $5.5M | Vol: 65.9M
     RelVol: 74.4x | Score: 100
     🚀🚀 MASSIVE MOVE (+72.3%) | 🔥 MICRO FLOAT | 🚀 MASSIVE VOL (74.4x)

  3. NASDAQ:ELPW +50.5%  $1.16
     Float: 1.4M | MCap: $1.6M | Vol: 126.9M
     RelVol: 96.9x | Score: 100
     🚀🚀 MASSIVE MOVE (+50.5%) | 🔥 MICRO FLOAT | 🚀 MASSIVE VOL (96.9x)

📊 TIER 2 — FLOAT 10M-20M (23 stocks)

  1. NASDAQ:RNAC +16.9%  $6.85
     Float: 12.8M | MCap: $201.3M | Vol: 3.5M
     RelVol: 18.3x | Score: 65
     ✅ LOW FLOAT | 🚀 MASSIVE VOL (18.3x) | 💰 STRONG MOVE (+16.9%)

📋 ENTRY CHECKLIST:
  ✓ Low float confirmed (<20M)
  ✓ Catalyst identified (news/buyback/offering)
  ✓ Volume spike 3x-5x+ average
  ✓ First/second green candle after spike
  ✓ Hard stop at -3.5%
  ✓ Target: 8-15%
  ✓ Scale: 50% at +8-10%, trail rest

⚠️ NO CHASING — NO OVERNIGHT — RISK FIRST
⚠️ DYOR — Not financial advice
```

## Scoring System

| Factor | Points | Criteria |
|--------|--------|----------|
| Price Movement | 50 max | +50% = 50pts, +30% = 40pts, +20% = 30pts, +10% = 20pts, +5% = 10pts |
| Float | 30 max | <3M = 30pts, <5M = 25pts, <10M = 20pts, <15M = 10pts, <20M = 5pts |
| Volume | 20 max | 10x+ = 20pts, 5x+ = 15pts, 3x+ = 10pts |

## Tier Classification

| Tier | Float | Score | Priority |
|------|-------|-------|----------|
| Tier 1 | <10M | 70+ | Highest — quality setups |
| Tier 2 | 10-20M | 50+ | Good — solid setups |
| Below | >20M | <50 | Skip — not low-float |

## Key Metrics Explained

| Metric | Description | Target |
|--------|-------------|--------|
| Float | Shares available for trading | <10M preferred |
| RelVol | Current volume vs 10-day average | 3x+ minimum |
| MCap | Market capitalization | <$500M |
| Score | Combined quality score | 50+ for alerts |

## Scanner Script

```bash
# Run the scanner
python low-float-scanner.py

# Output includes:
# - Tiered results (Tier 1: <10M, Tier 2: 10-20M)
# - Score-based ranking
# - Entry checklist
# - Risk management rules
```

## Cron Schedule

| Job | Schedule | Window |
|-----|----------|--------|
| low-float-scanner-premarket | Every 3 min | 4AM-8AM CT |
| low-float-scanner-market | Every 5 min | 9AM-8PM CT |
| premarket-alert | Every 3 min | 4AM-10AM ET (quality only) |
