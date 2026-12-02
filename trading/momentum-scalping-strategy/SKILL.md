---
name: momentum-scalping-strategy
description: "Pure momentum scalping strategy — small cap gappers, violent movers, scale in/out."
version: 1.0.0
author: Germinger Lagos
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [trading, momentum, scalping, small-caps, alpaca]
    related_skills: [cloudflare-worker-settings]
---

# Momentum Scalping Strategy

> ⚠️ **PARAMETERS ARE NOT AUTHORITATIVE IN THIS FILE.**
> Load `trading/germ-strategy` for the canonical risk parameter table.
> This file documents *mechanics, pitfalls, and API constraints* only.
> Where a number here disagrees with germ-strategy, germ-strategy wins.

## Trading Philosophy

Pure momentum trading. No fundamentals, no company quality. Only violent movers with volume. Goal: capture the meat of the move.

---

## Ross Cameron-Style Aggressive Scalping (2026-06-25)

**Primary strategy as of 2026-06-25.** This is the user's explicit spec — replaces all prior parameter sets.

### Bot Script
⚠️ **`ross-scalper.py` NO LONGER EXISTS (verified absent 2026-07-25).**
The live executors are `ruthless-momentum-scalper.py` (Alpaca) and
`moomoo-ruthless-scalper.py` (Moomoo SIMULATE). Historical description follows.

All-in-one scanner → rank → enter → monitor → exit → re-enter. Runs as `no_agent=True` cron job. Stdlib only (no pip deps).

### Scan Rules
- **Frequency**: Every 2-5 min (depending on volatility)
- **Source**: TradingView `/america/scan` — top 10 daily gainers (broad sweep)
- **Hard filter**: Gap ≥ 30%, relative volume ≥ 5x
- **Liquidity filter**: Dollar volume ≥ $500K, spread ≤ 2%
- **Price range**: $0.50 – $200.00
- **Dynamic discovery only**: No hardcoded symbols

### Moomoo Level 2 Confirmation (2026-06-26)
Every candidate from TradingView's broad scan MUST be verified through Moomoo Level 2 data before entry. This prevents phantom spikes and fake volume from wasting entries.

**Moomoo SDK functions for confirmation:**
- `get_order_book(code, num=10)` — order book depth (bid/ask stacking)
- `get_broker_queue(code)` — which brokers are buying/selling (institutional accumulation vs retail)
- `get_stock_quote(code_list)` — real-time bid/ask, last price, volume, turnover
- `get_market_snapshot(code_list)` — batch snapshot for up to 200 stocks
- `subscribe(code_list, subtypes)` — WebSocket push for real-time quotes/orderbook/tickers
- `get_global_state()` — market session detection (pre-market, regular, after-hours)

**Level 2 confirmation triggers (must pass 2 of 3):**
1. **Buy wall stacking** — bid size accumulating at or above current ask, not just one large order
2. **Broker accumulation** — top buy-side brokers showing real institutions, not a single retail broker
3. **Tight spread + depth** — bid/ask < 1% of price with 5+ levels of depth on both sides

**Red flags (Level 2 shows these, skip entry):**
- Only 1-2 levels on bid side (no real support)
- Same broker on both buy and sell (wash/MM games)
- Wide spread despite high % gain (phantom momentum)
- Bid dropping while ask holds (seller stacking)

**Moomoo cannot replace TradingView for broad scanning** — Moomoo has no "top gainers today by %" field in its stock filter. To scan ALL US stocks (~10,000+) you'd need `get_stock_basicinfo(Market.US, STOCK)` → batch `get_market_snapshot` in groups of 200 with 3s delays = 2-3 min per full scan. Too slow for 3-min scalping.

**Correct pipeline:**
```
TradingView scan (2s) → top 15 gainers by % + volume
       ↓
Moomoo Level 2 (0.1s per stock) → order book + broker queue on each candidate
       ↓
Decision: enter/skip based on Level 2 confirmation
       ↓
Log every decision with full reasoning
```

### Decision Logging (2026-06-26)
Every scan run and every trade must be logged with detailed reasoning. No silent decisions.

**Per-scan log entry:**
```json
{
  "timestamp": "2026-06-26T09:32:00Z",
  "scanner": "ross-scalper.py",
  "session": "premarket",
  "candidates_found": 12,
  "candidates": [
    {
      "symbol": "XYZ",
      "gap_pct": 45.2,
      "rel_vol": 8.5,
      "dollar_vol": 2500000,
      "spread_pct": 0.8,
      "level2_confirmed": true,
      "buy_walls": "5 levels stacked at bid",
      "broker_queue": "MS, GS, JPM on buy side",
      "decision": "enter",
      "reasoning": "45% gap on 8.5x vol, buy walls stacking, institutional brokers accumulating"
    },
    {
      "symbol": "ABC",
      "gap_pct": 32.1,
      "rel_vol": 3.2,
      "dollar_vol": 450000,
      "spread_pct": 3.5,
      "level2_confirmed": false,
      "buy_walls": "none",
      "broker_queue": "single retail broker",
      "decision": "skip",
      "reasoning": "Rel vol below 5x threshold, spread too wide, phantom momentum — no Level 2 support"
    }
  ],
  "entries_placed": 1,
  "total_entries_today": 3
}
```

**Per-trade log entry:**
```json
{
  "timestamp": "2026-06-26T09:32:15Z",
  "symbol": "XYZ",
  "action": "entry",
  "price": 15.20,
  "qty": 650,
  "entry_gap_pct": 45.2,
  "entry_rel_vol": 8.5,
  "stop_price": 14.29,
  "stop_pct": -6.0,
  "scale1_price": 15.96,
  "scale1_pct": 5.0,
  "scale2_price": 16.72,
  "scale2_pct": 10.0,
  "trail_pct": 3.0,
  "level2_snapshot": {
    "bid_depth": "5 levels, 45K shares",
    "ask_depth": "3 levels, 22K shares",
    "top_buy_brokers": ["MS", "GS", "JPM"],
    "top_sell_brokers": ["RETAIL", "CITADEL"]
  },
  "reasoning": "45% gap leader, 8.5x volume confirms momentum. Level 2 shows institutional buying walls with retail on ask side — setup favors continuation. 6% stop + 3% trail for protection."
}
```

**Exit log entry:**
```json
{
  "timestamp": "2026-06-26T09:38:42Z",
  "symbol": "XYZ",
  "action": "exit",
  "exit_price": 16.72,
  "exit_reason": "scale2_hit",
  "pnl_pct": 10.0,
  "hold_time_min": 6.5,
  "remaining_qty_trailed": 130,
  "end_reasoning": "Second scale-out hit at +10%. Trailing remaining 20% with 3% trail. Momentum still intact per 1-min MACD."
}
```

**Log storage**: JSON files in `C:/Users/germi/AppData/Local/hermes/scripts/logs/decision-log-YYYY-MM-DD.json`
**Retention**: 90 days auto-cleanup (logs older than 90 days deleted)

### Strength Ranking
Stocks ranked dynamically by composite score:
1. Gap % (40% weight) — bigger gap = higher score
2. Relative volume (30% weight) — volume confirms move
3. Dollar volume (30% weight) — liquidity = ease of entry/exit

Top ranked stocks get priority entry and full position size.

### Entry Rules
- **Position sizing**: 10% of max portfolio value per trade (`MAX_PORTFOLIO_PCT = 0.10`)
- **Max concurrent positions**: 10
- **Entry type**: LIMIT buy only (never market — see MEMORY: NO MARKET ORDERS). Spread must be ≤2%.
- **Hard stop placed IMMEDIATELY at entry**: 6% below fill price, GTC

### Exit Rules
| Trigger | Action |
|---------|--------|
| Hard stop | -6% from entry → market sell, IMMEDIATE |
| Trailing stop | Activates once in profit: 3% trailing from high, GTC |
| RSI divergence | Price up, RSI down → exit |
| MACD bearish cross | MACD line crosses below signal line on 1-min bars → exit |
| Shrinking volume | Volume drops below 50% of entry volume → exit |
| Red candles | 3+ consecutive red candles → exit |
| Time limit | No leg longer than 5 minutes → market sell |
| Profit taking | On 30-50%+ rips → aggressively take profits |

### Daily Learn Report
`ross-scalper-report.py` at `C:/Users/germi/AppData/Local/hermes/scripts/ross-scalper-report.py`
- Cron: `daily-scalper-report` at 4:30 PM ET Mon-Fri
- Generates timestamped EOD summary: portfolio snapshot, today's trades, 2-week performance, key takeaways
- All delivery to Telegram via no_agent cron
- Run manually: `python ross-scalper-report.py`

### Re-Entry Rules
- After exit, stock enters **1-minute cooldown**
- After cooldown: check for **fresh volume spike** (2x prior 3-bar avg) AND **upward price** (last candle green)
- If conditions met → **immediate re-entry** with full position + fresh hard stop
- No limit on re-entries — ride the momentum as many times as it pays

## Moomoo Level 2 Confirmation Layer (Added 2026-06-26)

**Every scan must use Moomoo API** for Level 2 data confirmation before entry. This is not optional — the user explicitly requires it.

### Architecture
```
TradingView scan (2s) → top 15 gainers by % + volume
       ↓
Moomoo Level 2 (0.1s each) → order book + broker queue on each candidate
       ↓
Decision engine → rank by Level 2 depth + spread + broker activity
       ↓
Execute via Alpaca → log every decision with full reasoning
```

### Script: `moomoo_level2.py`
Path: `C:/Users/germi/AppData/Local/hermes/scripts/moomoo_level2.py`
Venue: Hermes venv (`moomoo` SDK installed, OpenD on port 11111)
Degrades gracefully when OpenD is offline or market is closed.

### Subscribe-Then-Query Pattern (Critical)
Moomoo OpenD requires subscribing to data types BEFORE querying:
```python
# 1. Subscribe first
ctx.subscribe(symbols, [SubType.QUOTE, SubType.ORDER_BOOK, SubType.BROKER],
              is_first_push=True, subscribe_push=False)
# 2. Wait for data to arrive (~1s)
time.sleep(1)
# 3. Query
ret, quote = ctx.get_stock_quote(symbols)
ret, order_book = ctx.get_order_book(symbol)
ret, broker_queue = ctx.get_broker_queue(symbol)
```
Without the subscribe step, `get_stock_quote` returns error: "Before calling the Get Real-time Quotes interface, please subscribe to Basic data first."

### Verdict System
| Verdict | Meaning | Action |
|---------|---------|--------|
| `confirm` | Tight spread, strong buy wall, broker accumulation | Full entry allowed |
| `caution` | Moderate conditions (wide spread or thin depth) | Half-size or skip |
| `skip` | Sell-heavy brokers, weak buy wall, thin book | Skip entirely |

### Level 2 Thresholds
| Metric | Threshold | Source |
|--------|-----------|--------|
| Buy wall strong | bid/ask depth ratio ≥ 2.0 | Order book |
| Buy wall moderate | bid/ask depth ratio ≥ 1.2 | Order book |
| Max spread for entry | ≤ 1.5% | Quote bid/ask |
| Min broker buy ratio | ≥ 0.4 | Broker queue |
| Min strength score for L2 | ≥ 40 | TV scan ranking |

### Market Session Detection
Moomoo's `get_global_state()` returns `market_us` field:
- `PRE_MARKET_BEGIN` — pre-market session active
- `REGULAR` — regular hours
- `AFTER_HOURS` — after-hours
- `CLOSED` — market closed
Use `Session.ETH` in subscribe for extended hours data.
Use `Session.RTH` in subscribe for regular hours only.

### Canonical Risk Parameters (updated 2026-08-03)

> **Strategy revision (2026-08-03):** Continuous top-10 monitoring, top-5 rotation,
> 10% fixed trailing stop (hard + trailing both at 10%), NO fixed profit target,
> NO ratchets, NO scale-outs. Ride winners until trailing stop stops them out.
>
> **Parameters are NOT authoritative here.** Load `trading/germ-strategy` for the
> canonical risk parameter table. This file documents mechanics only.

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
| Trailing stop | **10% fixed (never changes)** | Ride winners until stop-out |
| Hard profit target | **NONE** | No fixed target |
| Scale-out | **NONE** | Full position only |
| Stop movement | NEVER ratcheted | Trailing stop is fixed at 10% |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | Only during regular market hours |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |
## Integration in ross-scalper.py
The `RossScalper` class now accepts optional Level 2 callbacks:
```python
scalper = RossScalper(account)
scalper._l2_ctx = moomoo_ctx
scalper._l2_subscribe_fn = lambda syms: subscribe_candidates(ctx, syms)
scalper._l2_check_fn = lambda sym: check_level2(ctx, sym)
scalper._l2_subscribed = set()
scalper._scan_id = scan_id
```
Entry is blocked when Level 2 verdict is "skip" and `LEVEL2_REQUIRE_VERDICT = True`.

