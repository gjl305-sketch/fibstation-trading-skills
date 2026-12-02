# Options Scanner Output Format (v3)

## Example Output (NUVL)

```
🎯 OPTIONS MOMENTUM SCANNER v3
⏰ 09:05 PM ET — Tuesday

📊 Strategy: Call Buying on Strong Momentum
🎯 Target: +60% to +120% on options
🛑 Stop: -25% to -30% on options
📅 DTE: 45-60 days | Delta: 0.45-0.65
🔢 Greeks: Black-Scholes calculated

======================================================================

🔥 #1 NUVL — Nuvalent, Inc. Class A
======================================================================
  Stock: $123 (+39.3%)
  Float: 52.2M | MCap: 9736.5M
  Volume: 51.7M | RelVol: 43.2x
  ATR: $6.80

  📋 OPTION #1: CALL $125
  ──────────────────────────────────────────────────
  Contract: C $125 | Exp: 2026-07-18
  DTE: 45 days | Status: OTM by 1.4% ($1.75)

  💰 PREMIUM:
    Bid: $8.62 | Ask: $9.52
    Mid: $9.07 | Last: $9.07
    Spread: 9.9%

  📊 GREEKS BREAKDOWN:
    Δ Delta:  +0.5223  → Moderate directional exposure
    Γ Gamma:  +0.0167  → Moderate (delta changes fast)
    Θ Theta:  -0.1133  → Daily time decay cost: $0.1133
    ν Vega:   +0.1724  → IV expansion benefit

  📈 VOLATILITY & LIQUIDITY:
    IV: 55.2% ⚠️ MODERATE
    Open Interest: 2,141 ✅
    Daily Volume: 570 ✅

  🎯 ENTRY PLAN:
    Entry: $9.07
    Position: 2 contracts = $18.14
    Max Loss (30%): $5.44

  🎯 EXIT TARGETS:
    T1: $14.51 (+60%) → sell 1 contract
    T2: $18.14 (+100%) → trail stop
    T3: $19.95 (+120%) → exit remainder
    Stop: $6.80 (-25%)

──────────────────────────────────────────────────────────────────────
```

## Key Fields Explained

| Field | Description | Target |
|-------|-------------|--------|
| DTE | Days to expiration | 45-60 |
| Status | ITM/OTM distance | Slightly OTM preferred |
| Bid/Ask | Market quotes | Check spread < 10% |
| Delta | Directional exposure | 0.45-0.65 |
| Gamma | Delta sensitivity | Higher = more explosive |
| Theta | Time decay per day | Negative, manage with profits |
| Vega | IV sensitivity | Higher = benefit from IV expansion |
| IV | Implied Volatility | 80%+ preferred |
| OI | Open Interest | 500+ minimum |
| Volume | Daily contract volume | 200+ minimum |

## Greeks Interpretation

| Greek | Value | Meaning |
|-------|-------|---------|
| Delta | +0.55 | Option moves $0.55 per $1 stock move |
| Gamma | +0.02 | Delta increases 0.02 per $1 stock move |
| Theta | -$0.11 | Option loses $0.11 per day (time decay) |
| Vega | +0.17 | Option gains $0.17 per 1% IV increase |

## Scanner Script

```bash
# Run the scanner (requires scipy)
C:/Users/germi/.venv/Scripts/python.exe options-momentum-scanner-v3.py

# Output includes:
# - Stock momentum data (from TradingView)
# - Float analysis (50M-300M filter)
# - Options chain with calculated Greeks
# - Entry/exit plans with exact prices
# - Liquidity metrics (OI, Volume)
```

## Cron Schedule

Every 5 minutes, 9AM-4PM ET, Monday-Friday.

Voice alerts trigger on quality setups (score 50+).
