# July Monthly Fractal Scan — 2026-06-11

## Scan Summary
Cron-safe scan processing cached July 2026 chain data (76 July files, 166 recent June files). Loaded 1,477 total snapshots.

## Underlying Context
- QQQ: $740 (reference price)
- SPY: $748 (reference price)

## Key Findings

### Fractal Setups (25-45 DTE, score ≥ 55)
**139 contracts** qualified in the fractal zone.

#### Top Fractal Picks
| Symbol | Strike | Score | IV | Volume | Vol/OI | Delta |
|--------|--------|-------|-----|--------|--------|-------|
| QQQ Jul 17 730P | 730 | 69 | 26% | 3,263 | 0.9x | 0.396 |
| QQQ Jul 17 755C | 755 | 68 | 24% | 2,365 | 9.0x | 0.302 |
| QQQ Jul 17 720P | 720 | 68 | 27% | 2,038 | 0.3x | 0.328 |
| QQQ Jul 17 725P | 725 | 68 | 26% | 2,005 | 1.1x | 0.361 |
| QQQ Jul 17 750C | 750 | 68 | 24% | 1,544 | 0.5x | 0.338 |

### Momentum Setups (0-7 DTE, vol/OI ≥ 3x, score ≥ 55)
**6 contracts** qualified.

| Symbol | Strike | Score | IV | Volume | Vol/OI |
|--------|--------|-------|-----|--------|--------|
| QQQ Jun 16 735P | 735 | 60 | 31% | 1,447 | **160.8x** |
| QQQ Jun 16 728P | 728 | 59 | 33% | 520 | 8.4x |
| QQQ Jun 16 733P | 733 | 57 | 31% | 95 | 31.7x |
| QQQ Jun 18 720P | 720 | 57 | 32% | 7,357 | 6.4x |

### Extreme Vol/OI (>10x)
**61 contracts** showed extreme volume-to-OI ratios, indicating institutional activity:
- SPY Jul 10 730P: 14.0x vol/OI, 10,192 volume
- SPY Jul 17 731P: 11.4x vol/OI, 1,431 volume
- QQQ Jul 17 746P: 11.0x vol/OI, 22 volume

## Cross-ETF Divergence — **NASDAQ TECH DIVERGENCE PATTERN**

This session validated a new divergence pattern:

| Symbol | Fractal Zone (25-45 DTE, score≥55) |
|--------|--------------------------------------|
| **QQQ** | 69 calls / 40 puts → **BULLISH BIAS** |
| **SPY** | 0 calls / 30 puts → **PURE BEARISH** |

**Interpretation**: Institutions are rotating risk-on into NASDAQ tech (QQQ) while maintaining downside hedges on the broad market (SPY). This represents a **tech-specific bullish bias** masked by broad market caution.

**Trade Recommendation**: 
- Long QQQ calls (755C, 750C, 730P) for tech upside
- SPY puts (730P, 731P) as portfolio hedge
- Pairs trade structure captures the divergence thesis

## Methodology Used
- `write_file` → `terminal` pattern (cron-safe Python execution)
- Double-encoded JSON parsing for MCP cache files
- 7-factor scoring model applied to all loaded snapshots
- Filter: score ≥ 55 for actionable, ≥ 60 for high conviction

## Scripts Used
- `fractal_scan_today.py` — Reusable cron scanner template for scanning cached July expiry contracts