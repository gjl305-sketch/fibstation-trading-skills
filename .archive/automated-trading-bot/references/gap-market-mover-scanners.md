# Gap Scanner & Market Movers Scanner (Added 2026-06-24)

## gap-scanner.py

**Purpose:** Find stocks with biggest gap % from previous close. Uses TradingView screener API sorted by `gap` DESC.

**Location:** `C:/Users/germi/AppData/Local/hermes/scripts/gap-scanner.py`

**Usage:**
```bash
python gap-scanner.py [--top 15] [--min-gap 3] [--min-volume 100000]
```

**Default config:**
- `top`: 15 (number of results)
- `min_gap`: 3.0% (minimum gap from prev close)
- `min_volume`: 100,000
- `price_min`: $0.50
- `price_max`: $200

**Output format:**
```
🔷 GAP SCANNER — 📈 MARKET HOURS
⏰ 3:16 PM ET | Top 15 by Gap %
━━━━━━━━━━━━━━━━━━━━━

⭐ 1. PLSM  $8.76 | Gap: +206.4% | Chg: +156.74%
   Vol: 55.2M | RelVol: 8013.3x | MCap: $22.0M

...
━━━━━━━━━━━━━━━━━━━━━
💡 Top 5 by gap% with volume >100K
```

**Silent when empty:** Prints `[SILENT]` when no stocks meet criteria — zero delivery cost.

## market-movers-scanner.py

**Purpose:** Dual-view scanner showing top % gainers AND most active by volume in one report. TradingView-based, no external API keys needed.

**Location:** `C:/Users/germi/AppData/Local/hermes/scripts/market-movers-scanner.py`

**Usage:**
```bash
python market-movers-scanner.py [--top 10]
```

**Output format:**
```
📈 MARKET MOVERS — 3:16 PM ET
━━━━━━━━━━━━━━━━━━━━━

🔺 TOP 5 GAINERS
  ⭐ 1. PLSM  $8.54  |  +150.42%  |  Vol: 55.2M (8018.9x)  |  $22.0M
  ...

🔶 MOST ACTIVE BY VOLUME
  1. WEN  $8.02  |  +28.22%  |  Vol: 185.5M (23.1x)
  ...
```

## options-momentum-scanner-v4.py

**Purpose:** Aggressive call buying scanner on momentum stocks. Finds biggest % gainers and generates Black-Scholes Greeks for ATM/slightly OTM call options. Scipy-free math (Abramowitz & Stegun norm CDF approximation).

**Location:** `C:/Users/germi/AppData/Local/hermes/scripts/options-momentum-scanner-v4.py`

**Usage:**
```bash
python options-momentum-scanner-v4.py [--json]
```

**Strategy config:**
- Stock filter: $3-$200 price, 7%+ gain, 300K+ vol, <$10B mcap, 5M-500M float
- Options: 30-90 DTE, 0.40-0.70 delta, 60%+ IV min
- Targets: +100% (sell 1), +150% (sell 1), +200% (trail rest)
- Stop: -25% hard

**Output format:**
```
🎯 OPTIONS MOMENTUM SCANNER — v4 Aggressive
⏰ 03:16 PM ET — Wednesday

📊 Strategy: Calls on BIGGEST GAINERS with momentum
🎯 Target: +100% to +200% on options

🔥 #1 NVCT — Nuvectis Pharma, Inc.
  Price: $23.48 (+33.8%)
  Float: 15.3M | MCap: 622.8M
  Volume: 1.0M | RelVol: 6.0x

  📋 #1: CALL $24.00 — DTE 30d (OTM by 2.2%)
    Mid: $1.82 | IV: 75%
    Δ 0.510 | Γ 0.0790 | θ -0.0349 | ν 0.027
    OI: 1,058 | Vol: 212
    Score: 75/100

    🎯 Entry: $1.82 (2-5 contracts)
    T1 (+100%): $3.64 → sell 1
    T2 (+150%): $4.55 → sell 1
    T3 (+200%): $5.46 → trail rest
    🛑 Stop (-25%): $1.37
```

## Cron Jobs (6 new/updated)

| Job | Schedule | Script | Purpose |
|-----|----------|--------|---------|
| `gap-scanner-premarket` | `*/3 4-9 * * 1-5` | `gap-scanner.py` | Premarket: min 3% gap, 100K vol, top 15 |
| `gap-scanner-market` | `*/5 10-18 * * 1-5` | `gap-scanner.py` | Market hours: min 2% gap, 150K vol, top 15 |
| `gap-scanner-sunday` | `*/3 20-23 * * 0` | `gap-scanner.py` | Sunday premarket: pre-load Monday gaps |
| `market-movers-scanner` | `*/10 4-19 * * 1-5` | `market-movers-scanner.py` | Gainers + volume leaderboard |
| `options-momentum-scanner` | `*/5 9-16 * * 1-5` | `options-momentum-scanner-v4.py` | Aggressive calls on gainers |
| `options-speculative-scan` | `0 12,17 * * 1-5` | `options-momentum-scanner-v4.py` | Midday + EOD options snapshot (updated) |
| `options-contract-scanner-agent` | `*/15 * * * 1-5` | `options-momentum-scanner-v4.py` | Options scan (updated from agent to no_agent) |

All use `no_agent: true` — deterministic Python scripts, no LLM token cost, silent when empty.