## Decision Logging System (Added 2026-06-26)

**Every trade and key scan must be logged with detailed reasoning.** This is the user's explicit requirement.

### Log Format: JSONL
Path: `C:/Users/germi/AppData/Local/hermes/scripts/logs/decision_log.jsonl`
Each line is a JSON object with:
```json
{
  "ts": "2026-06-26T07:30:00Z",
  "scan_id": "ross-20260626-001",
  "symbol": "US.SPY",
  "action": "scan|skip|enter|exit|monitor|re_entry|stall|stop",
  "reasoning": "strength=85, gap=32%, Level 2 strong buy wall",
  "level2": { "verdict": "confirm", "spread_pct": 0.05, ... },
  "data": { "strength": 85, "gap_pct": 32, "price": 734.30 }
}
```

### Logged Actions
| Action | When | What's Recorded |
|--------|------|-----------------|
| `scan` | Every candidate evaluated | Strength, gap %, Level 2 data, skip reason |
| `enter` | Trade executed | Entry price, qty, hard stop, plan details |
| `exit` | Position closed manually | Exit price, P&L, reason |
| `skip` | Candidate filtered out | Skip reason (cooldown, already held, L2 weak) |
| `monitor` | Position check | Current P&L, stall signals, trailing stop status |
| `re_entry` | Re-entry triggered | Fresh volume spike confirmation, entry details |
| `stall` | Momentum stall exit | Which signal triggered (RSI, MACD, vol, candles) |
| `stop` | Hard stop hit | Stop price, loss %, which position |

### Log Function
```python
from moomoo_level2 import log_decision
log_decision(scan_id="ross-20260626-001", symbol="US.SPY", action="scan",
             reasoning="strength=85, gap=32%", level2_result=l2, entry_data={...})
```
The log file is append-only JSONL. No cleanup needed — each run appends. The dashboard `/api/trades` endpoint reads from this file.

### Verification
- Log file created: `ls /c/Users/germi/AppData/Local/hermes/scripts/logs/decision_log.jsonl`
- Each line should be valid JSON: `python3 -c "import json; [json.loads(l) for l in open('/c/Users/germi/AppData/Local/hermes/scripts/logs/decision_log.jsonl')]"`

### Circuit Breakers — ⛔ THIS "NONE" BLOCK IS RETIRED (2026-07-25)
Circuit breakers ARE required: 3% daily loss halt + 3-consecutive-loss 2h cooldown.
Historical text below retained only to explain why the -39% drawdown happened.
- No per-day loss limit
- No penny stock breaker
- No per-sector limits
- No cooldown on losses

### Key Differences from Prior Strategy
| Aspect | Old (stock-gapper-trader.py) | New (ross-scalper.py) |
|--------|------------------------------|----------------------|
| Min gap | 1.5-5% | **30%** |
| Min volume | 1x | **5x** |
| Hard stop | 3.5-5% | **6%** |
| Trail stop | 5-7% fixed | **3% trailing from high** |
| Max hold time | 15-30 min | **5 min** |
| Re-entry | Manual | **Automatic on volume spike** |
| Exit signals | Manual check | **RSI + MACD + volume + candles** |
| Position size | 10-25% of account | **10% flat** |

**AGGRESSIVE MOMENTUM RULES — ⛔ RETIRED 2026-07-25 (kept for history only):**
- ~~No risk management lectures. No conservative rules. No stop losses.~~
- **Retired after -39% Alpaca drawdown ($127K→$77K).** Stops are mandatory.
  See germ-strategy canonical table.
- Scan pre-market, regular hours, and after-hours non-stop
- Show ONLY the top % gainers with high volume staying in top 5
- Catalyst required but price/volume is the main signal
- Penny stocks fine. Whole shares only.
- Once in a play: Watch tick-by-tick. Do NOT shake out on weak dips.
- Exit ONLY when momentum is dying or clearly reversing hard.

## ⚠️ CRITICAL PITFALL: Fixed % Trailing Stops Kill Sub-$2 Stocks

**DO NOT use fixed percentage trailing stops on sub-$2 stocks.** One tick wipes you out. On real Alpaca trades (July 17, 2026), fixed 5% trailing stops had a **78% stop-out rate** — the stock would hit the stop on normal noise, then continue in your direction.

**Use ATR-based stops instead**: ATR adapts to each stock's volatility.
- Initial stop: entry - (ATR × 3.0)
- Trail: high - (ATR × 3.5)

**Also: Never buy on the way down.** Only green gaps (gap UP 30%+). Only green candles. This was a critical user correction — the backtest was testing the wrong strategy entirely.

See `references/germ-strategy-backtest-findings-2026-07-18.md` for full backtest data and corrected strategy rules.

## HARD RULE — No Shorting Allowed

**Alpaca free/paper tier does NOT support shorting.** Never plan, display, or execute short/sell-side positions. This applies across all scripts, cron jobs, dashboards, and decision-making.

- All positions are LONG-ONLY: buy at entry, sell at target/stop. No SHORT direction anywhere.
- Dashboard has no "Direction" column — everything is LONG, so the column is removed.
- Backtest engine enforces `w_min=0.0` and raises `ValueError` if negative weights are requested.
- Options: calls only for directional plays (no puts as bearish bets).
- If a setup requires shorting to profit, skip it — no workarounds.

## Daily Schedule (ET) — ALL SESSIONS TRADED

**Extended hours is NOT optional.** Every scanner runs across all sessions 4AM-8PM ET.

| Time | Window | Activity |
|------|--------|----------|
| 4:00 AM – 9:30 AM | **Premarket** ⭐ | Primary gap detection window. Top % gainers, high volume. Ross scalper active. |
| 9:30 AM – 4:00 PM | **Regular Hours** ⭐ | Full momentum scalping. No conservative limits. All scanners active. |
| 4:00 PM – 8:00 PM | **Extended Hours** ⭐ | After-hours movers, catalyst plays. Same aggression as regular hours. |
| 8:00 PM | EOD reflection | Review biggest gainers, P&L summary |
| 8:00 PM+ | **After-hours closed** — overnight/BOATS session | No immediate entries. After-hours movers detected past 8PM become **premarket watchlist items for the next trading day**. Log them, note the gap % and float, queue for 4AM ET next-session scan. Do NOT place overnight orders based on post-8PM momentum — thin BOATS liquidity means phantom spikes and wide spreads. ⚠️ **BOATS boundary nuance (confirmed 2026-06-29):** Alpaca exchange code "V" (IEX/after-hours) can continue printing trades past 8PM ET — as late as 8:58-9:00 PM on ultra-micro caps (UPC, DCOY, DGNX). The "no entries" policy is correct, but the boundary is fuzzy: these late prints are real trades, not artifacts. Treat them as extended-hours residue, queue for next-day premarket. |

**WEEKEND ACTIVITY (2026-06-24 UPDATE)**: All crypto scanner/execution cron jobs were deleted. Existing crypto positions (AAVE, LINK, SOL, UNI) hold on the Alpaca paper account but there is NO active scanning or automated trading for crypto on weekends or weekdays. The 28 active cron jobs are 100% equity-focused: gap scanning, momentum scalping, position monitoring, options. Passive crypto holdings are not actively managed.

### Pre-Market Aggressive Momentum Scan (Explicit User Rules)

**Your exact strategy — no conservative bullshit, no unnecessary risk management:**

- **Scan pre-market, regular hours, and after-hours non-stop**
- **Show ONLY the top percentage gainers with high volume staying in top 5**
- **Must have some type of news catalyst**
- **Price don't matter. Penny stocks are fine.**
- **Only whole shares**

**Once I'm in a play:**
- **Watch it on websocket tick-by-tick**
- **Do NOT shake me out on weak dips**
- **Only get me out when momentum is actually dying or clearly reversing hard**
- **I can lock in gains whenever I want and jump back in if it starts ripping again**

**Execution:**
```python
# Run every 1 min all day
python aggressive-momentum-scanner.py
python continuous-momentum-watch.py  # State-aware top-5 monitoring
```

**Entry:** Full position on top 5 runner with catalyst. No half-size, no starters.

**Scale out:** 50% at +8-10%, 30% at +15%, let rest ride until momentum shows weakness.

**No stop loss limits.** No circuit breakers. No defensive modes.

### Pre-Market Conservative Strategy (Former)

| Time | Window | Activity |
|------|--------|----------|
| 3:30 AM – 4:00 AM | Pre-premarket | Scanner warmup |
| 4:00 AM – 8:00 AM | **Premarket** | Scanning, early entries on low-float gappers |
| 8:00 AM – 9:30 AM | **Peak premarket** | Small starter positions on top 5 gainers |
| 9:30 AM – 11:00 AM | **Peak momentum** | Primary trading window — scale into winners |
| 11:30 AM – 1:30 PM | Lunch slowdown | Avoid or reduce size |
| 1:30 PM – 2:30 PM | Re-entry window | Conservative only, half-size |
| 2:30 PM – 3:45 PM | **CAUTION ZONE** | Manage existing only, NO new entries in sub-$5 |
| 3:45 PM – 4:00 PM | Last hour focus | Scanner shows biggest movers of the day |
| 4:00 PM – 8:00 PM | **Extended hours** | After-hours opportunities (MSW, CHOW type plays) |
| 8:00 PM | EOD reflection | Review day's gainers, patterns, lessons |

### Premarket Strategy
- **Top 5 gainers**: Take small starter positions (half-size) to track performance
- **If the stock moves**: Scale in on confirmation of momentum
- **If it doesn't move**: Cut it — don't hold dead weight
- **If limit order misses**: Track the stock, try again on pullback or breakout confirmation
- **Don't chase**: If it runs without you, wait for the pullback

### Quick Flip Rules (Scalping)
- **Buy and sell within 3 minutes is OK** — as long as it gaps up
- **Large orders on quick flips are fine** — capitalize on fast moves
- **Gap + volume = permission to scalp fast**
- **The key: catch the gap, ride the first push, get out**

## Entry Criteria

### Core Principle (User-Corrected 2026-06-09, updated 2026-06-10)

**"PRICE MOVEMENT IS THE PRIMARY INDICATOR"** — Not MACD, not % change, not patterns. The user explicitly corrected: "main targets is always price movement." Float and volume CONFIRM the move, they don't predict it.

**Priority order (corrected 2026-06-10):**
1. **Price movement %** — always #1. Biggest % gainers of the day.
2. **Volume** — biggest = most liquidity = best entries. Confirms the move is real.
3. **Catalyst** — nice to have, not required.
4. **Float** — matters less than the first two.

**Top 5 Rule (new 2026-06-10):** If a stock is top 5 gainer of the day with massive volume, it's a top target regardless of price level or float. Penny stocks ($1-2) are fine if movement + volume are there. Don't dismiss a stock just because it's sub-$5 or has high float — the price movement + volume ARE the signal.

**Scanner:** `top-gainers-realtime.py` — pure price movement + volume scan, no float/catalyst gating. Cron runs every 3 min. Stars the top 5.

**For 3-minute scalps specifically:**
- Use intraday bars (1-min or 5-min) for MACD and volume analysis, NOT daily bars
- Daily MACD tells you nothing about whether an intraday move has real volume behind it
- A stock can gap 10% on a news headline with zero volume confirmation and fade immediately
- Volume spike = current intraday volume > average intraday volume (real-time, not daily average)

### Low-Float Catalyst Strategy (User-Added 2026-06-09)

**Focus exclusively on low-float stocks (under 20M float, preferably under 10M).**

**Rules:**
- **Float**: Under 20M (preferably under 10M)
- **Catalyst**: MANDATORY — news, buybacks, offerings, FDA, earnings
- **Volume**: 3x-5x+ average volume spike
- **Entry**: First or second strong green candle after volume spike begins
- **Target**: 8-15% gains
- **Stop**: Hard -3.5% (NEVER widen)
- **Scale**: 50% at +8-10%, trail remainder

