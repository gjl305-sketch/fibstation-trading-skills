---
name: options-momentum-strategy
description: Options momentum strategy for buying calls on strong directional moves. Focus on 50M-300M float stocks with high IV and liquidity.
tags: [trading, options, momentum, calls, greeks]
---

# Options Momentum Strategy

## Core Principle
**Buy calls on strong momentum moves.** You don't need the stock to reach the strike — just a strong directional move in your favor.

## Stock Filters
- **Float**: 50M-300M shares (ideal range) OR mega-caps ($200+ stocks with strong momentum)
- **Price**: $5-$600 (covers both small caps and mega-caps like AMD/NVDA)
- **Momentum**: 3%+ move with 2x+ volume (lowered from 5%/3x for mega-caps)
- **Catalyst**: Clear news or technical breakout (V-shape recovery, support bounce)
- **Avoid**: Extremely low float (<50M) — options chain too thin, spreads too wide

## Options Filters (User-Specified 2026-06-09, Updated 2026-06-12)
- **DTE**: 35-60 days until expiration (sweet spot for gamma + time to develop)
- **Strike**: Slightly OTM calls (3-8% above spot for mega-caps, 1-5% for small caps)
- **Delta**: 0.35-0.55 (lowered from 0.45-0.65 — slightly OTM is fine for momentum)
- **Gamma**: HIGH — critical for explosive upside as stock moves
- **Vega**: HIGH — critical for benefiting from IV expansion during the move
- **Theta**: Negative (time decay) — manage by taking profits aggressively
- **IV Rank**: 70%+ preferred (lowered from 80% — mega-caps often have 25-80% IV)
- **Liquidity**: 50+ Open Interest, 10+ daily volume on the contract (lowered for mega-caps)

## Greeks Breakdown (Why Each Matters)
- **Delta (0.45-0.65)**: How much option moves per $1 in stock. 0.55 delta = option moves ~$0.55 per $1 stock move. This is your directional exposure.
- **Gamma**: How FAST delta changes. High gamma = delta increases quickly as stock moves in your favor. This is what gives explosive upside. Gamma is highest ATM and near expiration.
- **Vega**: Sensitivity to IV changes. High vega = you benefit when IV expands during the momentum move. This is often 30-50% of the option's gain.
- **Theta**: Time decay cost. Every day the option loses value. This is why you take profits at +60-120% — don't hold for eternity.

## Entry Rules
1. Stock shows strong momentum (5%+ move)
2. Volume confirms (3x+ average)
3. Float is in ideal range (50M-300M)
4. Options have sufficient liquidity (OI > 500, Vol > 200)
5. IV is elevated (80%+)
6. DTE is 45-60 days
7. Delta is 0.45-0.65
8. Verify Greeks with broker before entry (Alpaca free feed may not have Greeks — use Black-Scholes calc or Tradier)

## Risk Management
- **Stop Loss**: -25% to -30% on option
- **Target 1**: +60% (sell 50%)
- **Target 2**: +100% (trail stop)
- **Target 3**: +120% (exit remainder)
- **Max Loss**: Never hold into final 30 days before expiration
- **Position Size**: Max 2-3% of portfolio per contract
  - Small caps ($5-$50 stocks): $200-500 per contract
  - Mega-caps ($200+ stocks): $2,000-5,000 per contract
  - Scale by premium, not by contract count

## Greeks Analysis
- **Delta**: 0.45-0.65 for directional exposure
- **Gamma**: Higher = faster delta increase on move
- **Vega**: Higher = more benefit from IV expansion
- **Theta**: Negative (time decay) — manage by taking profits

## Entry Checklist
- [ ] Stock momentum confirmed (3%+ for mega-caps, 5%+ for small caps)
- [ ] Volume spike confirmed (2x+ for mega-caps, 3x+ for small caps)
- [ ] Float in ideal range OR mega-cap with strong momentum
- [ ] Options liquidity verified (OI > 50, Vol > 10 for mega-caps; OI > 500, Vol > 200 for small caps)
- [ ] IV elevated (70%+ for small caps, 25%+ acceptable for mega-caps)
- [ ] DTE appropriate (35-60 days)
- [ ] Delta in range (0.35-0.55)
- [ ] Bid/ask spread < 15%
- [ ] Catalyst identified (V-shape recovery, technical breakout, news)

