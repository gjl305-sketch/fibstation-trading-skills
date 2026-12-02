# Premarket Scan — Friday Jul 10, 2026, 7:29 AM ET

## Context
Cron-triggered premarket scan. `premarket-alert.py` missing — used `cron-tv-scan.py` + Alpaca MCP + yfinance pipeline.

## TV Scanner Results (30 candidates, top 15 with >10% gap)

| # | Sym | Price | Gap | Rel Vol | MCap | Notes |
|---|-----|-------|-----|---------|------|-------|
| 1 | JLHL | $12.79 | +318% | 77.5x | $274M | ❌ overnight_halted |
| 2 | VRAX | $6.36 | +100% | 233x | $5M | ❌ overnight_halted |
| 3 | FBRX | $36.70 | +78.3% | 7.5x | $752M | No bars returned |
| 4 | TRAX | $32.40 | +56% | 6.7x | $1.1B | Thin vol (2.8K shares) |
| 5 | CIRC | $0.93 | +53.4% | 4.1x | $83M | Sub-dollar |
| 6 | **WRAP** | **$2.36** | **+48.4%** | **116.2x** | **$132M** | **✅ QUALITY — 84/100** |
| 7 | RPGL | $2.37 | +33.1% | 25.2x | $3M | Ultra micro-cap, 0.02M float |
| 8 | SRXH | $2.53 | +28.4% | 5.1x | $25M | No catalyst |
| 9 | LASR | $74.71 | +27.3% | 2.7x | $4.2B | Large cap |
| 10 | SUNE | $2.56 | +21.3% | 17.3x | $11M | 2.62M float, no catalyst |

## Key Learning: overnight_halted Filter
- JLHL (#1 by gap at +318%) and VRAX (#2 at +100%) both eliminated by `get_asset()` check
- Both had `overnight_halted` in Alpaca attributes — cannot be traded
- WRAP was the only fully tradable quality setup (fractionable, overnight_tradable, hard-to-borrow)

## Float Data (yfinance)
| Sym | Float | Avg Vol | Price |
|-----|-------|---------|-------|
| WRAP | 40.37M | 0.36M | $2.36 |
| TRAX | 31.05M | 0.53M | $32.40 |
| RPGL | 0.02M | 0.50M | $2.37 |
| SRXH | ~0M | 3.09M | $2.53 |
| SUNE | 2.62M | 6.50M | $2.56 |
| FBRX | 18.83M | 0.32M | $36.70 |
| CIRC | 17.92M | 10.73M | $0.93 |
| LASR | 53.50M | 1.25M | $74.71 |

## yfinance Install Pitfall
- `pip install yfinance` installed to system Python 3.14, not venv Python 3.11
- Fix: `/c/Users/germi/AppData/Local/hermes/hermes-agent/venv/Scripts/python -m pip install yfinance -q`

## Scoring (7-8 AM ET threshold: >=50)

| Sym | Momentum | Volume | Catalyst | R/R | Range | **Total** |
|-----|----------|--------|----------|-----|-------|-----------|
| WRAP | 20 | 25 | 20 | 12 | 7 | **84** ✅ |
| RPGL | 15 | 25 | 10 | 10 | 7 | 67 (watchlist) |
| SUNE | 15 | 20 | 0 | 10 | 7 | 52 (watchlist) |
| TRAX | 20 | 10 | 20 | 10 | 7 | 67 (thin vol) |

## WRAP Entry Plan
- Entry: $2.35
- Stop: $2.27 (-3.5%)
- Target: $2.55 (+8%)
- R/R: 2.5:1
- Catalyst: ATF BolaWrap ruling + Frenel Imaging investment + WrapShield AI platform

## News Catalysts Found
- **WRAP**: "Wrap Technologies Issues Shareholder Letter Highlighting ATF BolaWrap Ruling, Frenel Imaging Investment, And WrapShield Platform Strategy" (Benzinga, 7:03 AM ET)
- **TRAX**: "HC Wainwright & Co. Maintains Buy on First Tracks, Raises Price Target to $44" (Benzinga, 6:13 AM ET)
- **JLHL**: "Why Is Julong Holding Stock Trending Overnight?" — no identifiable catalyst (Benzinga, 3:21 AM ET)
- **Benzinga premarket roundup** (8:45 AM ET): Listed JLHL, RPGL among 20 movers

## Delivery
- Text + voice via Python urllib (direct Bot API)
- Text: msg_id=211, Voice: msg_id=212 — both ok=True
- Voice generated via text_to_speech (edge provider)
- Temp script written, executed, cleaned up successfully

## Pipeline Timing
- TV scanner: ~3s
- get_asset checks (5 symbols): ~5s (parallel MCP calls)
- get_stock_bars (10 symbols): ~2s (single batch call)
- get_news (6 symbols): ~2s
- yfinance float (8 symbols): ~10s
- Voice generation: ~3s
- Telegram delivery: ~5s
- **Total: ~30s end-to-end**