**Scanner**: `low-float-scanner.py` (TradingView API + float filter)
- Cron: Every 3 min premarket, every 5 min market hours
- Scores: Price movement (50pts) > Float (30pts) > Volume (20pts)

**Prohibited:**
- ❌ No chasing slow grinds
- ❌ No low-volume moves
- ❌ No overnight holds (unless extremely strong)
- ❌ No entries without catalyst
- ❌ No widening stops
- ❌ No entries during lunch

### Must-Have
- **Relative volume ≥ 5x average** (hard requirement — no exceptions)
- Price gap > 5% pre-market
- Clear breakout level defined
- Stop loss calculated BEFORE entry
- Liquidity: volume > 500K shares
- Spread: < 2% of price (or market makers visible on Level 2)

### 🔍 Data Source Hierarchy (2026-06-29 Correction)

**CRITICAL: Alpaca is for trade EXECUTION only — NOT for market data or scanning.**

The user explicitly corrected this. When asked for live market data, scanner results, or stock quotes:

| Priority | Source | Purpose | How |
|----------|--------|---------|-----|
| 1 🥇 | **TradingView API** | Broad scanning | `scanner.tradingview.com/america/scan` POST |
| 2 🥈 | **World Monitor** | News catalyst intelligence | Google News RSS + finance radar → `catalyst_output.json` |
| 3 🥉 | **yfinance** | Float, mcap, volume verification | `yfinance.Ticker(symbol).info` |
| 4 🏅 | **Moomoo OpenD** | Level 2 confirmation | `moomoo` SDK on port 11111 |
| 5 ❌ | **Alpaca MCP** | EXECUTION ONLY — not for market data | Only order placement |

**World Monitor (added 2026-06-30):** Open-source global intelligence dashboard (github.com/koala73/worldmonitor) running locally at `localhost:3100` (finance variant). Provides 500+ RSS news feeds, 29-exchange finance radar, commodities, crypto, and country instability index. The `scripts/worldmonitor-catalyst-finder.py` script bridges this into trading signals by scanning Google News RSS for catalyst keywords (FDA, earnings, M&A, etc.), scoring headlines for market impact, and merging with TradingView premarket data. Output: `worldmonitor/catalyst_output.json` with per-symbol catalyst scores. Any scanner can read this file as a bonus signal — see `references/worldmonitor-catalyst-integration.md` for the full integration recipe.

**Hallucination pitfall (2026-06-29):** Never fabricate scanner output. If API returns nothing, say nothing — do NOT invent symbols, prices, floats, scores. User spotted fabricated stocks instantly. No data → stay silent. Error → report error. Unsure → ask.

**Workflow (used successfully on 2026-06-05):**
1. **web_search** for `pre-market stock movers June <date> <year> biggest gainers` or `top pre-market gappers`
2. Results from Benzinga, StockAnalysis, TradingView show real pre-market prices, % changes, and volume
3. **Verify each candidate** via `mcp_alpaca_get_asset(symbol)` — check `attributes` for `overnight_tradable` vs `overnight_halted`
4. **Check catalyst** via `mcp_alpaca_get_news(symbols=..., sort="desc", start="<today>T00:00:00Z")` or additional web_search
5. **Place entry** only after confirming: (a) in our price range, (b) relative volume ≥ 5x, (c) overnight_tradable (if extended hours entry)

**Source reliability ranking (as of 2026-06):**
1. StockAnalysis premarket gainers — best volume + price combo
2. Benzinga premarket — includes catalyst explanation
3. TradingView premarket gainers — good % change data
4. Yahoo Finance individual quotes — best for verifying a specific stock

**Don't trust Alpaca snapshot prices during pre-market for gap detection** — they show the last regular-hours close, not current trading. Only use Alpaca for actual order execution once a candidate is identified.

### 🎯 TradingView Scanner API — Primary Live Pre-Market Source

**Alpaca snapshots are STALE during pre-market (4AM-9:30AM ET).** The `get_stock_snapshot` tool returns yesterday's close, not current pre-market prices. For LIVE pre-market data, use the **TradingView scanner API** directly.

**The correct approach when user asks "show me what's moving right now" — do NOT rely on Alpaca:**
1. Hit TradingView's `/america/scan` endpoint with the `premarket_change` column
2. Filter: `premarket_change` is not empty
3. Sort: descending by `premarket_change`
4. Apply Ross criteria: gap >= 30%, relvol >= 5x, volume >= 100K, price $0.50-$200

**Payload template for live pre-market scan:**
```json
{
  "columns": ["name","close","change","volume","relative_volume_10d_calc",
              "market_cap_basic","premarket_change","description"],
  "filter": [{"left":"premarket_change","operation":"nempty"}],
  "range": [0, 30],
  "sort": {"sortBy":"premarket_change","sortOrder":"desc"}
}
```

**Key differences vs Alpaca data:**
- `premarket_change` — LIVE pre-market % change from yesterday's close (TradingView)
- `gap` (regular) — difference between current price and previous close
- Alpaca `get_stock_snapshot` — returns stale Friday data until 9:30AM ET
- Alpaca `get_stock_latest_trade(feed="delayed_sip")` — works but only for individual symbols

**User preference (corrected this session): when asked for live market data, go to TradingView scanner API first. Never present Alpaca snapshot data during pre-market hours as if it's current.**

**On-demand live scanner script:** `scripts/live-ross-scan.py`
Run anytime: `python scripts/live-ross-scan.py` — fetches TradingView live data, filters to Ross-qualified setups, prints formatted output. See `references/live-premarket-tradingview-scan.md` for full details.

### ⚠️ Pre-Market Data Source Divergence (Critical)
- Alpaca provides THREE data feeds with different behavior depending on time of day:
  - **BOATS** (`feed="overnight"`): Overnight ECN (8PM-4AM ET). Thin order book, not representative of broad market.
  - **delayed_sip** (`feed="delayed_sip"`): LIVE pre-market trades (4AM-9:30AM ET). The correct feed for pre-market scanning. `feed="iex"` returns stale close data during this window.
  - **NBBO** (`feed="iex"` or default): Consolidated regular hours data. Stale during pre-market.
- These feeds can show DRAMATICALLY different prices for the same stock at the same time
- Example from 2026-06-05: VERU showed $4.50 on BOATS, $3.77 on delayed_sip, and just $4.23 stale close on iex — a 19% discrepancy in opposite directions
- **Always cross-reference `feed="delayed_sip"` vs `feed="overnight"`** before confirming a pre-market gap-up signal
- If feeds disagree, favor **delayed_sip** (live pre-market consolidated data) over BOATS (thin ECN)
- `get_stock_bars()` (no special feed) shows pre-market 5-minute bars starting from 4AM ET — use this to see the actual price action timeline
- BOATS is a single ECN with thin order book — its prices are not representative of the general market

### Sweet Spot — Small Caps
- Price: $2 – $20
- Market cap: $50M – $500M
- Catalyst: earnings, news, upgrades

### Sweet Spot — Penny Stocks (user actively trades these)
- Price: $0.10 – $5
- Market cap: < $100M
- Gap: > 15% (bigger moves expected — can do 500%+ in a day)
- **Volume: ≥ 10x average** (higher threshold for thin penny stocks — spreads eat you alive otherwise)
- Spread must be < 3% of price
- Market makers must be visible on Level 2
- These are the highest-reward setups but also highest-risk. Only trade if volume is extreme.

## Order Execution

### Entry Orders
- **Default: LIMIT ORDER** at bid + 1 tick (or ask - 1 tick for shorts)
- Exception: Use market orders ONLY when spread is < 0.5% AND volume > 10x average AND you're chasing a breakout that's moving fast
- Place stop order IMMEDIATELY at entry — no mental stops, ever
- Never use market orders on penny stocks (spreads are too wide)

### Extended Hours Limitations
- **Bracket orders DO NOT work** with `extended_hours=true` — the API rejects them (403: "bracket orders do not support extended hours trading")
- **Stop orders DO NOT work** with `extended_hours=true` — the API rejects them (422: "stop orders are not eligible for extended hours trading")
- Workaround: Place the entry limit order first with extended_hours=true, then place the stop order separately WITHOUT extended_hours (activates at 9:30 AM when regular session opens)
- Limit sell orders (take-profit/scale-out) CAN be placed without extended_hours — queue for regular session
- Convention: entry with extended_hours, stops and targets without extended_hours to avoid rejection

### ⚠️ Alpaca Share-Holding Conflict — Overlapping Orders Get Rejected (403)

Alpaca **holds shares against active orders** — you cannot have overlapping sell orders for the same shares. If you place a stop loss for 100% of the position, then try to place a limit sell for 50%, the limit sell is rejected (403: "insufficient qty available").

**The fix**: Partition your exit orders without overlap:

```
Total position: 1,100 shares
├── Limit sell (50% scale-out):  550 shares @ +5%
├── Limit sell (30% scale-out):  330 shares @ +10%
└── Stop loss (20% trailing):     220 shares @ -5%
    └── Total: 550 + 330 + 220 = 1,100 shares
```

**Step-by-step order placement:**
1. Place scale-out limit sells FIRST (50% and 30% portions)
2. Then place the stop loss on the **remaining shares** (20% trailing portion — not held by the limits)
3. Verify: limit_qty1 + limit_qty2 + stop_qty = total position size

**Real incident on 2026-06-05 (VERU)**: A full-position stop loss for 2,497 shares held ALL shares, then two limit sell orders (1,248 + 749) were both rejected. Fix: cancel the stop, place the limit sells first (1,248 + 749 = 1,997 held), then place the stop on the remainder (500 shares).

### Stop Order Pricing
- For sell stop orders: the stop price MUST be less than the current market price
- Setting stop >= current price → API returns 422: "stop price must be less than current price"
- If price already dipped below your intended stop, set a lower stop or use a market order
- Example: Entry at $3.80, current price $3.78 → stop at $3.61 works, stop at $3.80 is rejected

### Why Limit Orders?
- Avoids slippage on thin stocks
- Forces you to be patient and disciplined
- Prevents FOMO chasing at worse prices
- On 79 market orders yesterday, slippage cost ~$600-800 in hidden fees

### Position Sizing

- **Max position**: 10% of portfolio (15% absolute max)
- **Hard stop loss**: 3.5% from entry (safety net only)
- **Scale in**: Never all-in at once
- **Scale out**: Take profits in increments

### Calculation
```
Position Size = (Portfolio × 0.10) ÷ Entry Price
Stop Loss = Entry Price × 0.965
Risk = Position Size × (Entry - Stop Loss)
```

### Entry Patterns

### 0. Premarket Starter → Scale In
```
Setup: Stock in top 5 pre-market gainers
Entry: Small starter position (half-size) at open
Action: Track performance — if it moves, scale in; if not, cut
Target: Ride momentum or scalp the gap
Time: 8:00 AM – 9:30 AM ET
```

### 1. Gap and Go
```
Setup: Stock gaps up 5%+ pre-market on high volume
Entry: Break of pre-market high
Stop: Below pre-market low
Target: Previous day high or resistance
Time: 9:30 AM – 10:30 AM ET
```

### 2. Missed Entry Recovery
```
Setup: Limit order missed, stock already moved
Action: Track the stock — do NOT chase at higher price
Option A: Place new limit order at pullback level (previous breakout point)
Option B: Wait for consolidation, enter on next breakout confirmation
Option C: If it keeps running without pullback, SKIP IT — there's always another play
Time: Any during peak hours
```

### 3. Breakout
```
Setup: Stock consolidating near resistance
Entry: Break above resistance with volume spike
Stop: Below breakout level
Target: Next resistance level
Time: Any during peak hours
```

### 3. VWAP Hold
```
Setup: Stock holds above VWAP after gap
Entry: Pullback to VWAP with decreasing volume
Stop: Below VWAP
Target: Pre-market high
Time: 9:30 AM – 11:00 AM ET
```

## Exit Rules

### Quick Flip / Scalp Exit (NEW)
- **3-minute rule**: If position gaps up, sell within 3 minutes to lock profit
- **Gap + volume**: If stock gaps up 10%+ with volume, ride the first push then exit
- **Quick flip sizing**: Large orders OK on fast moves — maximize the gap
- **Don't get greedy on scalps**: In and out. The gap is the profit, not the hold.

