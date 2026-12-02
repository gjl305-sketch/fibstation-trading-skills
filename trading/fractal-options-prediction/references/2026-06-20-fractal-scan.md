# Fractal Options Scan — 2026-06-20 Saturday Post-Market

## Market Context
- **QQQ**: $740.48 (+2.4% from $722.48) — strong green day
- **SPY**: $748.46 (+1.0% from $741.02) — moderate green
- **Market**: CLOSED (weekend, next open Mon Jun 22 9:30 ET)
- **Data source**: After-hours indicative feed via MCP Alpaca (~8:41 PM ET)

## Chain Coverage

| Chain | Qualifying | Bear Puts | Bull Calls | Extreme vol/OI Top |
|-------|-----------|-----------|------------|-------------------|
| QQQ Near-DTE (Jun 22-Jul 4) | 183 | 59 | 69 | 760P 679x, 755P 441x, 742P 245x |
| SPY Near-DTE (Jun 22-Jul 4) | 147 | 69 | 57 | 733C 246x, 744P 80x, 748C 65x |
| QQQ Long-DTE Puts (Jul 17) | 51 | 14 | 0 | 741P **104.8x**, 739P 70.6x, 738P 67.8x |
| SPY Long-DTE Puts (Jul 17) | 44 | 19 | 0 | 725P 41.4x, 731P 39.8x, 720P 37.2x |

**Key observation**: Despite QQQ +2.4% rally, institutions are aggressively layering into puts. Long-dated puts show 0 bullish qualifying setups on both QQQ and SPY — 100% bearish positioning.

## Top 15 Setups (7-Factor Score)

| # | Symbol | Score | Delta | IV | Vol | Vol/OI | Spread | DTE | OTM% |
|---|--------|-------|-------|----|-----|--------|--------|-----|------|
| 1 | QQQ260717P00730000 | **65.8** | 0.40 | 25.7% | 3,263 | 4.8x | 1.2% | 27 | -1.4% |
| 2 | QQQ260717P00720000 | **65.3** | 0.33 | 26.8% | 2,038 | 2.4x | 1.3% | 27 | -2.8% |
| 3 | QQQ260717P00725000 | **65.3** | 0.36 | 26.4% | 2,005 | 5.3x | 1.2% | 27 | -2.1% |
| 4 | QQQ260717P00727000 | 63.6 | 0.38 | 26.2% | 421 | 3.4x | 1.3% | 27 | -1.8% |
| 5 | QQQ260717P00729000 | 63.2 | 0.39 | 25.5% | 311 | 2.3x | 1.4% | 27 | -1.6% |
| 6 | SPY260717P00730000 | 63.1 | 0.28 | 16.4% | 4,247 | 5.1x | 0.7% | 27 | -2.5% |
| 7 | QQQ260717P00723000 | 62.6 | 0.35 | 26.6% | 169 | 1.8x | 1.2% | 27 | -2.4% |
| 8 | QQQ260717P00722000 | 62.4 | 0.34 | 26.7% | 144 | 2.1x | 1.3% | 27 | -2.5% |
| 9 | SPY260717P00735000 | 62.2 | 0.32 | 15.7% | 1,823 | 3.3x | 0.7% | 27 | -1.8% |
| 10 | QQQ260622P00736000 | 62.0 | 0.38 | 24.0% | 21,955 | **183.0x** | 1.7% | 2 | -0.6% |
| 11 | QQQ260622P00734000 | 62.0 | 0.32 | 24.4% | 14,198 | 20.8x | 0.4% | 2 | -0.9% |
| 12 | QQQ260622P00730000 | 62.0 | 0.23 | 25.4% | 29,974 | 18.7x | 1.6% | 2 | -1.4% |
| 13 | QQQ260622P00733000 | 62.0 | 0.30 | 24.6% | 12,650 | 19.0x | 1.6% | 2 | -1.0% |
| 14 | QQQ260717P00735000 | 61.9 | 0.43 | 25.2% | 1,417 | 6.2x | 1.1% | 27 | -0.7% |
| 15 | SPY260717P00728000 | 61.5 | 0.26 | 16.8% | 978 | 17.8x | 0.7% | 27 | -2.7% |

## Fractal Picks (30-45 DTE)
Top 5 all QQQ Jul 17 puts (27 DTE), scoring 62-66/70. QQQ Jul 17 730P is the cleanest:
- Δ0.40 (sweet spot), IV 25.7% (reasonable), Vol 3,263 (liquid), Spread 1.2% (tight)
- OTM by 1.4% — directional play, not strike-hitting

SPY Jul 17 730P is the alternative:
- Δ0.28, IV 16.4% (low — cheaper premium), Vol 4,247 (very liquid), Spread 0.7% (tightest)
- Lower IV means lower cost basis for the same directional exposure

## Momentum Picks (1-5 DTE)
QQQ Jun 22 (Mon) puts dominate with extreme vol/OI:
- 736P: 183x vol/OI, 21,955 volume — **genuine unusual institutional activity**
- 730P: 18.7x, 29,974 volume — highest raw volume
- These are too short for fractal plays but confirm the bearish thesis

## Cross-ETF Divergence
- QQQ: 62 bullish / 105 bearish (score≥45)
- SPY: 47 bullish / 85 bearish (score≥45)
- **Signal**: MIXED with strong bearish lean — consensus bearish despite green day
- No bullish rotation signal present

## Technical Notes

### Cache File Format
MCP tool results persisted to disk have structure:
```json
{"result": "{\"next_page_token\":\"...\",\"snapshots\":{...}}", "structuredContent": {...}}
```
Must parse `result` as nested JSON string. See main SKILL.md pitfalls section.

### Scoring Pipeline Pattern
1. Load 4 chains via MCP (QQQ near, SPY near, QQQ long puts Jul 17, SPY long puts Jul 17)
2. Persist to cache files (auto-saved if >600KB)
3. Write Python scoring script with `write_file`
4. Run via `terminal(command="python3 script.py")`
5. Parse output for top setups, cross-ETF divergence, extreme vol/OI

### Key Parameter: `score()` Must Receive `sym`
When iterating `for sym, data in snapshots.items()`, the `sym` key must be passed explicitly to the scoring function — it's not available in the function's scope otherwise.