## Files
- **v3 scanner**: `options-momentum-scanner-v3.py` in `C:/Users/germi/AppData/Local/hermes/scripts/` — full options analysis with Greeks, DTE, IV, liquidity metrics, entry/exit plans. Run via `C:/Users/germi/.venv/Scripts/python.exe options-momentum-scanner-v3.py`. Produces 8 quality setups with 3 expiration options each.
- **Original scanner**: `C:/Users/germi/hermes-trading/scripts/options_scanner.py` (requires `alpaca-py` in venv, basic Greeks filter only)
- Prompt/spec: `C:/Users/germi/hermes-trading/prompts/options-scanner.md`
- Rules: `options-trading-rules.json`
- Cron: `options-momentum-scanner` (every 5 min, 9AM-4PM ET)
- **Primary workflow**: Use Alpaca MCP tools directly (see fallback section below) — more reliable than Python scanner
- Skill: `options-momentum-strategy`

## Scanner Notes
- Alpaca free data feed does NOT include Greeks (only indicative quotes)
- Tradier API has Greeks but requires valid token (may 401 after hours)
- Scanner v3 was never created — use Alpaca MCP tools directly (proven reliable)
- Always verify calculated Greeks with broker before large entries

## ⚠️ Alpaca MCP Options API Quirks (Discovered 2026-06-12)

**Feed parameter:**
- `option_snapshot(feed="opra")` → REJECTED with "HTTP error 403: Forbidden - OPRA agreement is not signed"
- `option_snapshot(feed="iex")` → REJECTED with "invalid option feed: iex"
- `option_snapshot()` with no feed → works (uses default feed)
- `option_snapshot(feed="indicative")` → works but MCP server rate-limits after ~5 calls
- **Always use `feed="indicative"`** — OPRA requires a signed data agreement

**Rate limiting (CRITICAL):**
- After 5-7 rapid `option_snapshot` calls, the MCP server becomes unreachable
- Error: "MCP server 'alpaca' is unreachable after 3 consecutive failures"
- Cooldown: ~50 seconds before retry
- **Workaround**: Batch requests (4-5 symbols per call), wait between batches

**Response sizes:**
- `get_option_contracts` returns massive responses (200KB+) for broad queries
- `get_option_snapshot` returns 20-50KB per call with 4-5 symbols
- **Always narrow queries**: specific symbols, specific strike ranges, specific date ranges

**Symbols with no qualifying options (common):**
- Some stocks (e.g., NVDA at $205) may have zero OTM calls in the 14-60 DTE range due to strike spacing
- NOK options may appear in a different batch query than other symbols
- **Always scan 5+ candidates** to ensure you find quality setups
- If a symbol returns 0 results, move to the next candidate — don't force a trade

**Best workflow (proven — updated 2026-06-12):**
1. `get_market_movers` + `get_most_active_stocks` → identify 2-3 stocks with both momentum AND volume
2. `get_stock_snapshot` for those symbols → get current price + prev close for change calculation
3. `get_option_contracts(underlying_symbols=...)` with narrow filters → find OTM call contract symbols
4. Filter by DTE (14-60), strike > spot (OTM), OI > 100
5. `get_option_snapshot(feed="indicative")` for 4-5 specific contract symbols → get Greeks, IV, quotes
6. Parse and rank by score (delta sweet spot, IV, volume, spread)

## ⚠️ Scanner Fallback: Alpaca MCP Tools (WORKING — 2026-06-12)

When the Python scanner fails (missing script, $0.00 price bug, missing deps), use Alpaca MCP tools directly:

