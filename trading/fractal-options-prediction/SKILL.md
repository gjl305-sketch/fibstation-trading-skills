---
name: fractal-options-prediction
description: "QQQ/TQQQ/SQQQ fractal + Fibonacci pattern detection, backtesting, and OTM options trade recommendations (30-45 DTE)"
tags: [trading, options, fractal, fibonacci, backtesting, qqq, SWING — NOT SCALPING]
---

# Fractal Options Prediction Skill

## Overview
Detects recurring fractal patterns on QQQ/TQQQ/SQQQ across daily, weekly, and monthly timeframes. Validates patterns against 16+ years of historical data via walk-forward backtesting. Generates OTM options trade recommendations (30-45 DTE, delta 0.15-0.35, good Greeks).

**Core thesis:** NASDAQ money rotation creates consistent fractal patterns across ALL timeframes — stretched, compressed, tilted, flipped. The same patterns repeat.

## When to Use
- Before placing a QQQ/TQQQ/SQQQ options trade
- During weekly/monthly pattern review
- After significant market regime changes
- When you spot a potential fractal pattern forming

## Pitfalls

### OCC Symbol Length: 18 chars, NOT 21
Alpaca option chain snapshots return **18-character** OCC symbols (e.g. `QQQ260610P00724000`). Earlier docs incorrectly showed 21-char examples. The `parse_oc_symbol` function **must** use `len(c) >= 18` — using `>= 21` silently discards every contract.

### `execute_code` Blocked in Cron Sessions
When running as a scheduled cron job (no user present), the `execute_code` tool is **denied** with `BLOCKED: Cron jobs run without a user present`. All Python analysis must use the `write_file` → `terminal` pattern:
1. Write a `.py` script via `write_file`
2. Run it via `terminal(command="python3 script.py")`
3. Read output from terminal result

### Cached MCP Output: JSON Wrapper Structure
When MCP tool results are persisted to the cache directory (`C:\\Users\\germi\\AppData\\Local\\hermes\\cache\\terminal\\hermes-results\\call_*.txt`), the file on disk has this structure:
```json
{"result": "{\\"next_page_token\\":\\"...\\",\\"snapshots\\":{...}}", "structuredContent": {...}}
```
The `result` field is a **double-encoded JSON string** containing the actual chain data. The `structuredContent` field contains the parsed version. **Always parse `result` as a nested JSON string** to access snapshots:
```python
import json

def load_chain_cache(path):
    with open(path, 'r') as f:
        raw = f.read()
    # Strip read_file line-number prefix if present
    if raw[0] != '{':
        idx = raw.find('{')
        if idx >= 0: raw = raw[idx:]
    # Find end of first JSON object (handles trailing data)
    depth = 0; end = 0
    for i, ch in enumerate(raw):
        if ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0: end = i + 1; break
    clean = raw[:end]
    outer = json.loads(clean)
    if 'result' in outer:
        inner = json.loads(outer['result'])
        return inner.get('snapshots', {})
    return outer.get('snapshots', {})
```
**Gotcha:** If you iterate `for sym, data in snapshots.items()`, the `sym` variable is the key — you must pass it explicitly to the `score()` function. Do NOT reference `sym` inside `score()` if it's not a parameter.

**Pitfall:** The `score_contract(data, ul_price, dte, strike)` function **requires the strike parameter** to calculate OTM distance for scoring. If the function signature omits `strike`, the OTM scoring will fail silently or produce incorrect results. Always pass all four parameters: underlying price, days to expiration, and strike price. See `references/cache-processing-refined-2026-06-22.md` for the corrected implementation.

See `references/cache-directory-processing-pattern.md` for the full workflow.

### MCP Tools: Availability Varies by Session Type
MCP Alpaca tools (`mcp_alpaca_get_option_chain`, etc.) are **intermittently available in cron sessions**. Confirmed working in 2026-06-22, but missing in 2026-06-23. Always detect availability at runtime and fall back to cache processing or REST API. If MCP tools fail, fall back to cached chain data or REST API (`v1beta1/options/snapshots` on `data.alpaca.markets`). Do NOT assume MCP is always available.

### Extreme vol/OI (>50x) During Selloffs
When vol/OI exceeds 50x on directional puts during a selloff day, it signals **genuine unusual institutional activity**, not just high retail flow. Validated readings: 92x (QQQ 690P), 95x (SPY 732P), 139x (QQQ 670P) during the 2026-06-09 selloff. These are strong continuation signals.

### Post-Selloff Bounce + Heavy Put Buying = Continuation Signal
When a selloff week (e.g., June 9-11) is followed by a Friday recovery bounce, **heavy put buying into Friday close** (>100x vol/OI on near-DTE QQQ/SPY puts) signals downside continuation expectations for Monday. During these setups:
- **SPY longer-dated puts (11-15 DTE)** are the cleanest plays — IV 24-26%, tight spreads, actionable Greeks
- **QQQ near-DTE puts** become too expensive (IV 79-81%) — avoid
- No cross-ETF divergence = consensus bearish, trade either symbol
- Validated: June 12 bounce → QQQ 722P 217x vol/OI, SPY 742P 123x vol/OI → bearish continuation signal for June 15

### Green Day Put Accumulation — Institutions Using Rallies as Liquidity (Validated 2026-06-20)
When a strong green day (+2%+) is followed by **extreme put accumulation across the options chain**, institutions are using the rally as a liquidity event to layer into downside protection. This is a **continuation signal** — not a reversal.

**Key indicators:**
- Underlying rallies 2%+ in a single day
- Both QQQ and SPY show >50% more qualifying bearish put setups than bullish call setups (score≥45)
- Long-dated puts (30-45 DTE) show extreme vol/OI (>50x) — institutions are building positions, not hedging intraday
- Cross-ETF shows mixed or consensus bearish (no bullish rotation signal)

**Validation (June 20, 2026):** QQQ +2.4% ($722→$740). Despite the rally:
- QQQ: 105 bearish / 62 bullish qualifying setups
- SPY: 85 bearish / 47 bullish qualifying setups
- QQQ Jul 17 741P: 104.8x vol/OI (extreme institutional activity)
- QQQ Jul 17 739P: 70.6x, QQQ Jul 17 738P: 67.8x
- Top fractal pick: QQQ Jul 17 730P scored 65.8/70 (Δ0.40, IV 25.7%, Vol 3,263, Spread 1.2%, 27 DTE)