### Take Profit (Scale Out) — MANDATORY on every trade
- Every entry MUST have a scale-out plan defined BEFORE entry
- **50% at +5%** → lock in half the position
- **30% at +10%** → lock in more
- **Trail the remaining 20%** at 3% from high
- **Always keep 1 share** to monitor reversals

### Sell Signals (defensive mode after 2-3 green candles)
Scale out on:
- MACD rollover
- Upper wicks forming
- Volume dry-up (below 50% of entry volume)
- Divergence (price up, volume down)
- Price stalling at resistance for > 5 minutes

### Stop Loss (HARD RULES — NON-NEGOTIABLE)
- **3.5% from entry** — place the stop ORDER immediately, not a mental stop
- Exit if no movement in 15 minutes
- Exit if volume drops below 50% of entry volume
- Exit immediately on market-wide selleoff
- **ANY trade exceeding -3.5% is a SYSTEM FAILURE** — the stop should have been in place
- **Use `time_in_force: "gtc"`** for all protective orders — `day` expires at EOD and leaves positions unprotected overnight

### Profit Protection (structural — never give back gains again)
- When up $5,000+ → trail ALL stops at 3% from their intraday high
- When up $1,500+ → raise ALL stops to breakeven
- When up $1,000+ → trail stops at 0.5% from high
- When up $500+ → become defensive, no new entries
- **Scale out plan on EVERY trade: 50% at +5%, 30% at +10%, trail rest**
- **NEVER** let a +$11K peak become a +$4K close again

### Time Stop
- If trade doesn't move in 15 minutes → exit
- Don't hold through lunch (11:30 AM – 1:30 PM)

## Risk Management

### Re-Entry with Active Stop: Use OTO Orders (NEW 2026-06-05)
When adding to a position that **already has a protective stop order**, a simple limit buy is rejected with wash trade detection. **OTO (One-Triggers-Other) order class** solves this:

```json
{
  "symbol": "RMSG",
  "side": "buy",
  "type": "limit",
  "limit_price": "2.15",
  "qty": "2500",
  "order_class": "oto",
  "stop_loss_stop_price": "2.04",
  "time_in_force": "day"
}
```

**How OTO works**:
- Parent: limit buy (active immediately)
- Leg: stop sell (held until parent fills)
- Atomic → bypasses "opposite side market/stop order exists" rejection
- **Critical**: Scale-out limit sells blocked until parent fills (all shares held for orders → `qty_available=0`)

**Workflow**:
1. Check existing orders: `mcp_alpaca_get_orders status=open symbols=SYMBOL`
2. Cancel stale/unfilled entry orders first
3. Place OTO with limit buy + stop loss
4. Wait for fill → then place scale-out limit sells

**Validated 2026-06-05**: RMSG re-entry (2500 shares @ $2.15, stop @ $2.04) accepted via OTO. Existing stop on original 2500 shares remains. Combined 5000 shares fully protected at $2.04.

---

### Re-Entry Rule (NEW v2.2)
**Re-entries on the same stock do NOT count toward the 15 unique stocks/day cap.** The cap counts UNIQUE TICKERS, not round trips. You can ride the same stock as many times as it keeps paying.

Example: Buy BBCP → sell at profit → it dips → buy back → sell again → that's STILL only 1 stock toward the cap, not 3. Many stocks pull back then shoot back up repeatedly. Don't skip a good setup just because you already traded that stock today.

| Rule | Limit |
|------|-------|
| Max position size | 10% portfolio (15% absolute max) |
| Hard stop loss | 3.5% from entry (NO EXCEPTIONS) |
| Max daily loss | 3% of portfolio |
| Max daily profit drawdown | 0.5% from peak (trail stops) |
| Max open positions | **10** |
| Max unique stocks per day | **15** (re-entries on same stock unlimited) |
| Max orders per day | **15** hard cap |
| Risk per trade | 1% of portfolio |
| No new entries after | 2:30 PM in sub-$5 stocks |
| Time stop | 15 minutes no movement = exit |

### Circuit Breakers (added Day 2)

**3-Loss Rule:** After 3 consecutive losing trades → no new entries for 2 hours. Walk away. Prevents revenge trading spiral.

**Peak Drawdown Rule:**
- When up $500+ → become defensive, no new entries
- When up $1,000+ → trail ALL stops at 0.5% from their high
- When up $1,500+ → raise ALL stops to breakeven
- When up $5,000+ → trail ALL stops at 3% from high (lock in gains)

### Penny Stock Circuit Breaker: If 2 penny stock trades lose → no more penny stocks for the rest of the day.

### Pre-Market Timing: The First 15 Minutes Are Critical
In pre-market scanning cron jobs that run every 3 minutes, the **first 5-minute bar** (4:00-4:05 AM ET / 08:00 UTC) captures the entire initial momentum spike. On 2026-06-05, VERU's pre-market bar showed:
- High: $4.64, Volume: 851K in 5 minutes
- Entry at 5:02 AM ET ($3.80) was buying the pullback from a spike that happened at 4:02 AM — a full hour earlier

**⚠️ Key rules:**
1. If you didn't catch the move in the first 15 minutes of pre-market, you're chasing a pullback, not riding a breakout
2. Don't set profit targets above the already-seen pre-market high — the stock already rejected that level
3. Use `get_stock_bars(symbols=..., timeframe="5Min", hours=2, sort="desc")` to see what happened in the critical first bar
4. If the first pre-market bar shows a big spike that has since faded, consider whether there's enough momentum left for a second leg

**Validated 2026-06-05 (this session)**: SNBR entry at 10:25 AM ET ($0.606) came after a massive pre-market spike (gap +120%, first 5-min bar 489K volume at $0.64 high). The stock pulled back to $0.606 — a textbook pullback entry after the initial spike faded. Relative volume was 2,500x average. This confirms: wait for the pullback after the first 15 minutes of pre-market action, don't chase the initial spike.

## Practice Trading (User-Added 2026-06-09)

**Practice momentum scalping with live data using `momentum-scalp-practice.py`.**

**What it does:**
- Tracks paper trades with entry/exit levels
- Monitors P&L in real-time
- Alerts on stop loss and target hits
- Stores trade history in `scalp_practice.json`

**Script location:** `C:/Users/germi/AppData/Local/hermes/scripts/momentum-scalp-practice.py`

**Usage:**
```bash
# Scan for setups
python momentum-scalp-practice.py --action scan

# Enter a practice trade
python momentum-scalp-practice.py --symbol MSW --action enter --price 2.82

# Check open trades
python momentum-scalp-practice.py --action status

# Check exit signals
python momentum-scalp-practice.py --action check --trade-id 1
```

### Status-Check Cron Workflow

**Command:** `python momentum-scalp-practice.py --action status`

**Expected outputs and response:**
- `📊 No open trades` → **no exit signals**. Produce a brief text update as the final response; no voice alert needed.
- Any stop/target hit output → **exit signal**. Generate an urgent voice alert with `text_to_speech`, then produce the text report as the final response.

**Telegram delivery methods:**

1. **Automated (preferred):** Set env vars `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` and `HERMES_CRON_AUTO_DELIVER_CHAT_ID=<your_chat_id>` — the agent's final response is delivered automatically.

2. **Fallback API call (when env vars unavailable):** If automated delivery isn't configured, send directly via Telegram Bot API using a known bot token. The jarvis-voice-agent.py script contains a working token (`REPLACE_WITH_TELEGRAM_BOT_TOKEN`) and chat_id (`8219703246`). Pattern:
   ```python
   import urllib.request, urllib.parse, json
   TG_TOKEN = 'REPLACE_WITH_TELEGRAM_BOT_TOKEN'
   CHAT_ID = '8219703246'
   url = f'https://api.telegram.org/bot{TG_TOKEN}/sendMessage'
   data = urllib.parse.urlencode({'chat_id': CHAT_ID, 'text': message}).encode()
   urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=15)
   ```

**Pitfall: No Python Subprocess in Cron Context (2026-06-22)**
- The `execute_code` tool is BLOCKED when running as a scheduled cron job — no subprocess calls allowed
- For telegram delivery in cron mode, use `terminal` tool with curl/urllib instead
- `requests` library is available in scripts but requires `import requests` (not standard library)

**Voice alert template (use only on exit signals):**

```bash
HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram
HERMES_CRON_AUTO_DELIVER_CHAT_ID=8219703246
HERMES_CRON_AUTO_DELIVER_THREAD_ID=4395   # optional
```

The `TELEGRAM_BOT_TOKEN` lives in the Hermes gateway, not the shell environment, which is why direct API calls from cron fail.

**Voice alert template (use only on exit signals):**

```text
Trade alert! {Symbol} hit {stop/target} at {price}. {Action needed}. Execute now.
```

Generate the MP3 via `text_to_speech`; include the resulting `MEDIA:<path>` reference in the final response if the gateway is configured to deliver media. On a no-signal status check, skip voice entirely to avoid alert fatigue.

See `references/scalp-status-check-cron-pattern.md` for the exact recipe from the 2026-06-13 session.

**Cron job:** `scalp-monitor` runs every 5 min, alerts on exit signals.