**Step 1: Multi-Source Momentum Identification (Best Practice)**
Use TWO data sources simultaneously for better candidate selection:
```
get_market_movers(market_type="stocks", top=15)   → biggest % gainers/losers
get_most_active_stocks(by="volume", top=15)       → highest volume stocks
```
- Cross-reference: stocks in BOTH lists have momentum + liquidity
- Also get snapshots for combined list: `get_stock_snapshot(symbols="INTC,NOK,AAL,...")`
- Calculate daily change from `prevDailyBar.c` → `dailyBar.c`
- Filter for 3%+ daily movers

**Step 2: Get option chain for top candidates**
```
get_option_contracts(
  underlying_symbols="INTC,NOK,AAL",  # plural! batch multiple symbols
  expiration_date_gte="2026-06-19",
  expiration_date_lte="2026-08-07",
  limit=500
)
```
- Filter OTM calls (strike > spot), 14-60 DTE, OI > 100
- Some symbols may have zero qualifying contracts — scan 5+ candidates to ensure hits
- `get_option_contracts` with `underlying_symbols` (plural) batches multiple symbols in one call

**Step 3: Get Greeks via snapshots for top picks**
```
get_option_snapshot(symbols="INTC260626C00130000,NOK260702C00016000,...", feed="indicative")
```
- **OPRA feed requires signed agreement** — `feed="opra"` returns 403. Always use `feed="indicative"` or omit feed param
- Batch 4-5 symbols per call to avoid rate limits

**Step 4: Parse and filter**
- Filter for 14-60 DTE (or nearest available)
- Filter for Delta 0.30-0.55 (sweet spot for momentum)
- Filter for IV > 50% (lowered from 70% for broader coverage)
- Check bid/ask spread < 15%
- Rank by combined score (delta proximity + IV + volume + OI + spread)

**Key MCP Tool Differences:**
- `get_option_contracts` — lists contracts, supports `underlying_symbols` for batch queries, returns OI/expiry/strike but NOT Greeks
- `get_option_chain` — returns snapshots with greeks/IV/quotes for specific strike/expiry ranges
- `get_option_snapshot` — returns full snapshot with Greeks for specific contract symbols

## Mega-Cap Options Adjustments (AMD, NVDA, TSLA, QQQ)

When scanning mega-caps ($200+ stocks):
- **Premiums are higher**: Expect $20-$60 per contract ($2,000-$6,000 per lot)
- **IV is often lower**: 25-80% vs 100%+ for small caps — still tradeable
- **Liquidity is excellent**: Tight spreads, high OI, easy fills
- **Position sizing**: Scale by premium — $2,000-5,000 per contract is normal
- **DTE can be shorter**: 35-50 days works for mega-caps (faster moves)
- **Strike selection**: 3-8% OTM is ideal for momentum continuation plays

## Canonical Risk Parameters (2026-07-25)

> **Strategy revision (2026-07-25):** Continuous top-10 monitoring, top-5 rotation,
> 10% fixed trailing stop, 30% hard profit target, ratchets for profit taking only.

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (TradingView screener) |
| Entry | Only buy current top 5 |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on ALL 10 stocks (top 5 + watchlist 6-10) |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **10% fixed (never changes)** | Replaces ATR-based stops |
| Hard profit target | **30%** | Sell full position if hit |
| Ratchet (profit taking ONLY) | +8% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +15% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +23% → partial | Does NOT move the stop |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | Only during regular market hours |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |
## Integration
- Scanner finds momentum stocks (TradingView API)
- Filter for options eligibility (float 50M-300M OR mega-cap, volume, IV)
- **Fallback**: If scanner fails, use Alpaca MCP `get_option_chain` directly (see `references/alpaca-options-mcp-workflow.md`)
- Calculate or fetch Greeks (MCP includes them automatically)
- Verify liquidity (OI > 50 for mega-caps, OI > 500 for small caps)
- Enter with proper position sizing (2-3% of portfolio per contract)
- Monitor and exit based on targets (+60% to +120%)