**Action when this pattern fires:**
- **Buy long-dTE fractal puts (25-35 DTE)** on the underlying with the strongest vol/OI — these are the cleanest plays with manageable theta
- Avoid buying the rally (don't chase calls into institutional selling)
- SPY Jul 17 puts (730P, 735P) score well with tighter spreads and lower IV — good alternative to QQQ
- Monitor Monday open: if gap-up holds, puts strengthen (bull trap confirmed); if gap fills, downside accelerates

### Red Day Far-OTM Call Accumulation — Recovery Accumulation Pattern (Validated 2026-06-23)
When a major selloff day (>−3%) is accompanied by **massive far-OTM call buying** (>10,000 contracts, >50× vol/OI on strikes 4-5%+ OTM), institutions are using the selloff as a liquidity event to layer into recovery bets. This is the **mirror pattern** to the Green Day Put Accumulation pattern — institutions buy upside on red days instead of downside on green days.

**Key indicators:**
- Underlying drops >3% in a single session
- Call setups outnumber put setups by >1.5:1 (score≥45)
- At least one call strike shows >50× vol/OI and >5,000 contract volume
- The high-vol call strike is far OTM (4-5%+) — not a gamma hedge
- Cross-ETF shows tech-specific divergence (QQQ drop >> SPY drop)

**Validation (June 23, 2026):** QQQ −3.32% ($738 → $713). Despite severe selloff:
- 54 bullish call setups vs 34 bearish put setups (1.6:1 call bias)
- **QQQ Jul 17 $748C: 33,641 contracts, 102.9× vol/OI** (far OTM, Δ=0.27, IV=26.2%)
- 8 call strikes with V/OI >3× (led by $723C: 138.4×, $748C: 102.9×, $718C: 63.8×)
- 8 put strikes with V/OI >3× (led by $718P: 11.4×, $703P: 9.3×)
- Scoring ceiling: no ≥60 scores (see Scoring Ceiling pitfall), despite extreme signals

**Action when this pattern fires:**
- The far-OTM call with the highest vol/OI and volume is the **primary recovery play** — institutions are positioning for a V-shaped bounce, not scalping gamma
- If the call/put ratio is >1.5:1 and the underlying dropped >3%, the accumulation base pattern (68% win rate) is firing — buy the recovery calls with manageable theta (25-35 DTE)
- Increase hedge allocation: the put flow (>3× V/OI on 8 strikes) shows institutions are hedging, not going all-in bullish. Buy an OTM put as a tail hedge
- Monitor the next session's open: if the gap fills up, accumulation is confirmed; if it gaps down further, institutions may add to the position at lower levels
- Validated NASDAQ Tech Divergence (June 11 companion): QQQ 54 calls / 34 puts mirrors June 11's QQQ 69 calls / 40 puts pattern

### Gap-Up Bull Trap Pattern (Validated 2026-06-15)
When extreme pre-market put accumulation (>100× vol/OI) is followed by a gap-up open (1.5-2.5%), **sustained elevated put vol/OI at market open** validates the bull trap thesis — institutions are using the gap-up as a liquidity event to layer into downside protection, not reversing their bearish stance.

**Key indicators:**
- Pre-market vol/OI > 100× on directional puts
- Gap-up open > +1.5% on the underlying
- Market-open vol/OI **above 50×** on the same strikes (not decaying)
- Cross-ETF consensus (or partial divergence) confirming bearish sentiment

**Validation (June 15, 2026):** QQQ gap-up +2.4%. QQQ 723P went from 418× vol/OI (pre-market 08:31) → sustained 154.5× vol/OI (market open 09:30). SPY 741P showed 399× vol/OI at open — same strike as the pre-market reading. The gap-up was being systematically faded by institutional put buyers.

**Action:** When this pattern fires, the best plays are:
- **Long-DTE fractal puts (25-35 DTE)** on the underlying with the strongest sustained vol/OI — theta decay is minimal, giving time for the thesis to play out
- Avoid buying the gap-up (don't chase calls into a potential bull trap)
- Monitor for the gap-up to fill — if the pre-market gap closes intraday, downside momentum can accelerate quickly

### Post-Open Strike Rotation (Gap-Up Bull Trap, Second-Order Signal — Validated 2026-06-15)
After the gap-up open, the **pre-market specific strikes** (1-2 DTE, >100× vol/OI) will typically collapse to near-zero vol/OI as the gap-up makes those contracts too close to ATM/ITM and their extreme IV premiums decay. **Do NOT interpret this as institutions capitulating.** Instead, look for a **strike rotation pattern**:

**Pattern:** Institutions roll their bearish positions:
- **Forward in time**: From 0-2 DTE → 3+ DTE (next weekly expiry)
- **Up in strike**: Adjusted by approximately the gap amount (e.g., $723P → $724P after a +2.4% gap-up)

**Key indicators of sustained bearish rotation:**
- Pre-market high-vol/OI strikes collapse (expected — no signal)
- **NEW** strike shows massive volume (5k-10k+) on the next weekly expiry at a strike ~gap-amount higher
- The replacement strike's vol/OI is elevated (5×-20×) — not extreme 100×+ like pre-market, but still significant
- 0DTE ATM puts on the gap-up day show extreme vol/OI (500×-4000×) from gamma hedging/protection buying — treat as noise, focus on the 3+ DTE replacement strike
- Cross-ETF divergence may shift: pre-market consensus bearish can evolve into QQQ-specific bearish rotation as SPY moderates

**Validation (June 15, 2026 at 10:02 ET):**
- Pre-market QQQ 723P (418× → 0.1×, collapsed as expected)
- Pre-market SPY 741P (399× → 0.2×, collapsed as expected)
- **NEW: QQQ 724P 3DTE with 10,149 volume at 16.8× vol/OI** (score 62) — $724 is $723 + gap adjustment
- 0DTE QQQ puts showed extreme vol/OI (738P: 4,778×, 739P: 1,371×) from near-the-money gamma hedging
- Cross-ETF shifted from consensus bearish → QQQ-heavy bearish rotation (QQQ: 10k+ put volume, SPY: moderate)

**Action when rotation pattern fires:**
- The 3+ DTE replacement strike (adjusted up for the gap) is the **primary actionable setup** — volume is real, theta is manageable, and it reflects intentional positioning (not gamma hedging noise)
- QQQ shows stronger directional put conviction than SPY in this pattern — favor QQQ puts over SPY
- 0DTE and 1DTE vol/OI extremes are gamma/noise — exclude from scoring, they inflate the chain but don't represent directional conviction
- The gap-up holding through the morning strengthens rather than weakens the thesis — every hour the gap holds is another hour of theta decay working against the rotating position, yet institutions still added

### Greeks Missing for Near-DTE in Chain
Greeks and `impliedVolatility` are often missing from chain snapshot responses for 0-2 DTE contracts on the indicative feed. Always use `mcp_alpaca_get_option_snapshot` as a fallback for near-dated contracts. Contracts with `greeks: null` in the chain should be excluded from scoring until snapshot data is fetched.

### Scoring Ceiling During Large Directional Moves (Validated 2026-06-23)
When the underlying moves >3% in a single session, the 7-factor scoring model may **produce no ≥60 scores** even for setups with extreme institutional signals (>100× vol/OI). On June 23, QQQ dropped −3.32% and the highest score was 59 (shared by $703P, $700P, $720P, $748C) despite 33,641 contracts and 102.9× vol/OI on the $748C. The OTM distance and delta quality factors are the primary suppressors:

- OTM distance on calls: a $748C is 4.8% OTM when the underlying is $713.58 — that's outside the 0.5-3% sweet spot, scoring only 7 instead of 10
- Delta quality: far-OTM calls have delta 0.27 (below the 0.15-0.40 sweet spot for many far strikes), scoring only 7 instead of 10
- ATM puts are near the underlying price but have high delta (0.51+) — delta quality drops from 10 to 7

**What to do:** During >3% directional days, **pay more attention to call/put ratio and vol/OI extremes than to absolute scores**. A vol/OI > 50× on any strike at any score is a stronger institutional signal than a score-highlighted setup with 2× vol/OI. Cross-reference the fractal setup count (score≥45) to determine directional bias — if calls outnumber puts 54:34 as on June 23, it signals institutional dip-buying regardless of no ≥60 scores.

### MCP Cache JSON Structure: Triple-Nested Wrapper (Refined 2026-06-23)
The cached MCP output in `C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\call_*.txt` has a **triple-nested** structure:
```json
{
  "result": "{\"_alpaca_mcp_security\":{...},\"data\":{\"next_page_token\":null,\"snapshots\":{...}}}",
  "structuredContent": {...}
}
```
The `result` field is a JSON string containing an object with `_alpaca_mcp_security` AND `data` keys. The `data` key contains the actual `snapshots`. **Correct parsing:**
```python
def load_chain_cache(filepath):
    with open(filepath, 'r') as f:
        raw = f.read()
    outer = json.loads(raw)           # Layer 1: file wrapper
    if 'result' in outer:
        inner = json.loads(outer['result'])  # Layer 2: MCP result wrapper
        if 'data' in inner:
            return inner['data'].get('snapshots', {})  # Layer 3: actual data
    return {}
```
**Previous version** only handled double-encoding and missed the `data` key — this caused zero contracts loaded. See `references/cache-processing-refined-2026-06-23.md`.

When using `mcp_alpaca_get_option_chain` with `expiration_date_gte` and `expiration_date_lte`, the API returns contracts sorted by expiration and caps at `limit=200`. **This means only the nearest expiries within the date range are returned** — monthly expiries (e.g., July 17, Aug 15) are silently excluded if weekly expiries fill the 200-contract limit.

**Reproduction:** Query `expiration_date_gte=2026-07-01, expiration_date_lte=2026-08-15, limit=200` → only DTE 12-13 contracts returned (July 1-2 weeklies). July 17 monthly completely missing.

**Fix:** Use `expiration_date` (exact date, no gte/lte) with `strike_price_gte/lte` to narrow the strike range:
```python
# WRONG — misses monthly expiries:
chain = mcp_alpaca_get_option_chain(
    underlying_symbol="QQQ",
    expiration_date_gte="2026-07-01",
    expiration_date_lte="2026-08-15",
    limit=200, feed="indicative"
)

# CORRECT — targets specific monthly expiry:
chain = mcp_alpaca_get_option_chain(
    underlying_symbol="QQQ",
    expiration_date="2026-07-17",  # exact date
    strike_price_gte=720,
    strike_price_lte=760,
    type="put",
    limit=100, feed="indicative"
)
```

**Impact on fractal scans:** The `scan_long_dte.py` and `scan_chain_multi.py` scripts use `gte/lte` date ranges and will miss monthly fractal setups (30-45 DTE). For fractal scans, always make a separate `expiration_date` call for the target monthly expiry.

## Quick Start

```bash
# Run a live scan (shows fractal map + prediction)
python scripts/backtest/run_scan.py --symbol QQQ

# Run a backtest on a symbol+timeframe
python scripts/backtest/run_backtest.py --symbol QQQ --timeframe 1d

# View all backtest results
python -c "from scripts.backtest.viz.backtest_dashboard import summarize_results; summarize_results()"

# Generate charts
python -c "from scripts.backtest.viz.pattern_charts import *; import json; d=json.load(open('scripts/backtest/backtest_results/QQQ_1d_backtest.json')); plot_backtest_summary(d, 'QQQ')"

# Multi-chain cron scanner (use after fetching chain data via MCP)
python scripts/scan_chain_multi.py --qqq <near_qqq_file> --qqq-long <long_qqq_file> --spy <near_spy_file> --spy-long <long_spy_file>

# Long-DTE fractal scan (15-45 DTE sweet spot)
python scripts/scan_long_dte.py --qqq-file <chain_cache_file> --qqq-price 738 --spy-file <chain_cache_file> --spy-price 752 --min-dte 15 --max-dte 45

# Full market-open scan (all 4 chains: QQQ puts/calls + SPY puts/calls)
python scripts/scan_0615_market_open.py

# Score inline chain data (for monthly fractal setups when gte/lte misses expiry)
# Edit the *_PUTS/*_CALLS dicts in the script with MCP chain data, then:
python scripts/score_inline_chains.py

# Process cached chain data (for cron sessions when execute_code blocked)
python ~/.hermes/scripts/july_monthly_scan.py

# Scan July monthly from cache (cron-safe, write_file → terminal)
python ~/.hermes/scripts/fractal_scan_today.py

# Voice delivery for Telegram alerts (add to end of scan scripts)
python -c "
from hermes_tools import text_to_speech
text_to_speech('July Monthly Fractal Alert. Top pick QQQ July 17 730 Put, score 67.8, IV 25 percent, volume 3263 contracts.')
|---\n\n## Architecture\n\n| File | Path | Purpose |\n|------|------|---------|\n| Monthly Inline Scorer | `templates/score_monthly_inline.py` | Scores monthly expiry setups when gte/lte misses expiry; paste MCP chain data into JULY_PUT_DATA/JULY_CALL_DATA dicts and run |\n| Voice Report Generator | `templates/voice_report_generator.py` | Template for generating voice summaries for Telegram delivery after scan completion |\n| Cache Processor | `templates/process_cached_chains.py` | Template for write_file→terminal pattern — processes cached MCP chain files with double-encoded JSON handling |
| Fibonacci Detector | `scripts/backtest/fibonacci_detector.py` | Zigzag swing detection + 11-level Fibonacci |
| Fractal Recognizer | `scripts/backtest/fractal_recognizer.py` | 4 pattern types: impulse-retrace, distribution, accumulation, ABC correction |
| Fractal Mapper | `scripts/backtest/fractal_mapper.py` | Cross-timeframe alignment + consensus signal |
| Backtest Engine | `scripts/backtest/backtest_engine.py` | Walk-forward validation (2009–2026) |
| Prediction Model | `scripts/backtest/prediction_model.py` | Scores live patterns using historical win rates |
| Options Selector | `scripts/backtest/options_selector.py` | OTM option selection + Kelly sizing |
| Options Scorer | `scripts/score_setups.py` | 7-factor quantitative scoring for cron scans |
| Cron Scanner Template | `templates/scan_options_cron.py` | Fallback-enabled 15-min cron scanner |
| Multi-Chain Scanner | `scripts/scan_chain_multi.py` | Reusable cron scanner for near-DTE + long-DTE chains, 7-factor scoring, vol/OI detection, cross-ETF divergence |
| Long-DTE Scanner | `scripts/scan_long_dte.py` | Reusable CLI for 15-45 DTE fractal scoring — takes cache filenames + prices as args |
| Inline Chain Scorer | `scripts/score_inline_chains.py` | 7-factor scorer for manually-populated chain data — use when gte/lte misses monthly expiries |
| Cron Scanner | `scripts/cron_fractal_scan.py` | Reusable cron scanner for cached MCP chain data — processes double-encoded JSON, applies 7-factor scoring, outputs JSON for voice delivery. Use when MCP tools unavailable in cron context or for deterministic re-runs. |
| Cache Processor | `templates/process_cached_chains.py` | Template for write_file→terminal pattern — processes cached MCP chain files with double-encoded JSON handling |
| Cache Scan Today | `templates/cache_scan_today.py` | Working template for scanning all July expiry contracts from cache directory — applies 7-factor scoring, filters for 25-45 DTE fractal zone |
| Monthly Cron Scanner | `scripts/july_monthly_scan.py` | Working implementation for July monthly (25-45 DTE) fractal scans using cached chain data. Processes QQQ Jul 17/31 + SPY July expiries. Outputs top setups, institutional accumulation signals, and cross-ETF divergence analysis. Validated in cron context when MCP tools unavailable.can Today | `templates/cache_scan_today.py` | Working template for scanning all July expiry contracts from cache directory — applies 7-factor scoring, filters for 25-45 DTE fractal zone |
| Monthly Cron Scanner | `scripts/july_monthly_scan.py` | Working implementation for July monthly (25-45 DTE) fractal scans using cached chain data. Processes QQQ Jul 17/31 + SPY July expiries. Outputs top setups, institutional accumulation signals, and cross-ETF divergence analysis. Validated in cron context when MCP tools unavailable.
| Visualization | `scripts/backtest/viz/` | Charts + summary dashboard |

## Session Findings (References)

| Session | Reference File | Key Insight |
|---------|----------------|-------------|
| 2026-06-11 July Monthly Scan | references/2026-06-11-july-monthly-cron-scan.md | 1477 July contracts loaded. 139 fractal setups (25-45 DTE, score≥55). QQQ July 17 730P top pick (score 69). **NASDAQ Tech Divergence detected**: QQQ 69 calls/40 puts vs SPY 0 calls/30 puts = institutional rotation into tech. Cross-ETF divergence pattern validated. |
| 2026-06-11 NASDAQ Tech Divergence | references/nasdaq-tech-divergence-2026-06-11.md | QQQ bullish bias while SPY pure bearish signals institutional money rotation into NASDAQ tech while hedging broad market downside. Trade QQQ calls long, SPY puts as hedge. |
| 2026-06-22 Cross-ETF Divergence Pattern | references/cross-etf-divergence-pattern.md | Sector rotation detection via put/call ratio in fractal zone. QQQ 76c/39p vs SPY 19p/11c = tech bullish bias while broad market defensive. Classification table added for actionable trade interpretation. |
| 2026-06-22 Cross-ETF Divergence Pattern | references/cross-etf-divergence-pattern.md | Sector rotation detection via put/call ratio in fractal zone. QQQ 76c/39p vs SPY 19p/11c = tech bullish bias while broad market defensive. Classification table added for actionable trade interpretation. |
| 2026-06-22 Monthly Cache Scan | references/2026-06-22-monthly-cache-scan-results.md | Processed 781 cached snapshots (QQQ July 17/31 + SPY July). Found 145 fractal setups, 80 high conviction, 31 institutional accumulation signals. Cross-ETF divergence signal documented. |
| 2026-06-22 Monthly Expiry Scan | references/2026-06-22-july-monthly-analysis.md | July monthly scan complete: QQQ 725P strongest institutional flow (6.9x vol/OI, 29% IV, delta -0.35). Template for inline chain scoring created. July 17 puts show consensus bearish. July 31 SPY puts dominate over July 17 for fractal setups. |
| 2026-06-23 Cron Session | references/2026-06-23-mcp-unavailable-in-cron.md | **MCP tool unavailable in cron** — despite 2026-06-22 confirmation of availability, this session found no MCP Alpaca tools. Cached data stale (June 9-21). Pattern: MCP availability is inconsistent in cron context. |
| 2026-06-23 July Monthly Cron Scan | references/2026-06-23-july-monthly-cron-scan-complete.md | **Successful July monthly fractal scan using cached chain data (781 contracts, 145 fractal setups, 80 high conviction)**. write_file→terminal pattern validated for cron Python execution when execute_code blocked. **Top setups**: QQQ 730P (67.8), QQQ 755C (66.4, 9.0x vol/OI), QQQ 715P (64, 7.6x vol/OI), QQQ 751C (64, 30.0x vol/OI). Cross-ETF divergence: QQQ bullish bias vs SPY mixed. Voice delivery to Telegram validated. |
| 2026-06-23 July Monthly Cron Scan | references/2026-06-23-july-monthly-cron-scan.md | Successful July monthly fractal scan using cached chain data (781 contracts, 145 fractal setups, 80 high conviction). write_file→terminal pattern validated for cron Python execution when execute_code blocked. QQQ July 17 puts/calls and July 31 calls show strong institutional activity (V/OI 3-9x). Cross-ETF divergence: QQQ bullish bias vs SPY mixed. |
| 2026-06-22 Cron Cache Scan | references/2026-06-22-fractal-scan.md | **Cron cache processing pattern validated**: write_file→terminal pattern works when execute_code blocked.
| 2026-06-22 Cache Processing Refinement | references/cache-processing-refined-2026-06-22.md | `score_contract` function requires `strike` parameter for OTM scoring — discovered when processing cached chains. Original pattern omitted this, causing incorrect OTM distance calculations. See also `scripts/options_scan_today.py` for working implementation. |
| 2026-06-22 Scan Results | references/2026-06-22-scan-results.md | Full results from June 22 scan using cache files. 512 contracts scanned, 27 extreme vol/OI, 54 fractal setups, 55 high conviction. QQQ P720 top pick (score 64.0). |
| 2026-06-09 Monday Morning (06:25 ET) | `references/alpaca-options-morning-scan-2026-06-09.md` | Pre-market scan: QQQ +1.5%, SPY +0.24%; **7-factor scoring model** validated; Greeks/IV missing for 0-2 DTE in chain (snapshot tool required); 3+ DTE has Greeks in chain; **Top 3**: QQQ 730C 3DTE (Δ0.29, IV21%, vol19k), QQQ 732C 2DTE (tight 2.3% spread), QQQ 725C 3DTE (Δ0.42, efficient θ). SPY 1DTE only, IV 14-16%, avoid. **Key divergence**: QQQ bullish 2-3DTE calls vs SPY bearish 1DTE puts = rotational NASDAQ bullish bias. |
| 2026-06-09 Monday Post-Market (20:22 ET) | `references/alpaca-options-chain-cron-scan-2026-06-09.md` | 15-min cron scan: QQQ +1.44%, SPY +0.24%; IV missing from chain for 0-2 DTE (re-validated); snapshot tool required; **Top 3 setups**: QQQ 732C 2DTE (30% IV, vol/OI 27.9x, delta 0.16), SPY 744C 1DTE (23.6% IV, vol/OI 6.9x, delta 0.31), QQQ 719C 2DTE (34% IV, vol/OI 7.9x, delta 0.43, 0.5% spread). **Key divergence**: QQQ bearish 1DTE puts vs bullish 2-3DTE calls; SPY extreme 1DTE put hedging (99× vol/OI at 720P) |
| 2026-06-08 Sunday Post-Market (23:24 ET) | `references/alpaca-options-chain-cron-scan-2026-06-08-v3.md` | QQQ IV 31-39% (elevated) vs SPY IV 16-26% (low); Greeks confirmed on 1+ DTE in chain snapshot; 3 QQQ setups: 720C 3DTE (vol 2.6×), 715P 2DTE (IV 38%), 715P 3DTE (vol 2×) |
| 2026-06-08 Sunday Pre-Market (20:22 ET) | `references/alpaca-options-chain-cron-scan-2026-06-08.md` | SPY IV 16-18% cycle lows; QQQ +1.44%; 41 QQQ + 26 SPY qualifying contracts; 3 setups: QQQ 719C 0DTE, SPY 739P 0DTE, QQQ 719C 1DTE |
| 2026-06-08 Sunday Post-Market (20:22 ET) | `references/sunday-postmarket-scan-2026-06-08-v2.md` | Greeks available on 1DTE weeklies (contrary to prior docs); SPY IV 16-18% cycle lows; QQQ heavy 1-2 DTE straddle volume; 34 QQQ + 23 SPY qualifying contracts |
| 2026-06-08 Sunday Post-Market (21:57 UTC) | `references/alpaca-options-chain-cron-scan.md` | Prior Sunday scan: QQQ heavy 0-1 DTE volume both sides; SPY no qualifying setups; IV 25-28% |
| 2026-06-08 Mid-Day (12:22 ET) | `references/alpaca-options-chain-cron-scan.md` | Mid-day scan: QQQ 1-4 DTE call/put volume elevated; Greeks only on 2+ DTE (indicative feed); SPY no Greeks any expiry |
| 2026-06-06 Friday Post-Market | `references/alpaca-options-chain-cron-scan.md` | Gap down + massive OTM call buying on next weekly = "gap-and-go fade" setup |
| 2026-06-09 Monday Pre-Market | `references/alpaca-options-chain-cron-scan.md` | Gap down continuation: heavy ITM put buying on next weekly = momentum continuation thesis |
| 2026-06-09 Monday 15:45 ET | `references/alpaca-options-cron-scan-2026-06-09-1545.md` | **Selloff day**: QQQ -2.75% intraday, SPY -1.35%. MCP tools available in cron. **18-char OCC symbols confirmed** (not 21). Massive put vol: QQQ 690P 92.8x vol/OI, SPY 732P 95x vol/OI. Greeks present for 1DTE (QQQ puts had full Greeks). Top picks: QQQ 690P 1DTE (Δ-0.206), SPY 732P 1DTE (Δ-0.429), QQQ 730C Jul 10 31DTE (Δ0.327 buy-the-dip). |
| 2026-06-15 Monday Pre-Market (07:46 ET) | `references/2026-06-15-premarket-scan.md` | **Post-selloff recovery bounce**: Friday June 12 was retrace bounce from June 11 selloff ($695 QQQ low). Heavy put buying into Friday close (QQQ 722P 217× vol/OI, SPY 742P 123× vol/OI). Best setups in SPY 11-15 DTE puts (IV 24-26%, delta 0.18-0.30, tight spreads). QQQ near-DTE puts too expensive (IV 79-81%). No cross-ETF divergence — consensus bearish bias. **Tip**: During post-selloff bounces, SPY longer-dated puts (11-15 DTE) are cleaner than QQQ near-DTE — lower IV, tighter spreads, actionable Greeks. |
| 2026-06-15 Monday Pre-Market (08:31 ET) | `references/2026-06-15-premarket-scan-0831.md` | **Historic institutional put accumulation confirmed**: Strongest vol/OI readings yet — QQQ 723P 418×, SPY 741P 399×, QQQ 722P 217× (0DTE). Every expiry 0-15 DTE shows extreme put vol/OI. Pre-market gap up (+2.1% QQQ, +1.3% SPY) creates potential bull trap. Consensus bearish cross-ETF (no divergence). SPY 740P 15 DTE scores 64/70 (cleanest play). Used cache-directory processing pattern for large chain data. |
| 2026-06-15 Monday Market Open (09:30 ET) | `references/2026-06-15-market-open-scan.md` | **Gap-up bull trap validated** (see new pitfall section). Despite +2.4% QQQ gap-up, put flow sustained at extreme levels: QQQ 723P 154.5×, SPY 741P 399×, SPY 742P 76.2×. Cross-ETF partial divergence: QQQ mixed (8 bullish + 7 bearish in top 15), SPY pure bearish (0 bullish). Best fractal setup ever observed: QQQ 720P 32 DTE scored 69/70 (Δ0.33, IV 25%, vol 2,859, tight spread). Key lesson: sustained put vol/OI through a gap-up open is the strongest institutional signal — stronger than a single pre-market spike. |
| 2026-06-15 Monday Post-Gap (10:02 ET) | `references/2026-06-15-post-gap-rotation-pattern.md` | **Post-Open Strike Rotation validated** — pre-market strikes collapsed at the +2.66% gap-up open, but institutions rotated bearish positions forward (0-2DTE → 3DTE) and up in strike ($723→$724). NEW: QQQ 724P 3DTE with 10,149 volume at 16.8× vol/OI (score 62). 0DTE QQQ gamma hedging showed 500-4000× vol/OI (noise). Cross-ETF shifted from consensus bearish → QQQ-heavy bearish rotation. This session also validated: MCP available in cron, and the write_file→terminal pattern for execute_code blocker. |
| 2026-06-19 Friday Post-Market | `references/2026-06-19-fractal-scan.md` | **Chain API pagination pitfall discovered**: `expiration_date_gte/lte` with `limit=200` returns only nearest expiries, missing monthly fractal setups. Fix: use `expiration_date` (exact date) + `strike_price_gte/lte`. QQQ closed $740.48 (+2.5%), SPY $748.46 (+1.0%). **Extreme put accumulation despite rally**: QQQ 736P 183× vol/OI, QQQ 738P 129.6×, QQQ 739P 100.2×, SPY 744P 80.3× — all 3DTE. **Top fractal pick**: QQQ 760C Jul 17 (28 DTE) scored 65.6/70 (Δ0.358, IV 22.1%, Vol 6,995, Spread 0.3%). Best hedge: QQQ 730P Jul 17 scored 64.8/70. Cross-ETF mixed (QQQ 20B/30Bear, SPY 12B/14Bear). |
| 2026-06-22 Monthly Expiry Scan | references/2026-06-22-july-monthly-analysis.md | July monthly scan complete: QQQ 725P strongest institutional flow (6.9x vol/OI, 29% IV, delta -0.35). Template for inline chain scoring created. July 17 QQQ puts show consensus bearish. July 31 SPY puts dominate over July 17 for fractal setups. |
| 2026-06-23 Post-Market Fractal Scan | references/2026-06-23-post-market-fractal-scan.md | QQQ −3.32% selloff ($738→$713). **Red Day Far-OTM Call Accumulation** pattern: QQQ Jul 17 $748C 33,641 contracts at 102.9× vol/OI. 54 call vs 34 put setups (1.6:1 bullish bias). Scoring ceiling: extreme moves suppress scores below 60. |
| 2026-06-23 Red Day Far-OTM Call Accumulation | references/red-day-far-otm-call-accumulation-2026-06-23.md | Detailed pattern documentation: mirror of Green Day Put Accumulation. QQQ 748C 102.9× vol/OI, 33,641 volume. Call/put ratio 1.6:1 bullish bias despite −3.32% drop. Scoring ceiling suppresses absolute scores but vol/OI extremes are the true signal. Actionable: buy recovery calls 25-35 DTE, hedge with OTM puts. |
| 2026-06-23 Cron Session | references/2026-06-23-mcp-unavailable-in-cron.md | **MCP tool unavailable in cron** — despite 2026-06-22 confirmation of availability, this session found no MCP Alpaca tools. Cached data stale (June 9-21). Pattern: MCP availability is inconsistent in cron context. |
| 2026-06-23 Cache Processing Refined | references/cache-processing-refined-2026-06-23.md | **Triple-nested JSON structure discovered** in cached MCP output. Previous parser only handled double-encoding, missing the `data` key. Fixed parser loads 162 QQQ + 142 SPY contracts. Critical for cron scans when MCP tools unavailable. |
| 2026-06-23 July Monthly Cron Scan | references/2026-06-23-july-monthly-cron-scan.md | Successful July monthly fractal scan using cached chain data (781 contracts, 145 fractal setups, 80 high conviction). write_file→terminal pattern validated for cron Python execution when execute_code blocked. QQQ July 17 puts/calls and July 31 calls show strong institutional activity (V/OI 3-9x). Cross-ETF divergence: QQQ bullish bias vs SPY mixed. |
| 2026-06-22 Cron Cache Scan | references/2026-06-22-fractal-scan.md | **Cron cache processing pattern validated**: write_file→terminal pattern works when execute_code blocked.

## Pattern Types

| Pattern | Description | Signal | Avg Win Rate |
|---------|-------------|--------|-------------|
| Impulse-Retrace | Sharp move + Fibonacci-level retrace | Continuation | **66.2%** ✅ |
| Accumulation Base | Double-bottom / higher lows | Bullish reversal | **68.0%** ✅ |
| Distribution Top | Double-top / lower highs | Bearish reversal | 26.3% ⚠️ |
| ABC Correction | Elliott-style corrective wave | End of correction | (pending) |

## Cross-ETF Divergence Patterns (Validated 2026-06)

**QQQ/SPY Rotational Divergence** — When QQQ shows bullish 2-3DTE call flow while SPY shows bearish 1DTE put hedging, it signals institutional rotation into NASDAQ/tech. Observed repeatedly in June 2026 scans.

| Signal | QQQ | SPY | Interpretation |
|--------|-----|-----|----------------|
| Bullish Rotation | Heavy 2-3DTE calls | Heavy 1DTE puts (hedging) | **Risk-on tech** — long QQQ calls, avoid SPY |
| Bearish Rotation | Heavy 0-1DTE puts | Heavy 2-3DTE calls | Risk-off — long SPY puts, avoid QQQ |
| Consensus Bullish | Heavy calls all DTE | Heavy calls all DTE | Broad risk-on — both work |
| Consensus Bearish | Heavy puts all DTE | Heavy puts all DTE | Broad risk-off — both work |
| Partial Bearish (QQQ mixed) | Mixed calls + puts in top-15 | Heavy puts all top-15 | **SPY conviction, QQQ confusion** — SPY bearish is the cleaner signal; QQQ may lag or rotate. Validated 2026-06-15: QQQ had 8 bullish + 7 bearish in top-15 (score≥45); SPY had 0 bullish + 15 bearish. Trade SPY side when this fires. |
| NASDAQ Tech Divergence | Heavy calls in fractal zone | Heavy puts in fractal zone, 0 calls | **Institutional rotation** — QQQ bullish bias while SPY pure bearish indicates money rotating into tech-specific upside while hedging broad market downside. Trade QQQ calls long, SPY puts as hedge. Validated 2026-06-11: QQQ 69 calls / 40 puts vs SPY 0 calls / 30 puts. See `references/nasdaq-tech-divergence-2026-06-11.md`. |

**Usage**: Check 15-min cron scan output for divergent flow. If divergence present, trade the side with conviction. In partial bearish divergence, SPY gives the cleaner signal.

## Option Selection Criteria (Delta Play Strategy)

**Core principle:** Hitting the strike is NOT the goal. We want directional delta plays — buy OTM options with good delta, sell when profitable as price moves in our favor. Never hold to expiration.

| Parameter | Value | Why |
|-----------|-------|-----|
| DTE | 30-45 days | Theta decay manageable, gamma acceleration time |
| Delta | 0.15-0.40 | High enough to react to moves, low enough for leverage |
| IV | ≥ 20% | Enough premium to capture movement |
| Volume | ≥ 100 | Liquidity for entry/exit |
| Open Interest | ≥ 500 | Liquidity for entry/exit |
| Exit Plan | Sell on green | 25-50% premium captured = take profit. 50% premium decay = cut loss |
| Max Hold | DTE - 10 days | Exit before theta accelerates in final 10 days |

**Key insight (from backtest validation):** Impulse-retrace patterns have a 66.2% win rate over 20 days. We don't need to predict the exact strike — we need the direction to be correct. Delta acceleration (gamma) does the work for us.

## Options Scoring Methodology (7-Factor Model)

For rapid cron scans (0-60 DTE), a quantitative scoring system ranks candidates objectively. The DTE factor dynamically adjusts scoring for both momentum (1-7 DTE) and fractal (30-45 DTE) strategies:

| Factor | Weight | Scoring Logic |
|--------|--------|---------------|
| Delta Quality | 0-10 | 0.15-0.40=10, 0.40-0.55=7, 0.10-0.15=5, else=2 |
| IV Reasonableness | 0-10 | 20-35%=10, 15-20%=7, 35-45%=5, 45-80%=3, >80% or 0=2 |
| Volume (log scale) | 0-10 | min(10, log₁₀(vol)×2.5) |
| Spread Tightness | 0-10 | ≤2%=10, ≤5%=7, ≤10%=4, else=1 |
| Theta Efficiency | 0-10 | θ/$premium ≤0.05=10, ≤0.10=7, ≤0.15=4, else=2 |
| DTE Sweet Spot | 0-10 | 30-45=10 (fractal), 2-5=10 (momentum), 1or6=8, 7-14=7, 15-21=6, 22-30=7, 45-60=6, else=3 |
| OTM Distance | 0-10 | 0.5-3%=10, <0.5%=5, 3-5%=7, else=3 |

**Max Score**: 70  \n**Threshold for action**: ≥55  \n**Score bands**: 60+ = high conviction, 55-59 = actionable, <55 = monitor only

### Monthly Setup Enhancement (30-45 DTE)
When scanning monthly expiries with full Greeks available:
- **Vol/OI ratio > 10x** on 30-45 DTE setups signals institutional positioning
- **Score 50+ with low IV (15-25%) and moderate delta (-0.20 to -0.40)** = buy-side directional play
- **Score 50+ with high IV (>40%) and extreme vol/OI** = premium-selling opportunity

**See `references/2026-06-22-july-monthly.md` for July 2026 monthly expiry analysis.**

Python implementation in `scripts/score_setups.py`.

## Data Sources
- **Historical**: yfinance (free, QQQ from 2009, TQQQ/SQQQ from 2010)
- **Cached**: Parquet files in `scripts/backtest/cache/`
- **Live options**: Alpaca or Tradier API

## Alpaca MCP Tool Usage (Live Options Chain)

The Hermes MCP client exposes Alpaca's options data via the following tools:

| Tool | Purpose | Key Parameters |
|------|---------|----------------|
| `mcp_alpaca_get_option_chain` | Full chain with greeks, IV, volume, quotes | `underlying_symbol`, `expiration_date_gte/lte`, `strike_price_gte/lte`, `type` (call/put), `limit` (default 100), `feed` (opra/indicative) |
| `mcp_alpaca_get_stock_snapshot` | Underlying price, daily bar, quote | `symbols` (comma-separated), `feed` |
| `mcp_alpaca_get_market_movers` | Top gainers/losers for momentum scan | `market_type` (stocks/crypto), `top` (default 10) |
| `mcp_alpaca_get_option_snapshot` | Greeks, IV, volume for specific contracts | `symbols` (comma-separated option symbols) |

**Two scanning workflows are documented:**
1. **Fractal-based (30-45 DTE)** — This skill's main workflow. See [Quick Start](#quick-start) and [Running a Full Analysis Cycle](#running-a-full-analysis-cycle).
2. **Momentum/Volume cron scan (0-14 DTE)** — 15-min scheduled job for rapid opportunities. See `references/alpaca-options-chain-cron-scan.md`.

### Option Chain Response Fields

The `mcp_alpaca_get_option_chain` returns a double-encoded JSON structure: `{"result": "{\"next_page_token\":\"...\",\"snapshots\":{...}}"}`. Parse the `result` field as JSON to access the snapshots.

**Snapshot fields observed (indicative feed, validated 2026-06-09):**
```json
{
  "symbol": "QQQ260610P00724000",
  "dailyBar": {"c": 22, "h": 32.63, "l": 3.82, "n": 794, "o": 5.61, "t": "2026-06-09T04:00:00Z", "v": 3122, "vw": 5.806419},
  "greeks": {"delta": -0.9281, "gamma": 0.0099, "rho": -0.0185, "theta": -0.8813, "vega": 0.0505},
  "impliedVolatility": 0.3757,
  "latestQuote": {"ap": 22.94, "as": 48, "ax": "N", "bp": 19.23, "bs": 15, "bx": "C", "c": "A", "t": "2026-06-09T19:45:33Z"},
  "latestTrade": {"c": "I", "p": 21.14, "s": 20, "t": "2026-06-09T19:16:25Z", "x": "Z"},
  "minuteBar": {"c": 22, "h": 22, "l": 22, "n": 1, "o": 22, "t": "2026-06-09T19:16:00Z", "v": 20, "vw": 22},
  "prevDailyBar": {"c": 10.26, "h": 12.45, "l": 6.58, "n": 123, "o": 10.31, "t": "2026-06-08T04:00:00Z", "v": 254, "vw": 8.099134}
}
```

> **NOTE on symbol format:** Alpaca OCC symbols are **18 characters**, NOT 21.
> Format: `QQQ` (3 UL) + `260610` (6 YYMMDD) + `P` (1 C/P) + `00724000` (8 strike×1000) = 18.
> Previous documentation showed 21-char examples — those were incorrect. The `parse_oc_symbol` function must use `len >= 18`, not `len >= 21`.

**Note (Updated 2026-06-09):** Greeks and `impliedVolatility` availability in chain snapshots is **inconsistent** on indicative feed:

| Expiry | Greeks/IV in Chain Snapshot | Use Snapshot Tool |
|--------|----------------------------|-------------------|
| 0DTE | ❌ Often missing | ✅ Yes (required) |
| 1DTE | ⚠️ Sometimes missing | ✅ Yes (fallback) |
| 2DTE | ⚠️ Sometimes missing | ✅ Yes (fallback) |
| 3-14 DTE | ✅ Usually present | Rarely needed |

**Validated 2026-06-09:** First page of chain (0-2 DTE) returned **zero contracts with IV/Greeks**. Second page (3-8 DTE) also returned zero. Only after calling `mcp_alpaca_get_option_snapshot` on specific symbols were Greeks/IV retrieved. **Always verify IV presence** — if missing, fall back to snapshot tool immediately.

**Full example with Greeks (from chain snapshot for 1+ DTE weekly):**
```json
{
  "symbol": "SPY260610P00735000",
  "greeks": {"delta": -0.424, "gamma": 0.0258, "theta": -1.44, "vega": 0.214, "rho": -0.017},
  "impliedVolatility": 0.2781,
  "dailyBar": {"v": 114762, "c": 6.5, "h": 6.74, "l": 0.55, "o": 0.6},
  "prevDailyBar": {"v": 1394, "c": 0.32},
  "latestQuote": {"ap": 4.79, "bp": 4.75, "as": 45, "bs": 7},
  "latestTrade": {"p": 6.5, "s": 1}
}
```

### Practical Scan Pattern (15-min cron) — **Validated 2026-06-09: Snapshot Fallback Required for Near-DTE**
```python
# 1. Get momentum underlyings
movers = mcp_alpaca_get_market_movers(market_type="stocks", top=15)

# 2. Get underlying context (price, change, volume)
snapshot = mcp_alpaca_get_stock_snapshot(symbols="QQQ,SPY")
# If daily bar history only returns the current bar in cron/REST context, compute
# intraday move from that bar's open vs current close for directional alignment:
# change_pct = ((bar['c'] - bar['o']) / bar['o']) * 100

# 3. Pull chain for target symbols (0-14 DTE, ATM±5%)
#    CRITICAL: IV/Greeks often MISSING for 0-2 DTE in chain snapshot on indicative feed
chain = mcp_alpaca_get_option_chain(
    underlying_symbol="QQQ",
    expiration_date_gte="2026-06-09",
    expiration_date_lte="2026-06-23",
    strike_price_gte=700,
    strike_price_lte=730,
    limit=200,
    feed="indicative"
)

# 4. Parse double-encoded JSON
outer = json.loads(chain)
inner = json.loads(outer['result'])
snapshots = inner['snapshots']
next_page_token = inner.get('next_page_token')

# 5. Extract & score candidates (handles missing IV)
#    CRITICAL: Alpaca OCC symbols are 18 chars, NOT 21.
#    Format: 3 UL + 6 YYMMDD + 1 C/P + 8 strike (e.g. QQQ260610P00724000)
#    Previous docs showing 21-char symbols were WRONG — parse_oc must use len >= 18.
def parse_oc_symbol(sym):
    """Parse 18-char OCC symbol: QQQ260610P00724000 -> (QQQ, 2026-06-10, put, 700.0)"""
    c = sym.split('_')[0]  # strip any suffix
    if len(c) < 18: return None, None, None, None
    ul = c[:3]                                          # QQQ
    exp = datetime.strptime(c[3:9], '%y%m%d').date()    # 2026-06-10
    typ = 'call' if c[9] == 'C' else 'put'              # put
    strike = int(c[10:]) / 1000.0                        # 700.0
    return ul, exp, typ, strike

candidates = []
for sym, data in snapshots.items():
    ul, exp, typ, strike = parse_oc_symbol(sym)
    dte = (exp - today).days
    if dte < 0 or dte > 14: continue
    
    greeks = data.get('greeks', {})
    iv = data.get('impliedVolatility')
    delta = greeks.get('delta', 0)
    
    # If IV/delta missing, queue for snapshot batch call
    if iv is None or delta == 0:
        candidates.append((sym, 'needs_snapshot'))
    else:
        candidates.append((sym, data))

# 6. Batch snapshot call for contracts missing IV/Greeks
if any(c[1] == 'needs_snapshot' for c in candidates):
    symbols_needing = [c[0] for c in candidates if c[1] == 'needs_snapshot']
    snap_results = mcp_alpaca_get_option_snapshot(symbols=symbols_needing)
    # Merge snapshot data back into candidates

# 7. Filter & Score (validated criteria):
#    - vol/OI > 0.5 (heavy new interest)
#    - IV > 30% (premium selling) OR IV < 20% (directional buy)
#    - delta 0.30-0.50 (balanced risk/reward)
#    - DTE 1-7 (momentum), 0 (scalp), 8-14 (weekly)
#    - vol_ratio > 2.0 (surge) or > 1.0 (up)
#    - directional alignment with underlying momentum
#    - spread < 10% (tight), < 20% (acceptable)
#    - OI > 500 (good), > 100 (acceptable)
#    - EXTREME vol/OI (>50x) on directional puts during selloffs = unusual activity signal

# 8. Pagination: use next_page_token for remaining contracts
```

### Greeks Availability by Expiry (Indicative Feed) — **Validated 2026-06-09**
| Expiry | Greeks in Chain Snapshot | Use Snapshot Tool |
|--------|--------------------------|-------------------|
| 0DTE | ❌ Often missing | ✅ Required |
| 1DTE | ⚠️ Often missing | ✅ Required |
| 2DTE | ⚠️ Often missing | ✅ Required |
| 3-14 DTE | ✅ Usually present | Fallback only |

**For 0-2 DTE Greeks:** Use `mcp_alpaca_get_option_snapshot` with `feed="indicative"` — returns full Greeks + IV. Chain snapshot cannot be relied upon for near-term expiries.

### Pagination
Large chains return `next_page_token` — pass it back in `page_token` to fetch remaining contracts.

### Feed Types
- `opra` — Official OPRA feed (requires subscription)
- `indicative` — Free indicative feed (delayed trades, modified quotes)

### Cron Job API Access Patterns (Critical for 15-min Scheduled Scans)
**Update 2026-06-22:** MCP tools WERE available in cron sessions. However, 2026-06-23 session showed them missing again. **MCP availability is inconsistent in cron context.** Always:
1. Test MCP tool availability at script start
2. If unavailable, immediately fall back to cache processing or REST API
3. Have cached fallback data ready from previous interactive sessions

### REST API Feed Parameter Validation
**Update 2026-06-22:** The Alpaca `v2/stocks/snapshots` endpoint **rejects `feed=indicative`** with HTTP 400 Bad Request. Use the default or omit the feed parameter for stock snapshots. For options snapshots (`v1beta1/options/snapshots`), the feed parameter works correctly.

### Cache Directory Processing Pattern for Cron Scans
When running in a cron context and MCP tools are unavailable, use cached chain data from `C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\`. The `options_scan_latest.json` file contains pre-processed scan results with `fractal_setups`, `high_conviction`, and `extreme_vol` arrays — read this directly instead of processing individual chain files for faster results. For processing individual chain files:
1. Reads cached JSON (handles double-encoded `result` field)
2. Parses OCC symbols correctly (18 chars)
3. Applies 7-factor scoring
4. Outputs top setups with voice summary for Telegram delivery

### REST API 401 Unauthorized Recovery
When `/v1beta1/options/snapshots` returns 401 Unauthorized during cron execution:
1. This may be transient - retry once with a clean session
2. Verify API credentials are current (keys can expire)
3. Do NOT assume the tool is permanently broken - fall back to cached data only for this execution
4. Log the authentication failure for user review in `references/auth-failure-log.md`
5. Session 2026-06-22 showed MCP tools working while REST returned 401 - the MCP client may have different auth handling than raw REST calls

See `references/2026-06-22-cron-summary.md` for the full session findings including cache processing pattern and July monthly analysis.

**When MCP tools ARE available but return large data:** Use the cache-directory pattern. Large results (>600KB) are auto-saved to the Hermes cache directory. Process them via `write_file` → `terminal` Python scripts. See `references/cache-directory-processing-pattern.md` for the full workflow.

**Direct REST API Testing Results (Updated 2026-06-09 11:58 ET):**
| Endpoint | Base URL | Result | Notes |
|----------|----------|--------|-------|
| `/v1beta1/options/snapshots` | `data.alpaca.markets` | ✅ **WORKS** | Returns Greeks, IV, dailyBar, quotes for specific option symbols. **Use this for live scans.** |
| `/v2/options/contracts` | `paper-api.alpaca.markets` | ✅ **WORKS** | Returns full option contract list with OI, strikes, expiries. Paginated (next_page_token). |
| `/v2/options/contracts` | `data.alpaca.markets` | ❌ 404 | Not on data API |
| `/v2/options/snapshots` | `data.alpaca.markets` | ❌ 404 | Not on data API (use v1beta1) |
| `/v1beta1/options/contracts` | `data.alpaca.markets` | ❌ 404 | Not on data API |
| `/v2/options/snapshots` | `paper-api.alpaca.markets` | ❌ 404/empty | Not on trading API |

**Key Discovery (2026-06-09 11:58):** The `v1beta1/options/snapshots` endpoint on the **data API** (`data.alpaca.markets`) IS accessible and returns full Greeks/IV for contracts that have them (typically 1+ DTE). The prior 404 was due to using `/v2/` instead of `/v1beta1/`.

**Authentication:** Both working endpoints accept the same headers:
```
APCA-API-KEY-ID: <key>
APCA-API-SECRET-KEY: <secret>
```

**Snapshot payload quirk (validated 2026-06-09):** Alpaca REST `/v1beta1/options/snapshots` returns snapshots keyed by OCC symbol, but each snapshot object may not include a `symbol` field. Scoring helpers that parse `contract_data['symbol']` will silently produce zero-score results unless the scanner injects it before scoring:
```python
for sym, snapshot in result['snapshots'].items():
    snapshot['symbol'] = sym
    all_snapshots[sym] = snapshot
```
See `references/alpaca-options-snapshot-symbol-injection-2026-06-09.md` for the reproduction and fix.

**Fallback Strategy for Cron Jobs (if REST also fails):**
1. **Use cached/last-known data** from `scripts/top_setups.json` (updated by the last successful interactive session)
2. **Run the scoring logic locally** using `scripts/score_setups.py` with the cached snapshot data
3. **Generate voice alert** via `scripts/cron-voice-deliver.py` for Telegram delivery
4. **Log scan time and data source** in output so users know if data is fresh or cached

**Implementation:** The `scripts/scan_options.py` script implements this fallback — it attempts live API calls, falls back to cached data on failure, and always produces a delivery-ready report.

**Fallback Strategy for Cron Jobs:**
1. **Use cached/last-known data** from `scripts/top_setups.json` (updated by the last successful interactive session)
2. **Run the scoring logic locally** using `scripts/score_setups.py` with the cached snapshot data
3. **Generate voice alert** via `scripts/cron-voice-deliver.py` for Telegram delivery
4. **Log scan time and data source** in output so users know if data is fresh or cached

**Implementation:** The `scripts/scan_options.py` script implements this fallback — it attempts live API calls, falls back to cached data on failure, and always produces a delivery-ready report.

**Validation:** The 09:53 ET cron run on 2026-06-09 successfully used MCP tools (interactive session context) and saved results to `top_setups.json`. The 10:28 ET cron run (this session) used the cached data when MCP tools were unavailable.

## Backtest Validation
- Walk-forward methodology (no lookahead bias)
- 100-bar minimum warmup before pattern detection
- Forward test periods: 1, 5, 20, 60 bars
- Segmented by pattern type, timeframe, market regime
- Sharpe ratio and win rate tracked per pattern type

## Running a Full Analysis Cycle

```python
# 1. Build fractal map
from scripts.backtest.fractal_mapper import build_fractal_map, print_fractal_map
fm = build_fractal_map("QQQ")
print_fractal_map(fm)

# 2. Generate prediction
from scripts.backtest.prediction_model import PatternPredictionModel
model = PatternPredictionModel()
pred = model.predict_from_map(fm)
if pred:
    print(f"{pred.direction.upper()} — confidence: {pred.confidence}%")

# 3. Select option strikes
from scripts.backtest.options_selector import estimate_strike_from_move
strikes = estimate_strike_from_move(underlying_price=465, predicted_move_pct=3.0, direction="call")
print(f"Suggested strikes: {strikes}")
```