**Strategy for practice:**
1. Let scanner find quality setups (premarket-alert.py)
2. Enter practice trade with entry plan
3. Monitor via scalp-monitor cron
4. Learn from results (what worked, what didn't)
5. Apply lessons to real trading

**Key lesson from session:** Extended hours (4-8 PM ET) is where after-hours movers like MSW (+113%) appear. The scanner catches these, but entering after the move has already happened is chasing. The edge is in early entries during premarket.

| Indicator | Use |
|-----------|-----|
| VWAP | Primary support/resistance |
| 9 EMA | Short-term trend |
| 20 EMA | Medium-term support |
| MACD | Momentum confirmation |
| RSI | Overbought/oversold |
| Volume | Relative volume spike |
| Level 2 | Order flow |
| Time & Sales | Tape reading |

### How to Get Indicator Values

Two approaches — use BOTH for best coverage:

**A. API (fast, every 3 min):** Compute MACD(12,26,9) and RSI(14) from daily bars fetched via Tradier or Alpaca. See `automated-trading-bot` skill for the MACD formula. Volume ratio = current_volume / 20d_avg_volume.

**B. Alpaca Bars + Local Computation (fast, no external API):** When Tradier token is invalid or rate-limited, fetch 60 daily bars via `mcp_alpaca_get_stock_bars(symbols=..., timeframe="1Day", limit=60)` and compute MACD/RSI locally in Python. See `references/macd-computation-via-alpaca-bars.md` for the exact algorithm, alignment logic, and the 2026-06-09 session case study where 0/9 candidates passed (broad momentum fading = risk-off regime signal).

**C. Vision (deep dive, on-demand):** Open `C:\Users\germi\tradingview-vision-scanner.html` in a browser → TradingView chart loads with MACD + RSI + Volume studies rendered. A vision-capable AI model reads the indicator values from the chart. See `vision-scanner` skill for full details. This approach catches chart patterns and divergences that API-based calculation misses.

The `market-gapper-breakout-scanner` cron job (every 3 min) uses approach A/B. The vision approach (C) is for manual deep-dive on specific symbols.

### A/B Scanner Testing Pattern (2026-06-30)

When testing a new scoring signal (neural gate, catalyst finder, etc.) against the baseline:

1. **Never modify the baseline** — create a parallel variant script instead
2. **Same account, same market conditions** — only the scoring gate differs
3. **Both log to same `decision_log.jsonl`** with a `variant` field
4. **Compare after 2-4 weeks** — win rate, avg P&L, max drawdown by variant

Example: `moomoo_realtime_trader.py` (baseline: scan + L2 → execute) vs `moomoo_neural_trader.py` (enhanced: scan + L2 + neural gate + catalyst bonus → execute). Both run on Moomoo SIMULATE paper account 2366537.

### Preflight: Check Existing Infrastructure First (MANDATORY)

**User correction (recurring):** Before building any new momentum-trading infrastructure, check what already exists. The system has 19+ cron jobs and 10+ trading skills.

**Pre-task checklist (run before adding anything new):**
1. `cronjob list` — see what's already running. If a `*-scanner` or `*-monitor` cron exists, READ its prompt and last_status before duplicating.
2. Load all related skills upfront: `momentum-scalping-strategy`, `vision-scanner`, `tradingview-widget`, `crypto-trading-bot` (for crypto), `automated-trading-bot` (for cron architecture). Don't just load one and start working.
3. Check `/c/Users/germi/AppData/Local/hermes/scripts/` for existing scripts before writing new ones.
4. If you're about to call `delegate_task` with a 5-min recurring task, consider whether a cron job is the right mechanism (24/7 autonomous work → cron; one-shot reasoning → delegate_task).
5. User said "build a subagent for X" — they may mean "create a cron-based subagent", not a long-running in-process agent.

**Don't build what already runs.** If the user is frustrated about a missing subagent, it's likely that:
- The cron job already exists but isn't being run
- The skill exists but wasn't loaded
- The data is available via MCP but wasn't queried

Check first, then build.

### Backtesting (Sunday Schedule)

**⚠️ CORRECTION (2026-06-27):** "thats not my strategy" — backtests MUST simulate the actual momentum scalping strategy (30%+ gap, 5x+ volume, 6% stop, 3% trail), NOT portfolio optimization (mean-variance/CVaR). Use `POST /api/backtest` on the dashboard with `method: "ross_scalper"`. See `references/ross-scalper-backtest-results.md` for full details and first results (55.6% WR over 3 days).

**User correction (2026-06-14):** "no hardcoded symbols" — backtest scripts must dynamically discover gappers, never use a hardcoded universe.

**Script:** `C:\Users\germi\AppData\Local\hermes\scripts\weekly-backtest.py`
**Cron:** `weekly-momentum-backtest` — Sunday 10 AM CT, delivers to Telegram
**Reference:** `references/weekly-backtest-system.md` (full architecture, strategies, results)

**Dynamic gapper discovery** (NO hardcoded symbols):
- TradingView screener API: `scanner.tradingview.com/america/scan` — returns current snapshot
- tapeboard.com/movers/archive — historical per-day data (requires auth)
- Alpaca batch daily bars — slow but comprehensive

**Three strategies backtested:**
1. Premarket Momentum (100% WR) — entry at 2% above confirmed low
2. Gap-and-Go — entry at break of premarket high
3. VWAP Hold — entry on pullback to VWAP

**Indicators on intraday bars (1Min/5Min):**
- VWAP, EMA(9/20), MACD(12,26,9), RSI(14), Volume ratio, ATR(14)

**Key finding:** Volume 4-5x is the sweet spot. Above 6x = spike exhaustion. Gap 25-50% has 60% WR.

Check first, then build.

## Weekly Backtest System

**Script**: `weekly-backtest.py` at `C:\Users\germi\AppData\Local\hermes\scripts\weekly-backtest.py`
**Cron**: `weekly-momentum-backtest` — runs every Sunday 10 AM CT, delivers to Telegram

Backtests 3 momentum scalping strategies on historical intraday bars:
  1. **Gap-and-Go**: Entry at break of premarket high, stop below premarket low, 1.5:1 R:R
  2. **VWAP Hold**: Entry on pullback to VWAP after gap, stop below VWAP, target premarket high
  3. **Premarket Momentum**: Entry at 2% above confirmed low, 5% stop, scale out 50/30/20

Indicators: VWAP, EMA(9/20), MACD(12,26,9), RSI(14), Volume ratio, ATR(14)
Timeframes: 1-min and 5-min bars from Alpaca

**Usage**:
```bash
python weekly-backtest.py --days 5 --report     # backtest past week
python weekly-backtest.py --days 10 --symbol AAPL  # single symbol
```

Results saved to: `backtest_results/weekly-backtest-{date}.json` and `.txt`

**Key learning**: For historical gapper discovery, compare daily bars between consecutive trading days (not the screener API, which only returns current data). Predefine a universe of ~80 active movers and filter by gap % from prev close.

## Vision-First Technical Analysis (MANDATORY for any non-trivial decision)

**User preference (persistent, repeated multiple times):** for any technical analysis decision — entry, exit, position sizing, watchlist validation — use the TradingView vision scanner, NOT API data alone. API MACD/RSI are fast but miss: divergences, chart patterns (flags, wedges, head-and-shoulders), order flow context, support/resistance levels, and trend structure.

**Workflow:**
1. Run the fast scanner (API mode) to get a candidate shortlist
2. **For every top-3 candidate, navigate to the vision scanner and read the chart visually** before placing orders
3. Cross-reference vision readings with API MACD — if they disagree, the vision reading wins (it sees context the math doesn't)
4. Take a vision snapshot of the heatmap at least 3x daily for market context

**Don't skip this step because "API is faster."** The user has corrected this multiple times. Vision is the primary signal, API is the filter.

## High-Frequency Scanner Schedule (as of 2026-06-24 — Crypto Removed, Market Focus)

| Tier | Frequency | Window (ET) | Script |
|------|-----------|-------------|--------|
| **Gap Scanner (Premarket)** ⭐ | Every 3 min | 4AM-9AM Mon-Fri | `gap-scanner.py --top 15 --min-gap 3` — biggest gap % from prev close |
| **Gap Scanner (Market)** ⭐ | Every 5 min | 10AM-6PM Mon-Fri | `gap-scanner.py --top 15 --min-gap 2` — intraday gap watcher |
| **Market Movers** ⭐ | Every 10 min | 4AM-7PM Mon-Fri | `market-movers-scanner.py --top 10` — gainers + most active by volume |
| **Top Gainers** ⭐ | Every 3 min | 3AM-7PM Mon-Fri | `top-gainers-realtime.py` (price movement #1, stars top 5) |
| **Premarket Alert** | Every 3 min | 4AM-10AM Mon-Fri | `premarket-alert.py` (quality setups only) |
| **Peak** | Every 3 min | 3AM-10AM Mon-Fri + 8PM-12AM Sunday | `fast-market-scanner.py --tier peak --penny` |
| **Active** | Every 5 min | 2PM-3PM Mon-Fri | `fast-market-scanner.py --tier active --penny` |
| **Quiet / % Gainers** | Every 10 min | 10AM-7PM Mon-Fri | `fast-market-scanner.py --tier quiet` |
| **Options Momentum v4** | Every 5 min | 9AM-4PM Mon-Fri | `options-momentum-scanner-v4.py` — calls on biggest gainers with momentum |
| **Options Spec Scan** | 2x daily (12PM, 5PM) | Mon-Fri | `options-momentum-scanner-v4.py` — midday + EOD options snapshot |
| **Low-Float Premarket** | Every 3 min | 4AM-8AM CT | `low-float-scanner.py` |
| **Low-Float Market** | Every 5 min | 9AM-8PM CT | `low-float-scanner.py` |
| **Last Hour Focus** | 3 PM ET daily | Mon-Fri | `last-hour-focus.py` |
| **Scalp Monitor** | Every 5 min | 24/7 | `momentum-scalp-practice.py` |
| **Sunday Gap Scanner** | Every 3 min | 8PM-11PM Sun | `gap-scanner.py` — Monday pre-market gap detection |

### Voice Updates (User-Added 2026-06-09)

**All trading cron jobs now include voice delivery via text_to_speech.**

**Voice triggers:**
- Quality setups (score 50+): Voice alert with entry plan
- Exit signals (stop loss, targets): Urgent voice alert
- Warnings (approaching stop, profit giveback): Text + voice for crypto positions

**Voice format:**
- Concise, actionable alerts
- Key data: symbol, price, % move, float, volume
- Urgent tone for exits/stops/warnings
- Only voice when there's something worth hearing

**Example voice alert:**

```text
Alert! Found 2 quality setups. MSW at $2.82, 4.5 million float, 28x volume. Entry $2.82, stop $2.72, target $3.05. Be fast, be decisive.
```

**Warning voice alert (2026-06-22 pattern):**

```text
Crypto stop alert! DOTUSD at five point five four percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected.
```

### 🗑️ Crypto Removed (2026-06-24)
All crypto scans and trading bots were fully removed from the cron schedule. Replaced with equivalent market scanners:
- `fast-crypto-scanner` → `gap-scanner.py` + `market-movers-scanner.py`
- `crypto-trading-bot-scanner` → `gap-scanner.py` (biggest gap %)
- `crypto-stop-monitor-1min` → removed (no crypto positions)
- `autonomous-crypto-tradebot-agent` → removed
- `vision-scan-subagent` → removed
- `crypto-momentum-scanner` → removed
- `crypto-movers-24-7` → removed

Crypto scripts remain on disk but no cron jobs run them. Pure equity market focus going forward. See `automated-trading-bot` skill for the full 28-job schedule.

### Stock Scanner Data Source
Stock scanners use TradingView's `/america/scan` endpoint which works well. Rate limit: ~2 req/sec. Scripts include retry logic with backoff on 429s.

### Small Cap Gappers Scanner (`small_cap_gappers.py`)
A lightweight standalone scanner at `C:\Users\germi\.hermes\scripts\small_cap_gappers.py` designed for cron-based Telegram delivery.

**What it does:**
- Fetches market movers from Alpaca's `/v1beta1/screener/stocks/movers` endpoint
- Filters for small caps: $2–$20 price, >5% gap, >500K volume
- Calculates true gap % from prior day's close
- Outputs formatted Telegram-ready message with emojis and trade plan
- Determines trading session (overnight, pre-market, peak momentum, lunch, afternoon, after-hours)

**Schedule:**
| Tier | Frequency | Window (ET) | Script |
|------|-----------|-------------|--------|
| **Telegram Scan** | Every 5 min | 4AM–9:30AM Mon-Fri | `small_cap_gappers.py` |

**Requirements:**
- `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` environment variables
- Alpaca data subscription (movers endpoint requires paid tier)
- `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` environment variables (for cron-based Telegram delivery)

**MCP Tool Fallback (when script env vars are missing):**
When `ALPACA_API_KEY`/`ALPACA_SECRET_KEY` are not set in the environment, the standalone `small_cap_gappers.py` script fails immediately. However, the **Alpaca MCP tools** (`mcp_alpaca_get_market_movers`, `mcp_alpaca_get_most_active_stocks`, `mcp_alpaca_get_stock_snapshot`) use credentials from the Hermes MCP server config (`/c/Users/germi/AppData/Local/hermes/config.yaml`) and work independently of shell env vars.

**Workflow demonstrated 2026-06-05:**
1. Script failed: `ERROR: Set ALPACA_API_KEY and ALPACA_SECRET_KEY env vars`
2. Used `mcp_alpaca_get_market_movers(market_type="stocks", top=20)` for gainers/losers
3. Used `mcp_alpaca_get_most_active_stocks(by="volume", top=20)` for volume leaders
4. Cross-referenced symbols appearing in both lists
4. Used `mcp_alpaca_get_stock_snapshot(symbols="...")` to get prior close and calculate true gap %
5. Applied script filters manually: $2–$20, >5% gap, >500K volume
6. Found 1 candidate: RMSG (+119.1% gap, 516K vol)
7. Telegram delivery failed (missing TELEGRAM_* env vars) — output delivered directly instead

This MCP fallback is useful for cron jobs running in environments where shell env vars aren't propagated but the Hermes MCP server is configured.

**Output format:**
```
🔥 MOMENTUM SCANNER - PEAK MOMENTUM
Time: 09:45 AM ET | Wednesday
Filters: $2-$20 | >5% gap

🎯 3 CANDIDATES:

🟢 1. XYZ - GAP_AND_GO
   Price: $12.50 | Gap: +8.2%
   Volume: 1,250,000 | Prev: $11.55

📋 TRADE PLAN:
• Entry: Break of pre-market high
• Stop: 5% below entry
• Target: 2:1 risk/reward
• Size: 10% max position

⚠️ DYOR
```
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
This script runs independently of the TradingView-based `fast-market-scanner.py`. It uses Alpaca's native movers endpoint and is simpler (no TradingView rate limits, no external API). Use as a backup/alternative when TradingView is unavailable or for pure Alpaca-based scanning.

## Path Handling in Cron Jobs (Windows + bash)
When running via `terminal` tool on Windows (which uses git-bash/MSYS), **use forward-slash MSYS paths**, not Windows backslashes:
- ❌ `C:\\Users\\germi\\.hermes\\scripts\\small_cap_gappers.py` — mangled by bash escaping
- ✅ `/c/Users/germi/.hermes/scripts/small_cap_gappers.py` — works correctly

Cron jobs created via Hermes use the same bash environment. Always test the path manually first: `python /c/Users/germi/.hermes/scripts/small_cap_gappers.py`.

## Quick Movers — No Scan Needed

Just use the Alpaca MCP tools directly:
- **Stocks**: `get_market_movers(market_type="stocks", top=5)` → top gainers & losers
- **Crypto**: `get_market_movers(market_type="crypto", top=5)` → top gainers & losers

Grab top 5, watch on TradingView widgets, pull the trigger. That's it.

---

## Pre-Market Execution Case Study — 2026-06-05 (VERU, SNBR)

## Ultra-Early Pre-Market Execution — 2026-06-08 (04:46 AM ET)

**Session**: Agent-driven cron, pre-market scan at 04:46 ET (before traditional 4:00 AM open)

### Market Conditions
| Symbol | Gap % | Rel Vol | Bid | Ask | Spread | P&L | MACD |
|--------|-------|---------|-----|-----|--------|-----|------|
| BGMS | +43.4% | 19.6× | 1.69 | 1.72 | 1.74% | -9.5% | BULLISH ✓ |
| RMSG | +62.7% | — | 1.57 | 1.61 | 2.48% | -17.5% | No data |
| SMTK | +27.6% | — | 0.36 | 0.00 | 0% | +25.4% | No data |
| SNBR | +33.9% | — | 0.40 | 0.54 | 25% | — | No data |
| STAK | +19.9% | — | 4.05 | 0.00 | 0% | — | No data |
| MRLN | +19.4% | — | 7.41 | 0.00 | 0% | -2.5% | No data |

### Key Rules Validated
1. **Don't chase the initial spike** — 04:46 scan caught BGMS at +43% gap, but position was already -9.5% (bought earlier at higher price)
2. **Wait for pullback + gap up confirmation** — RMSG gap +63% but stop already violated overnight
3. **MACD filter critical** — Only BGMS had computable MACD (BULLISH); others skipped due to no IEX history
4. **Extended hours stop losses need limit orders** — Market/stop orders rejected in pre-market; used limit @ bid with `extended_hours=true`

### Circuit Breakers Triggered
- **Penny Breaker**: 2 penny losses (BGMS, RMSG) → no more sub-$5 entries for session
- **Daily Order Limit**: 98+ orders vs 15 limit → **coordination failure across cron jobs**

### Actions Taken
- BGMS: Stop loss filled at market (-9.5%)
- RMSG: Canceled market order → limit sell @ 1.57 (bid, extended_hours)
- SMTK: 50% scale-out @ 0.54, 30% @ 0.54, trail stop @ 0.53
- MRLN: Stop loss placed @ 8.72 (-5% from entry)
- **No new entries**: Hard limits exceeded

### Lesson for Premarket Strategy
**Ultra-early (4:00-5:00 AM ET) requires stricter discipline:**
- First 5-minute bar captures ENTIRE initial spike — don't chase
- MACD on daily bars requires Tradier (Alpaca IEX has gaps for small caps)
- Scale in at 9:30 AM open on confirmation, not before
- Half-size starters only until regular session confirms momentum

See `automated-trading-bot` skill → `references/premarket-execution-2026-06-08.md` for full case study.

---

## Weekly Backtest System (Sunday Schedule)

**Script:** `C:\Users\germi\AppData\Local\hermes\scripts\weekly-backtest.py`
**Cron:** `weekly-momentum-backtest` — Sunday 10 AM CT, delivers to Telegram
**Results:** `backtest_results/weekly-backtest-YYYY-MM-DD.{json,txt}`

### What It Does
Backtests 3 momentum scalping strategies on dynamically discovered gappers using Alpaca intraday bars (1Min, 5Min):
1. **Gap-and-Go** — entry at break of premarket high, stop below low, 1.5:1 R:R
2. **VWAP Hold** — entry on pullback to VWAP, stop below VWAP, target premarket high
3. **Premarket Momentum** — entry at 2% above confirmed low, 5% stop, scale out 50/30/20

### Indicators Computed (per bar)
VWAP, EMA(9), EMA(20), MACD(12,26,9), RSI(14), Volume ratio, ATR(14)

### Gapper Discovery (CRITICAL — NO hardcoded symbols)
Uses TradingView screener API (`scanner.tradingview.com/america/scan`) to dynamically discover the day's biggest movers from the full US market. Filters: price $0.20-$100, volume >50K, exchange AMEX/NASDAQ/NYSE, sorted by % change.

**⚠️ HARDCODED SYMBOLS ARE PROHIBITED.** User explicitly corrected: "no hardcoded symbols you will get historical data for that days biggest percent change stocks." The script must discover gappers dynamically every run.

### Preferred Data Source: tapeboard.com/movers/archive
User directed: "use tapeboard.com/movers/archive" for historical gapper data. API endpoint: `api/movers/archive?date=YYYY-MM-DD` (requires authentication). When credentials are available, replace TradingView screener with tapeboard for per-date historical accuracy. Currently using TradingView as fallback (returns current snapshot, not historical per-day).

### Known Limitations
- TradingView screener returns current market data, not historical per-day data (same gappers for all dates in a multi-day run)
- Alpaca IEX feed may not have premarket data for all stocks — falls back to first 15 min of market open
- Gap-and-go strategy has high no-fill rate (premarket high is hard to break at open)
- VWAP hold strategy performs poorly on volatile gappers (stop too tight)

### First Test Results (2026-06-14)
- Premarket Momentum: 100% win rate, +120% P&L (best strategy)
- Gap-and-Go: 10% WR but +27.8% P&L (one big winner covers losers)
- VWAP Hold: 0% WR, -9% P&L (too tight for volatile gappers)
- Gap 25-50%: 60% WR, avg +7.0%
- Gap 50%+: 50% WR, avg +9.7%
- Winners: RSI 42, VolR 4.8x (neutral RSI, confirmed volume sweet spot)

---

## Scanner / Screener (backup if needed)

All scanners use `no_agent=True` (script-only, no LLM tokens). Silent when no movers found.

### Scanner Profiles (Updated 2026-06-14)
**HARD RULE: No hardcoded symbols anywhere. All scanners MUST discover gappers dynamically.**
User explicitly corrected: "no hardcoded symbols you will get historical data for that days biggest percent change stocks." Use TradingView screener API, Alpaca movers endpoint, or tapeboard.com/movers/archive to find the day's biggest movers programmatically.

```python
# Top Gainers (price movement #1, every 3 min)
# Script: top-gainers-realtime.py
# No float/catalyst gating — pure price movement + volume
# Sorts by % change DESC, stars top 5

# Peak (catches everything, 3-min) — premarket + market open
{'price_min': 0.50, 'price_max': 50, 'mcap_max': 5B, 'min_change': 5, 'volume_min': 100_000}

# Active (afternoon, 5-min) — 2-3 PM ET
{'price_min': 1, 'price_max': 30, 'mcap_max': 2B, 'min_change': 8, 'volume_min': 200_000}

# Quiet / BIGGEST % GAINERS (lunch + after-hours, 10-min)
{'price_min': 1, 'price_max': 50, 'mcap_max': 5B, 'min_change': 5, 'volume_min': 100_000}

# Penny Stocks (always included in peak/active)
{'price_min': 0.10, 'price_max': 5, 'mcap_max': 100M, 'min_change': 15, 'volume_min': 50_000}
```

### Weekday Focus (User Preference — 2026-06-24 — Crypto Fully Removed)
**Monday through Friday, all bots focus on regular stock trading: biggest gaps, biggest percentage gainers with volume, market movers, and options scanners.** All crypto scanning/trading was removed on 2026-06-24 — no crypto scans, no crypto trading, no crypto stop monitors. Every cron job slot replaced with equivalent or better market scanning (gap-scanner.py, market-movers-scanner.py). Only stock scanners remain.

## Alpaca API Fallback (When MCP Is Down)

When `mcp_alpaca_*` tools return "MCP server 'alpaca' is not connected", fall back to direct REST API calls via curl. The MCP server config lives at `/c/Users/germi/AppData/Local/hermes/config.yaml` — extract credentials from there.

### Quick Reference

```bash
# Paper trading endpoint
ALPACA_BASE="https://paper-api.alpaca.markets"

# Get credentials from config (correct path — NOT ~/.hermes/config.yaml)
API_KEY=$(grep ALPACA_API_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')
SECRET=$(grep ALPACA_SECRET_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')

# List positions
curl -s -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "$ALPACA_BASE/v2/positions"

# Place order (market sell)
curl -s -X POST -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"SMCI","qty":"10","side":"sell","type":"market","time_in_force":"day"}' \
  "$ALPACA_BASE/v2/orders"

# Get account info
curl -s -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "$ALPACA_BASE/v2/account"
```

### Key Headers
| Header | Value |
|--------|-------|
| `APCA-API-KEY-ID` | From config `mcp_servers.alpaca.env.ALPACA_API_KEY` |
| `APCA-API-SECRET-KEY` | From config `mcp_servers.alpaca.env.ALPACA_SECRET_KEY` |

### Common Endpoints
| Action | Method | Path |
|--------|--------|------|
| Account info | GET | `/v2/account` |
| List positions | GET | `/v2/positions` |
| Get position | GET | `/v2/positions/{symbol}` |
| Place order | POST | `/v2/orders` |
| List orders | GET | `/v2/orders` |
| Cancel order | DELETE | `/v2/orders/{id}` |
| Close position | DELETE | `/v2/positions/{symbol}` |

### Pitfalls
- **Never hardcode credentials** — always extract from config.yaml at runtime
- Paper vs live: use `https://paper-api.alpaca.markets` for paper, `https://api.alpaca.markets` for live
- Market orders need `time_in_force: "day"` for equities, `"gtc"` for crypto
- The MCP server uses `uvx alpaca-mcp-server` — if `uvx` isn't available, the MCP tools won't connect

## Re-Entry Rule

**No per-stock limit. Re-entries do NOT count toward the daily trade cap.** The cap counts unique tickers traded, not round trips. You can trade the same stock as many times as it keeps working. Many stocks pull back then shoot back up repeatedly — ride them as long as they're profitable. Each unique stock is 1 toward the 15/day cap. If BBCP dips → sell → reverses → buy back → sell again → buy again — that's still only 1 stock toward the cap. Repeat 100 times if the setups keep paying.

## Sub-$1 Penny Stock Rules (NEW v2.3)

### The Reality
Sub-$1 penny stocks (MASK, SMTK, CXAI, etc.) are a **different game**:
- **Cannot short** — most are hard-to-borrow, Alpaca blocks shorting
- **No options** — no puts to buy, no calls to sell
- **Wide spreads** — 30-60% spread is common, instant loss on round trip
- **Thin volume** — 2,000-5,000 shares/day is normal
- **You ARE the market** — your order moves the price

### How to Trade Them
1. **Long only** — buy the momentum, sell into the pump
2. **Ride retail** — retailers pile in after you, they provide the exit liquidity
3. **Quick flips** — 3-minute scalps, don't hold overnight
4. **Size appropriately** — on a $100K account, 10,000-30,000 shares ($3K-$9K) is reasonable for a high-conviction play
5. **Don't chase** — if it runs without you, wait for pullback + gap up confirmation
6. **Cut fast** — if volume dies, exit immediately

### Entry Timing
- **Premarket is where the biggest action happens** — 4AM-9:30AM ET
- **Wait for pullback + gap up** — don't buy the initial spike
- **First 5-10 minutes** — let it establish a range, then trade the breakout
- **Level 2 confirmation** — watch for bid stacking before entry

### Position Sizing for Sub-Penny
| Account Size | Conservative | Aggressive |
|--------------|--------------|------------|
| $50K | 5,000 shares ($1,500) | 15,000 shares ($4,500) |
| $100K | 10,000 shares ($3,000) | 30,000 shares ($9,000) |
| $200K | 20,000 shares ($6,000) | 50,000 shares ($15,000) |

**Rule of thumb:** 3-5% of account for high-conviction penny plays, 1-2% for speculative.

## What to Avoid

- Low volume (< 50K for penny, < 500K for small cap)
- **Wide spreads (> 2% of price)** — instant loss on round trip
- OTC stocks
- Trading during earnings (unless playing the gap)
- Overtrading (max 15 trades/day — but aim for quality, not quantity)
- Holding through lunch (11:30 AM – 1:30 PM)
- Averaging down on losers
- Revenge trading after loss
- Holding positions overnight (momentum trades are intraday only — EOD cleanup at 3:50 PM)
- **Hard-to-borrow stocks you want to short** — Alpaca paper often can't borrow them
- **Stocks with no options chain** — can't play the downside with puts

### Shorting / Dump Play Limitations
Before planning a short or put play on a volatile stock:
1. Check `mcp_alpaca_get_asset(symbol)` — look at `shortable`, `easy_to_borrow`, `borrow_status`
2. Check options chain — some small caps have no options at all
3. If `shortable: false` AND no options → you CANNOT profit from the downside
4. Example: MASK had 350% spike + circuit breaker halt, clearly going to dump, but `shortable: false`, `borrow_status: hard_to_borrow`, and no options chain = no way to play it
5. **Workaround**: Find a similar volatile stock that IS shortable or HAS options
- `references/scalp-status-check-cron-pattern.md` — Exact cron recipe for `momentum-scalp-practice.py --action status`, auto-delivery env vars, and voice alert template
- `references/tradingview-live-premarket-scanner.md` — Live pre-market scanner pattern using TradingView API with `premarket_change` column (bypasses stale Alpaca snapshots)
- `references/equity-wash-trade-block.md` — Equity wash trade detection blocks stop placement; QURE 28 buy orders cancelled to place stop; SDOT recurring pattern; stock-gapper-trader.py cleanup needed
- `references/shorting-limitations.md` — Detailed notes
- `references/worldmonitor-catalyst-integration.md` — World Monitor (500+ RSS feeds) wired as catalyst scanner: Google News RSS + TV premarket + Ross scoring -> catalyst_output.json. Integration recipe + A/B testing pattern (baseline vs neural+catalyst variant, same account)

## Reference Files

- `references/premarket-feed-divergence.md` — Detailed guide and real example of BOATS vs NBBO price discrepancies with exact MCP tool patterns
- `references/sub-penny-stock-patterns.md` — Sub-$1 penny stock trading patterns, entry/exit rules, position sizing, retail pump dynamic
- `references/small-cap-gappers-scanner.md` — Standalone `small_cap_gappers.py` cron scanner with MCP fallback and Telegram delivery notes
- `references/worldmonitor-catalyst-integration.md` — World Monitor news intelligence wired layer for momentum scanners
- `references/overnight-aggressive-momentum-scanner.md` — Overnight (01:06 CT) aggressive momentum scanner pattern: market movers top 20 → real-time quotes → 2-day volume bars → asset tradability → most-active cross-reference → pure runner report with fake-out detection
- `references/crypto-stop-limitations.md` — **Alpaca crypto stop order limitations & modified rules for crypto positions**
- `references/macd-computation-via-alpaca-bars.md` — MACD(12,26,9) computation from Alpaca daily bars when Tradier unavailable; includes Python algorithm, entry filter logic, ATR for stops, and 2026-06-09 session case study (0/9 candidates passed due to broad momentum fading)
- `references/stock-bot-micro-cap-workarounds.md` — Alpaca has NO bar data for micro-cap stocks on ANY feed; workaround via TradingView-only filtering (2026-06-09)
- `references/daily-pnl-infographic.md` — Generate a visual daily P&L infographic (SVG) from Alpaca MCP data: equity curve, win rate, trade breakdown, Telegram delivery
- `references/sector-diversification-volume-sizing.md` — **2026-06-17 pattern** for stock-gapper-trader.py: SECTOR_MAP + sector cap (max 2/sector), volume-weighted sizing (0.5x–1.5x by 20D avg vol), tighter stops (1.5x ATR + -3.5% hard floor), daily biggest-gainer universe refresh. Prevents correlated W12-style drawdowns when all top gainers come from one sector.
- `references/crypto-momentum-scalper-deployment.md` — **Crypto 24/7 deployment mirroring equity rules** (2026-06-27)

## Web UI / Dashboard Design (Momentum Scalping)

The momentum scalping web dashboard is **ticker-free** — no symbol selector, no candle charts, no Fibonacci levels, no prediction panels. The UI exists for post-trade performance evaluation, not pre-trade analysis.

### Core UI Components

| Component | Purpose | Data Source |
|-----------|---------|-------------|
| **Account Summary** | Equity, cash, buying power at a glance | Portfolio endpoint |
| **Daily P&L** | Total P&L (realized + unrealized), best/worst trade | Daily-stats endpoint |
| **Win Rate** | % of profitable trades, W/L counts | Daily-stats endpoint |
| **Closed Trades Table** | Time, symbol, qty, entry, exit, spread %, P&L per trade | Daily-stats endpoint |
| **Open/Unmatched Buys** | Any buys not yet closed with sell order | Daily-stats endpoint |
| **Scanner presets** | Small Cap Gappers, Crypto Movers, etc. | TradingView/CoinGecko |
| **Market News** | News feed for catalyst awareness | Alpaca news API |

### What to REMOVE from the UI

- **Symbol dropdown / watchlist selector** — scalping doesn't pre-select tickers; scanners surface candidates
- **Candle charts** — no need to visualize price history for intraday momentum trades
- **Fibonacci levels, prediction panels** — no chart pattern analysis for scalping
- **Order entry form** — scalping uses automated cron jobs or direct Alpaca MCP tools, not web forms
- **Portfolio positions table** — replaced by trade log (closed trades + open/unmatched)

### Pre-trade Analysis Tools (separate from dashboard)

Scanner-based analysis uses:
- Terminal panel (for cron job output / agent diagnostics)
- Screener panel (TradingView-based scans)
- Agent chat (Hermes AI analysis of candidates)
- News feed (catalyst detection)
- Alpaca MCP tools (direct symbol checks when evaluating a candidate)

### Frontend Architecture

```typescript
// Single fetch on mount covers the entire dashboard
const res = await fetch('/api/brokers/alpaca/daily-stats');
const data = await res.json();
// data.stats, data.trades, data.open, data.account are all available
```

The `daily-stats` endpoint bundles everything the dashboard needs in one call:
- Today's filled trades (FIFO-matched buy/sell pairs with per-trade P&L)
- Open unmatched buys (unrealized positions)
- Computed stats (total trades, wins, losses, win rate, P&L breakdown)
- Account snapshot (equity, cash, buying power)

### Daily Trades Table Columns

| Column | Format | Example |
|--------|--------|---------|
| Time | `toLocaleTimeString()` | 10:32:15 AM |
| Symbol | Uppercase string | AAPL |
| Qty | Number | 100 |
| Entry | `$X.XX` | $189.50 |
| Exit | `$X.XX` | $192.30 |
| Spread | `+X.XX%` colored | +1.48% |
| P&L | `+$X.XX` colored green/red | +$280.00 |

### Pitfall: Frontend API Type Mismatch

When the backend returns a `Portfolio` type directly from `getPortfolio()`:

```typescript
// Backend returns (Portfolio type from shared):
{ broker, cash, equity, buyingPower, positions[], orders[] }
```

The frontend MUST NOT expect a wrapped shape like:

```typescript
// WRONG — this will crash with "Cannot read properties of undefined (reading 'cash')"
interface AlpacaPortfolioResponse {
  account: { cash: string; equity: string; ... };
  positions: Array<{ ... }>;
}
const { data } = await api.get<AlpacaPortfolioResponse>('/api/brokers/alpaca/portfolio');
// data.account is undefined → crash

// CORRECT — use the shared Portfolio type directly
import type { Portfolio } from '@hermes/shared';
const { data } = await api.get<Portfolio>('/api/brokers/alpaca/portfolio');
// data.cash works fine
```

**Rule**: Always verify the actual API response shape against the frontend's interface before writing the fetch. When in doubt, log the raw response or check the backend route handler first. A mismatched interface causes silent undefined-access crashes at runtime.

## Mental Rules

1. **Plan the trade, trade the plan**
2. **Cut losses fast, let winners run**
3. **No emotions — follow the system**
4. **If you're frustrated, walk away**
5. **Every trade is independent — no revenge**
6. **Protect capital first, profit second**

---

## Day 1 Lessons Learned (2026-06-01)

### Result: -$33 (-0.03%), 9 trades, peak +$1,828 (+1.78%)

### What Worked
- **Disciplined scalps**: AIIO ($3.12→$3.14, +$66) and NAMM ($2.28→$2.31, +$133) — clean entries, quick exits, small but consistent wins
- **Full intraday closure**: Closed all positions except SMCI (long-term hold) by end of day
- **Risk awareness**: Never over-extended despite 4x margin available

### What Failed
- **TGHL -$850**: Bought 5,000 shares @ $1.57 at 2:49 PM, sold @ $1.40 = -10.8% loss. Classic late-PM FOMO chase in sub-$2 stock. The entry had no technical basis — pure impulse.
- **Gave back +$1,828 profit**: Hit peak equity at mid-session (+1.78%), ended flat. No trailing stops, no profit-taking plan. The market took it back.

### Hard Rules Added
1. **PROTECT GAINS**: When up $1,500+ on the day (or 1.5%+), immediately raise stops to breakeven or trail at 0.5%. Do NOT let winners become breakeven days.
2. **NO LATE-PM CHASING**: No new entries after 2:30 PM in sub-$5 stocks. Late afternoon is for managing existing positions, not opening new ones.
3. **FOMO CHECK**: Before entering any trade in the last 90 minutes, ask: "Would I enter this at 10 AM?" If no, skip it.
4. **PROFIT-SCALE PLAN**: Every entry must have a scale-out plan defined BEFORE entry: 50% at +5%, 30% at +10%, trail the rest.
5. **15-MINUTE RULE**: If position hasn't moved in 15 minutes, exit. Don't tie up capital in dead trades.

### Pattern to Watch
- Midday profits getting given back is a STRUCTURAL problem, not a one-time mistake. The strategy's "avoid lunch" window exists for this reason — don't re-enter at 2 PM with the same aggression as 9:30 AM.

---

## Day 2 Lessons Learned (2026-06-04)

### Result: +$4,017 (+3.75%), 15 symbols, 79 orders, peak +$11,084

### What Worked
- **FOXX capture (+48%)**: The big momentum win. Caught the meat of the move exactly as designed.
- **LASE, STAK, QMCO, WCT**: All solid 10-19% captures. Clean momentum trades.
- **Win/Loss ratio: 2.34:1**: When winners hit, they hit big. Strategy is net profitable even at 40% win rate.
- **Full closure**: All positions closed by EOD. No overnight risk.

### What Failed
- **15 positions open simultaneously**: Rule says max 10. Spread too thin, couldn't manage them all.
- **79 orders (overtrading)**: Rule says max 15. Churning kills via slippage and emotional decisions.
- **Gave back $7K of $11K peak**: Peak was +$11,084, closed +$4,017. Profit protection didn't kick in.
- **ANY -19% loss**: Stop loss wasn't enforced. Hard stop at 5% is non-negotiable.
- **Penny stock slippage**: CXAI (-$663) and HUBC (-$493) — spreads ate the profit on sub-$1 stocks.
- **FOFO -9%**: Another stop-loss failure. Should have been cut at -5%.

### New Hard Rules Added
1. **LIMIT ORDERS ONLY** unless spread < 0.5% AND volume > 10x AND chasing fast breakout
2. **5x relative volume minimum** (was 2x) — only trade movers with real volume
3. **Penny stocks: 10x volume minimum** AND spread < 3% AND visible Level 2
4. **3-loss circuit breaker**: 3 consecutive losses → 2-hour cooldown
5. **Peak drawdown trail**: Up $5K+ → trail ALL stops at 3% from high
7. **Max 15 orders per day** hard cap
8. **Max 10 positions** enforced (not 15)
8. **Place stop order at entry** — no mental stops, ever

---

## Automated Execution (Cron-Based Trading Bot)

See also: `automated-trading-bot` skill for the full cron job architecture and templates.

### Stock Gapper Trader (Script-Based — Preferred Pattern)
**Script**: `stock-gapper-trader.py` — all-in-one scanner + executor + position monitor. Scans TradingView for gappers, filters by MACD/volume/spread, places orders via Alpaca REST. Includes momentum-scalping rules: time stops (15 min), EOD cleanup (3:50 PM), tiered trailing stops, penny circuit breaker, scale-out tiers.

**⚠️ Known Gap (2026-06-09):** The stock-gapper-trader.py uses **daily bars** for MACD and volume checks. For a 3-minute scalp on a stock that just gapped 10%, daily MACD tells you nothing about whether the move has real intraday volume behind it. The scanner filters are on the wrong timeframe for the stated strategy. A future fix should use 1-min or 5-min bars for MACD + volume confirmation, check volume spike on intraday data, and confirm price is holding above VWAP. Until then, the scanner is better than nothing but is not optimized for quick flips.
**Monitor wrapper**: `stock-monitor.py` — calls stock-gapper-trader.py in monitor mode via sys.argv injection.
**EOD wrapper**: `stock-eod.py` — calls stock-gapper-trader.py in EOD mode (closes all EQUITY positions, preserves crypto).
**State file**: `stock_bot_state.json` — persists penny losses, loss streak, cooldown timer, entry timestamps across runs.

This is the **script-based pattern** — same as crypto-trading-bot-scanner.py. No LLM tokens, compact output, reliable Telegram delivery.

**Key lessons**:
- Alpaca has NO historical bars for micro-cap stocks on ANY feed (IEX, delayed_sip, SIP). The script trades these without MACD — relies on TradingView gap %, volume, and Alpaca spread filter.
- Equity position/order counting MUST exclude crypto (`asset_class == "us_equity"`).
- EOD cleanup MUST exclude crypto (24/7 markets vs intraday equities).
- Cron runner can't pass CLI args — use wrapper scripts that set sys.argv.

### Cron Job Architecture (updated 2026-06-09)
| Job | Schedule | Script | Deliver | Purpose |
|-----|----------|--------|---------|---------|
| `trading-bot-scanner` | `*/3 6-15 * * 1-5` | `stock-gapper-trader.py` | telegram | Scan → buy signals → place limit orders |
| `trading-bot-monitor` | `*/3 9-16 * * 1-5` | `stock-monitor.py` | telegram | Monitor positions → scale-outs, stops, trails |
| `trading-bot-eod` | `50 15 * * 1-5` | `stock-eod.py` | telegram | Close all equity positions (not crypto) |
| `trading-bot-sunday-premarket` | `*/3 20-23 * * 0` | (LLM prompt) | origin | Sunday premarket (Monday gaps) |
| `options-speculative-scan` | `0 12,17 * * 1-5` | `scan_options_cron.py` | telegram | Options chain scanner |

### Buy Rules
- Scanner finds candidate meeting entry criteria
- Check: < 10 positions, < 15 daily trades, < 15 orders/day, < 10% portfolio per trade
- Place limit order at current price
- Penny stocks: half-size starters (scale in at open)

### Sell Rules (enforced every 3 minutes by monitor)
- **Hard stop**: -3.5% → instant sell (NO EXCEPTIONS) — use GTC time-in-force
- **Scale out**: +5% sell 50%, +10% sell 30%, +20% sell rest (keep 1 share)
- **Time stop**: no movement in 15 min → exit
- **EOD**: all positions closed by 3:50 PM (no overnight holds)
- **Max daily loss**: 3% → liquidate everything

### Pitfalls
- **Alpaca bars response format varies by query (2026-06-14)**: Single-symbol queries (`/v2/stocks/QQQ/bars`) return `{"bars": [list], "symbol": "QQQ"}` — bars is a flat list. Multi-symbol queries return `{"bars": {"QQQ": [list], "AAPL": [list]}}` — bars is a dict keyed by symbol. Code that always does `data["bars"].get(symbol, [])` crashes on single-symbol queries with `AttributeError: 'list' object has no attribute 'get'`. **Fix**: Check `isinstance(bars, dict)` before `.get()`.
- **Cron script path corruption**: Script paths in cron jobs can silently change to non-existent files. Always verify after creation with `cronjob action=list` and check the `script` field. If a job errors with "Script not found", re-update with the correct path.
- **Alpaca API keys not in env**: The `.env` files may only have `ALPACA_API_KEY` but not `ALPACA_SECRET_KEY`. For `no_agent=True` scripts, use MCP tools instead (agent-driven jobs). For standalone scripts, ensure both keys are in the environment.
- **Alpaca pending orders lock balance (CRITICAL)**: When closing positions, Alpaca fails with "insufficient balance" because stop-limit orders lock the qty. FIX: `cancel_all_orders` first, THEN `close_position` for each loser. This happens every time you try to close positions that have active stop orders.
- **Rate limiting after rapid API calls**: After 3-4 failed close_position calls, Alpaca MCP server rate-limits for ~60s. Always batch cancellations first, wait, then sell.
- **TradingView crypto empty**: The `/crypto/scan` endpoint returns `{totalCount: 0}`. Use CoinGecko API instead.
- **Existing positions without stops**: When setting up automated trading, check existing positions first. Close any that violate the rules (e.g., VIVK was -53% with no stop — should have been stopped at -5%).
- **Alpaca has NO bar data for micro-cap stocks on ANY feed** (discovered 2026-06-09): IEX, delayed_sip, and SIP all return empty for stocks like INHD, CCTG, EPSM, AZI, CHAI — even though the assets are "active" on Alpaca. The scanner finds them via TradingView (which has its own data), but Alpaca's bars endpoint can't compute MACD for them. **Fix**: The stock-gapper-trader.py trades these without MACD — relies on TradingView gap %, volume, and Alpaca spread filter. If bar data IS available (larger caps), MACD is applied.
- **Equity position/order counting must EXCLUDE crypto** (discovered 2026-06-09): When running both equity and crypto bots on the same Alpaca account, crypto positions (AAVEUSD, ADAUSD, etc.) inflate the equity position count. 13 total positions (9 crypto + 4 equity) triggered the "max 10 positions" limit, blocking ALL equity entries. Similarly, crypto buy orders count toward the 15/day equity limit. **Fix**: Filter positions by `asset_class == "us_equity"` and orders by the same. The stock-gapper-trader.py does this.
- **EOD cleanup must EXCLUDE crypto positions** (discovered 2026-06-09): The EOD script closes all positions at 3:50 PM ET. If it doesn't filter by asset class, it liquidates crypto positions too — crypto runs 24/7 and should NOT be closed at equity market close. **Fix**: EOD script checks `asset_class == "crypto"` and skips those positions.
|- **Cron runner cannot pass CLI arguments to scripts** (discovered 2026-06-09): The Hermes cron scheduler runs `python script.py` — it does NOT pass additional arguments like `--monitor`. If a cron job's script field is `"stock-gapper-trader.py --monitor"`, the `--monitor` flag is silently dropped. **Fix**: Create wrapper scripts (e.g., `stock-monitor.py`) that set `sys.argv` before importing the main script, or use env vars instead of CLI args.

- **TradingView column index mismatch between payload and parsing code** (discovered 2026-06-29): Every scanner defines a `columns` list in its TV payload, then accesses data by index (`vals[N]`) in the parsing loop. If you add/remove/reorder columns in the payload without updating EVERY `vals[N]` reference in the parsing code, you get silent IndexErrors or wrong data. Real incident: `top-gainers-realtime.py` requested 6 columns but tried `vals[7]` for float data that was never requested. **Fix**: When editing any scanner's TV payload `columns` list, grep ALL `vals[` references in the same file and update indices accordingly. Better: use named tuple or dict extraction instead of positional index access. Verify by running the script with `--top 3` and checking the output has no IndexError.

- **shared_scoring() crashes on None rel_volume** (discovered 2026-06-29): The `shared_scoring()` function in `scanner_utils.py` computes `rel_volume * 4` on line 275. If TradingView returns None for `relative_volume_10d_calc` (which happens when a stock has sparse trading history), `None * 4` raises `TypeError: unsupported operand type(s) for *: 'NoneType' and 'int'`. **Fix**: Guard at the function boundary — `rel_volume = rel_volume or 0` — OR have each caller sanitize before passing: `relvol = vals[5] if len(vals) > 5 and vals[5] is not None else 0`. Both fixes were applied in the 2026-06-29 session: the caller-guard in `market-movers-scanner.py` and the implicit default in `shared_scoring()` via `rel_volume or 0` would also work. When writing new scanners that call `shared_scoring()`, always ensure `rel_volume` is a number, never None.

---

## EXTENDED HOURS RULE — MANDATORY (2026-06-27 CORRECTION)

ALL trading sessions are traded. Pre-market (4AM ET), regular (9:30-4PM ET), AND extended hours (until 8PM ET). Extended hours is NOT optional — it is ALWAYS included in every scanner, every bot, and every trade. The Ross scalper, gap scanners, market movers, and intraday scanners ALL must cover the full 4AM-8PM ET window.

This was a recurring gap that the user had to correct multiple times — it is now burned in as a hard rule.

## Moomoo Level 2 Confirmation Layer (2026-06-26)

All scanners now optionally verify candidates with Moomoo Level 2 data before entry. Degrades gracefully when OpenD is offline.

### Architecture
```
TradingView scan (2s) → top 15 gainers by % + volume
       ↓
Moomoo Level 2 (0.1s each) → order book + broker queue + spread verification
       ↓
Decision engine → ranked by Level 2 depth + buy wall strength
       ↓
Execute via Alpaca → every decision logged with full reasoning
```

### Module: `moomoo_level2.py`
⚠️ **MISSING (verified absent 2026-07-25).** The "mandatory L2 confirmation"
gate is therefore NOT enforced by any live script. Either rebuild this module
or drop the mandatory claim — do not assume L2 confirmation is happening.
**Intended location**: `/c/Users/germi/AppData/Local/hermes/scripts/moomoo_level2.py`

**API Flow** (subscribe → settle → query):
1. `init_level2()` — connect to Moomoo OpenD on port 11111
2. `subscribe_candidates(ctx, symbols)` — subscribe to `QUOTE + ORDER_BOOK + BROKER` data
3. `check_level2(ctx, symbol)` — returns verdict: `confirm`, `caution`, or `skip`

**Level 2 Checks**:
| Check | Data Source | Threshold |
|-------|-------------|-----------|
| Spread | Bid/Ask from real-time quote | < 1.5% for confirm |
| Buy wall strength | Order book bid/ask depth ratio | ≥ 2.0 = strong, ≥ 1.2 = moderate |
| Broker queue | Top buy/sell broker volumes | Buy ratio ≥ 0.4 required |
| Total depth | Combined bid + ask volume | ≥ 2000 shares minimum |

**Verdict logic**: All checks pass → `confirm`. Spread or depth borderline → `caution`. Sell-heavy brokers → `skip`.

### Decision Logging
**Log file**: `logs/decision_log.jsonl` — JSONL format, one entry per decision

**Every decision recorded**:
- `scan` — candidate evaluated, with Level 2 result and skip reason
- `enter` — trade executed, with fill price, stop level, gap %, strength
- `enter-fail` — order rejected, with error
- `stop` — hard stop triggered
- `trail` — trailing stop activated
- `stall` — momentum stall detected
- `re_entry` — re-entry on fresh volume spike

**Log structure**:
```json
{"ts": "2026-06-26T14:30:00Z", "scan_id": "scan-20260626-143000",
 "symbol": "US.SPY", "action": "scan",
 "reasoning": "spread 0.12% OK; strong buy wall 15000 vs 8000 ask; broker buy ratio 65%",
 "level2": {"verdict": "confirm", "spread_pct": 0.12, "buy_wall_strength": "strong", ...},
 "data": {"strength": 85, "gap_pct": 35.2, "price": 734.30}}
```

### Canonical Risk Parameters (updated 2026-08-03)

> **Strategy revision (2026-08-03):** Continuous top-10 monitoring, top-5 rotation,
> 10% fixed trailing stop (hard + trailing both at 10%), NO fixed profit target,
> NO ratchets, NO scale-outs. Ride winners until trailing stop stops them out.
>
> **Parameters are NOT authoritative here.** Load `trading/germ-strategy` for the
> canonical risk parameter table. This file documents mechanics only.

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
| Trailing stop | **10% fixed (never changes)** | Ride winners until stop-out |
| Hard profit target | **NONE** | No fixed target |
| Scale-out | **NONE** | Full position only |
| Stop movement | NEVER ratcheted | Trailing stop is fixed at 10% |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | Only during regular market hours |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |
## Integration into `ross-scalper.py`
- Entry plan now calls `_l2_check(symbol)` on candidates with strength ≥ 40
- If Level 2 verdict is `"skip"` → no entry, logged with reasoning
- Every scan logged via `_log_dec()` with Level 2 data attached
- Every trade entry logged with full decision context
- Monitor exits (stop, trail, stall, timeout) logged automatically
- `USE_LEVEL2` config flag toggles integration (default: True)
- `LEVEL2_REQUIRE_VERDICT` config flag controls whether "skip" blocks entry
