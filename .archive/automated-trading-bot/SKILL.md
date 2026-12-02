---
name: automated-trading-bot
description: Cron-based automated trading bot architecture — scanners, signal detection, order execution, position monitoring, EOD cleanup, sell-off detection, live WebSocket data feed, MACD filter.
tags: [trading, automation, cron, alpaca, bot, sell-off, macd, live-data]
related_skills: [momentum-scalping-strategy, crypto-trading-bot, cron-scripting-patterns, self-improving-agent]
---

# Automated Trading Bot

Cron-based trading automation using Hermes cron jobs + Alpaca MCP tools + Tradier API. Scans for signals, places orders, monitors positions, enforces stops, detects sell-offs in real-time via WebSocket.

## System Architecture (3 Systems, 3 Accounts)

**This skill governs System 1: Hermes Agent (Main)**
- Local-first orchestrator running on Windows (MSYS)
- Controls all cron jobs, scans, and order execution via Alpaca MCP
- Account: PA3KYCQ9AO80 (paper, $111K, 4x margin)

**System 2: Hermes-Trading (Cloudflare Worker)** — web dashboard.  
**System 3: Moomoo** — paper/live via OpenD.

**4 Hermes profiles** execute the jobs (alpaca-crypto merged into hermes-trading):

### User Preferences (v2.4)
- **Position sizing:** 3-5% of account for high-conviction plays, larger on gappers
- **Premarket is critical:** "That's where the biggest action of the day happens"
- **Entry timing:** "Wait for a pullback and gap up" — don't chase initial spikes
- **Sub-$1 stocks:** Long only, ride retail, quick flips, wide spreads normal
- **NO hardcoded symbols in scanners:** Never hardcode AAPL, NVDA, etc. — always use dynamic screener APIs
- **Dynamic symbols only:** Top gainers, unusual volume, screener API filters
- **Volume and momentum are PRIMARY buy indicators** (2026-06-09): Not MACD, not % change, not sparkline data. If volume isn't confirming the move and momentum isn't real, don't buy. This applies to BOTH crypto and equity scanners.

## Architecture
```
Scanner scripts (no_agent) → [SILENT] when empty
         ↓
TradingView Broad Scan → top gainers by % + volume (2s, 10K+ stocks)
         ↓
Moomoo Level 2 Confirmation → order book + broker queue on each candidate
         ↓
Decision Engine → enter/skip based on Level 2 triggers + price/volume ranking
         ↓
Trading Bot (agent-driven cron) → Place Orders via MCP
         ↓
Position Monitor (agent, 1-3 min) → Sell-off detector → Enforce stops/targets
         ↓
Sell-off Detector (script, 1 min) → Silent until signal triggers
         ↓
Live Data Feed (WebSocket) → Real-time trades/quotes/bars
         ↓
Decision Logger → Every scan + trade logged with detailed reasoning (JSON)
         ↓
EOD Cleanup (agent, 3:50 PM) → Close everything
```

## Related Skills
- `momentum-scalping-strategy` — detailed trading rules and entry patterns
- `crypto-trading-bot` — 24/7 crypto trading (CoinGecko, Alpaca crypto, adjusted MACD)
- `tradier-api` — Tradier Brokerage market data (quotes, options/ORATS, history)
- `tradingview-widget` — TradingView chart embed snippets for manual oversight
- `vision-scanner` — Hybrid TradingView API + vision-based analysis
- `cron-scripting-patterns` — cron path, workdir, delivery, and no_agent troubleshooting
- `cufolio` — GPU-accelerated Mean-CVaR portfolio optimization (cuOpt)
- `crypto-momentum-strategy` — crypto-specific momentum scalping rules
- `copilotkit-agui` — AG-UI protocol for real-time agent-to-frontend streaming
- `writing-plans` — TDD implementation planning for complex multi-phase deployments
- `self-improving-agent` — self-reflection, verification, proactive behavior
- `honcho` — cross-session memory
- `ruflo` — AgentDB, autopilot, neural, swarm, hive-mind

## Multi-Agent Architecture

Multiple Hermes gateway profiles can share the same code base. See `references/4-agent-trading-architecture.md` for the full pattern: source-tagged logging, shared scripts, unified dashboard, per-agent role definitions, and universal bootstrap template.

### Broker Account State Memory (2026-06-29)

**Problem:** Agent repeatedly failed to recall Moomoo account details across sessions. Account state was only in Honcho observations (scattered) and in-session context (ephemeral). Memory tool and AgentDB had nothing.

**Rule:** After ANY session that discovers or modifies broker account state, save a structured summary to the Memory tool BEFORE the session ends. Format:

```
<Broker>:
- Paper: <type> <balance> <positions>
- Live: <type> <balance> <status>
- SDK: <version>
- Gateway: <port> <up/down>
- Role: <execution flow>
```

This is a first-class durable fact, not optional. See `hermes-trading-architecture/references/broker-account-memory-policy.md` for the full pattern.

## Scanner Inventory: Where the Scans Live

When the user asks “where the scans,” do not answer from memory alone or from top-level copies. Use this quick audit:

1. **Cron source of truth:** run `cronjob action=list` and inspect `script`, `workdir`, `enabled`, `last_run_at`, `last_status`, and `last_delivery_error`.
2. **Active script folder:** in this setup, scanner scripts live in `C:/Users/germi/AppData/Local/hermes/scripts/`.
3. **Run output folder:** scanner stdout/stderr is timestamped under `C:/Users/germi/AppData/Local/hermes/scripts/logs/`.
4. **Top-level copies are not authoritative:** `C:/Users/germi/crypto-momentum-scanner.py` and `C:/Users/germi/premarket-alert.py` may exist, but cron jobs use the `AppData/Local/hermes/scripts` versions.
5. **Separate scanner failure from delivery failure:** if `last_delivery_error` says `platform 'telegram' not configured/enabled`, report that as a delivery/profile issue, not as proof the scanner logic failed.
6. **Do not confuse silence with absence:** a log with `STDOUT: (none)` means the script ran silently/empty for that run. Say "silent/empty output," not "no scan."
7. **Call out disabled jobs:** if scanner cron jobs are disabled, explicitly say they exist but are not currently live.
8. **28 total jobs as of 2026-06-24** — all crypto removed (7 jobs deleted), 4 new market scanners added (gap-scanner-premarket, gap-scanner-market, gap-scanner-sunday, market-movers-scanner). Options scanners upgraded to v4 (aggressive momentum focus). For full schedule see Complete Cron Schedule section.

Observed 2026-06-16 06:21 CT: most scanner cron jobs were disabled; only `script-loop-runner` and `scanner-auto-optimizer-daily` were enabled. Latest crypto mover output showed no hot signals with five notable movers; latest stock gapper output was silent.

See `references/scanner-inventory-reference.md` for the canonical scanner file list, log locations, and latest observed output.
See `references/scanner-utils-architecture.md` for the shared `scanner_utils.py` module that consolidates duplicate fetch/format/session logic across all scanner scripts.tils.py` module that consolidates duplicate fetch/format/session logic across all scanner scripts.
See `references/crypto-stop-monitor-voice-alert-pattern.md` for the 24/7 crypto stop monitor delivery pattern (text + voice for hard stops).

## Sell-Off Detector (Added 2026-06-06)

1-minute cron that monitors ALL open positions for sell-off indicators. Silent until a signal triggers.

**Script:** `C:\Users\germi\AppData\Local\hermes\scripts\sell-off-detector.py`  
**Cron:** `sell-off-detector-1min` — `*/1 9-16 * * 1-5`

### Sell-Off Signals (any ONE triggers alert)

| Signal | Threshold | Output |
|--------|-----------|--------|
| 🔴 HARD STOP | P&L < -5% from entry | Immediate SELL order |
| 🔴 FLASH CRASH | Drop >3% in last 5 minutes (from snapshot) | Alert + hard stop suggestion |
| 🟡 FAST DROP | P&L < -3% + accelerating (negative delta) | Alert |
| 🟡 GAVE BACK | Near breakeven (-1% to +0.5%) after being up >2% | Alert — monitor closely |
| MACD crossunder | Computed from live 1-minute bars via WebSocket | Alert |
| Volume spike | Bar volume > 3× running average (from live feed) | Alert |

### How It Works
1. Fetches current positions via Alpaca REST API (direct curl, no MCP dependency — works in no_agent=True scripts)
2. For each position, checks: `unrealized_plpc`, `current_price` vs `avg_entry_price`, latest snapshot data
3. Compares against hard thresholds (-5% stop, -3% fast drop, breakeven giveback)
4. If any signal triggered: outputs alert text (delivered via cron)
5. If nothing triggered: outputs `[SILENT]` — zero delivery cost

### Crypto Scanner: Simulated vs Real Orders (CRITICAL)
The `crypto-trading-bot-scanner.py` was originally written to **print** simulated order instructions as text rather than actually calling the Alpaca API. This meant the cron job would report "ready to trade" but never place an order.

**Fix applied 2026-06-06**: Rewrote the script to:
1. Load both `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` from `config.yaml`
2. Place actual **market buy** orders via Alpaca REST API (`POST /v2/orders`)
3. Place **stop_limit sell** orders at -8% stop immediately after buy
4. Check existing positions and open orders before placing new ones
5. Map CoinGecko symbols to Alpaca pairs (`ALPACA_CRYPTO_PAIRS` dict)

**Verification**: Run `python3 crypto-trading-bot-scanner.py` and check Alpaca orders for real fills.

### Alpaca REST API Fallback Pattern
The sell-off detector uses direct `curl` to `https://paper-api.alpaca.markets/v2/positions` with `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY` headers. This bypasses the need for MCP tools in no_agent=True scripts. Credentials are extracted from `config.yaml` at runtime.

## Live Data Feed — Alpaca WebSocket (Added 2026-06-06)

Real-time streaming market data via Alpaca's WebSocket API. Free tier allows 30 simultaneous symbols.

**Script:** `C:\Users\germi\AppData\Local\hermes\scripts\live-data-feed.py`  
**Endpoint:** `wss://stream.data.alpaca.markets/v2/`  
**Install:** `pip install websockets` (already installed)

### Channels
| Channel | Data | Use Case |
|---------|------|----------|
| `trades` | Every fill (side, price, size) | Real-time execution tracking |
| `quotes` | Bid/ask (NBBO) | Spread monitoring, flash crash detection |
| `bars` | 1-minute aggregates (OHLCV) | MACD computation, volume spike detection |

### Auto-Subscription Logic
The feed auto-selects the most relevant 30 symbols from:
1. Current Alpaca positions (if any)
2. Top TradingView scanner movers (via screener API)
3. Top CoinGecko volume movers (crypto pairs)
4. Major indices + crypto fallbacks (QQQ, SPY, BTC/USD, ETH/USD, etc.)

### Volume Spike Alert
For every 1-minute bar, the feed computes a running volume average (last 5 bars). If current bar volume > 3× average, it prints a `🚀 VOL SPIKE` flag. Crypto and equities both monitored.

### Wide Spread Alert
If bid/ask spread > 5%, prints a `⚠️ WIDE SPREAD` flag. Liquidity crisis detection.

### Reconnection
Auto-reconnects on disconnect with exponential backoff (5s → 10s). Keeps running indefinitely.

## MACD Filter (v2.4)

**Only enter a position when MACD confirms upward momentum.** This prevents entering during fade.

**⚠️ Timeframe matters (2026-06-09):** For 3-minute scalps, daily-bar MACD is the wrong timeframe. A stock can have bullish daily MACD but intraday volume is drying up and momentum is fading. For scalping, use 1-min or 5-min bars for MACD. For swing trades (multi-day holds), daily bars are appropriate.

### Entry MACD Criteria
1. **MACD line > Signal line** (daily timeframe) — bullish crossover must be active, not imminent
2. **Histogram rising** — histogram[i] > histogram[i-1] (last day's momentum increasing)
3. **No 3+ consecutive histogram drops** — if histogram has fallen for 3+ consecutive days, the trend is fading; skip

### MACD for Crypto (Adjusted Periods)
Crypto is 24/7 — use shorter EMA periods:
- **1h candles**: MACD(12,26,9) — short-term scalping
- **4h candles**: MACD(12,26,9) — medium-term swing trades
- **1d candles**: MACD(6,13,5) — crypto equity analysis (half standard periods)

See `crypto-trading-bot` skill for full crypto MACD workflow.

### Data Sources for Bar Data
- **Tradier (preferred)**: `GET /markets/history?symbol=X&interval=daily&start=60d_ago`
- **Alpaca**: `mcp_alpaca_get_stock_bars(symbols=X, timeframe="1Day", limit=60)`
- **CoinGecko**: sparkline data in `/coins/markets` response (for crypto)

### MACD Computation Reference
See `references/macd-computation.md` for the exact EMA/SMA formulas, Python implementation, and validation test cases.
See `references/macd-analysis-script.md` for the production MACD analysis script that reads cached Alpaca MCP results, computes all metrics (MACD, ATR, RelVol, $Vol, Spread%), and applies the full trading bot filter criteria.

---

### Pre-Market Execution Pattern (2026-06-09 — Standardized)

**Entry Orders (Pre-Market 4:00-9:30 AM ET):**
1. **Limit BUY at bid + 1 tick** with `extended_hours=true`
2. **Stop order (sell stop)** WITHOUT `extended_hours` — queues for 9:30 AM regular session
3. **Scale-out limit sells** WITHOUT `extended_hours` — queue for regular session

**Why this pattern:**
- `extended_hours=true` on entries catches pre-market liquidity
- Stop orders rejected in extended hours (422 error) — must queue for regular session
- Scale-outs queue for regular session where liquidity is better
- Market/stop orders NEVER work in pre-market — must use LIMIT at bid for immediate exits

**Hard Stop Execution in Pre-Market (if -5% violated before 9:30 AM):**
1. Cancel ALL stale orders on symbol first (full-position stops block scale-outs via `qty_available=0`)
2. Place LIMIT sell at current bid WITH `extended_hours=true`
3. Verify fill — check `filled_avg_price` vs limit

### Position Management Rules — Enhanced (2026-06-09)

**Profit Protection (Automated on every monitor cycle):**
| Trigger | Action |
|---------|--------|
| Unrealized P&L ≥ +$250 | Move stop loss to breakeven (entry price) — cancel existing stops, place new stop at entry |
| Unrealized P&L ≥ +$500 | Activate 3% trailing stop from **current high** (track `high_water_mark` per position) |

**Trailing Stop Implementation (Fixed 2026-06-08):**
- Track `high_water_mark` = max price since entry
- On each monitor cycle: if `current_price > high_water_mark`, update `high_water_mark = current_price`
- Trailing stop = `high_water_mark * 0.97` (3% below high)
- Persist `high_water_mark` in file/state across cron runs

**Scale-Out Execution (Verified 2026-06-09):**
| Trigger | Action | Order Type |
|---------|--------|------------|
| +5% unrealized | Sell 50% @ entry × 1.05 | LIMIT (no extended_hours) |
| +10% unrealized | Sell 30% of remaining @ entry × 1.10 | LIMIT (no extended_hours) |
| +20% from high | Trail 20% remaining at 3% below high | TRAILING_STOP (3%) |

**Stop Order Partition Workflow (CRITICAL — qty_available=0 fix):**
1. Place entry limit order (fills)
2. Place stop_limit for FULL position size (holds all shares → `qty_available=0`)
3. Place scale-out limit orders (50% +5%, 30% +10%) — **FAILS with qty_available=0**
4. **Cancel the full-size stop order**
5. **Replace with reduced stop qty**: `stop_qty = total_qty - scale1_qty - scale2_qty`
6. Now scale-out limits + reduced stop = total position (no overlap)

**Today's Execution (INHD, BYAH, OCC, TDIC):**
| Symbol | Total | Scale1 (50% @ +5%) | Scale2 (30% @ +10%) | Stop (20% @ -5%) |
|--------|-------|-------------------|--------------------|------------------|
| INHD   | 139   | 70 @ $40.73       | 42 @ $42.67        | 27 @ $36.84      |
| BYAH   | 2000  | 1000 @ $1.67      | 600 @ $1.75        | 400 @ $1.47      |
| OCC    | 303   | 152 @ $18.67      | 91 @ $19.56        | 60 @ $16.89      |
| TDIC   | 2000  | 1000 @ $0.63      | 600 @ $0.66        | 400 @ $0.56      |

### Hard Stops (on every monitor cycle):
- **-3.5% hard stop** (user rule, NEVER widen) — place at `entry * 0.965`
- ATR(14)-based stop with -3.5% floor: `max(entry * 0.965, entry - 1.0×ATR)`
- Penny stocks (<$5): same -3.5% rule applies, no wider stops
- **ALWAYS use `time_in_force: "gtc"`** for protective orders (stops, trails). `day` expires at EOD — positions lose protection overnight. Only entry limit orders and EOD cleanup sells use `day`.

### ⚠️ GTC vs DAY Time-In-Force (CRITICAL — 2026-06-13)

**Problem discovered**: The stock bot placed ALL stop/trail orders with `time_in_force: "day"`. These expire at market close. If a position is held overnight (or over a weekend), there is ZERO stop protection the next day. CUPR lost $10.7K (-32.9%) because stops expired and were never replaced.

**Rule — which TIF for which order type:**

| Order Type | TIF | Why |
|-----------|-----|-----|
| Entry limit buy | `day` | Don't want stale buys executing next day at wrong price |
| Protective stop loss | **`gtc`** | Must persist until filled or manually cancelled |
| Trailing stop | **`gtc`** | Must persist until filled or manually cancelled |
| Breakeven stop | **`gtc`** | Must persist until filled or manually cancelled |
| Scale-out limit sell | `day` | Don't want stale sells at old prices |
| EOD cleanup market sell | `day` | One-shot exit, should expire |

**Code pattern:**
```python
# WRONG — stop expires at EOD, position unprotected overnight
api_post("/v2/orders", {
    "symbol": sym, "qty": str(qty), "side": "sell",
    "type": "stop", "stop_price": str(stop_p), "time_in_force": "day"
})

# CORRECT — GTC stop persists until filled
api_post("/v2/orders", {
    "symbol": sym, "qty": str(qty), "side": "sell",
    "type": "stop", "stop_price": str(stop_p), "time_in_force": "gtc"
})
```

**Applied to**: `stock-gapper-trader.py` — all entry stops, mandatory stops, trailing stops, and breakeven stops now use GTC. Scale-out limits and EOD sells remain `day`.

### Circuit Breakers
| Breaker | Threshold | Action |
|---------|-----------|--------|
| 3-Loss in 2h | 3 stopped-out trades within 2 hours | Pause new entries for 2 hours |
| Penny Stock | 2 losses in penny stocks (<$5) | No more penny entries for session |
| Daily Loss | Portfolio P&L ≤ -3% | **LIQUIDATE ALL POSITIONS IMMEDIATELY** |

**Penny Circuit Breaker Persists Across Sessions (2026-06-09):** The 2-loss threshold is evaluated on a **rolling basis**, not daily reset. Monday's 3 losses (RMSG -29.3%, BGMS, TDIC -9.7%) carried into Tuesday and blocked all sub-$5 entries (SUNE +419%, SMTK +107%, NPT +292%, MTEN +71% all rejected). MTEN buy @ $2.80 auto-cancelled. Only resets after full session with no new penny entries.

### ⚠️ EOD Cleanup Must Cancel Orders First (2026-06-13)

**Problem**: The `run_eod()` function placed market sell orders without cancelling existing open orders first. Existing stop/limit orders lock `qty_available` — the market sell either fails or only partially fills.

**Fix**: Before placing ANY EOD sell, cancel ALL open orders for that symbol:
```python
# Cancel all open orders for this symbol first
open_orders = api_get(f"/v2/orders?status=open&symbols={sym}")
if isinstance(open_orders, list):
    for o in open_orders:
        api_delete(f"/v2/orders/{o['id']}")

# THEN place the market sell
api_post("/v2/orders", {
    "symbol": sym, "qty": str(qty), "side": "sell",
    "type": "market", "time_in_force": "day"
})
```

**Why**: Stop orders hold shares via `qty_available`. If a -3.5% GTC stop exists for 5,516 shares, the EOD market sell for 5,516 shares would compete with it. Cancelling first ensures clean execution.

**Applied to**: `stock-gapper-trader.py` — both the inline EOD section (in `run_scanner()`) and the standalone `run_eod()` function now cancel all orders before placing the exit sell.

### Order Limits (Daily)
| Limit | Value |
|-------|-------|
| Max open positions | 10 |
| Max unique stocks/day | 15 (re-entries excluded) |
| Max BUY orders/day | 15 (entries only — sell/stop orders excluded) |
| Max shares/order | 2,000 |
| Position size (starter) | 5% of equity |
| Position size (max) | 10% of equity |
| No new entries after | 14:30 ET (sub-$5 stocks) |
| Re-entry delay | 20 min unless new breakout signal |

**Correction (2026-06-09)**: The "Max 15 orders/day" rule was previously counting ALL orders (buys + sells + stops). Today's session confirmed: **the limit applies to BUY/ENTRY orders only**. Sell orders (scale-outs, stops, hard stops) don't count toward the daily limit. Today: 37 total orders placed, but only 13 BUY orders — within the 15-entry limit.

---

## Cron Job Context: Script-Based (no_agent) vs Agent-Driven

**User preference (2026-06-09): "if anything just add it to the crypto trading bot because that seems to be working"** — the crypto bot's script-based pattern is the gold standard. ALL scanning and trading should use `no_agent=True` scripts. Agent-driven crons are for tasks requiring LLM reasoning (EOD review, complex analysis).

### Cron (no_agent=True) — THE PREFERRED PATTERN
- `trading-bot-scanner`, `fast-peak-scanner`, `sell-off-detector-1min`, `fast-crypto-scanner`, etc.
- Use **direct REST API calls** (urllib/curl) — no MCP, no LLM overhead, no token cost
- Credentials extracted from `config.yaml` at runtime
- Output compact one-liners per action, or stay silent — zero user delivery cost
- Run every 1-5 minutes during market hours
- **Proven reliable**: crypto-trading-bot-scanner.py, fast-market-scanner.py, sell-off-detector.py all use this pattern

### ⚠️ SIGTERM Handling — Mandatory for All Python Cron Scripts (Session 2026-06-09)

**Problem**: The cron runner sends SIGTERM to terminate the Python process after execution. If the script is mid-network-call (urllib.request.urlopen), the interpreter shutdown triggers `RuntimeError: cannot schedule new futures after interpreter shutdown`. This is the cron runner's async HTTP client failing during cleanup.

**Fix — add at the TOP of every Python cron script**:
```python
import signal, os, sys

# Handle SIGTERM gracefully to prevent interpreter shutdown errors
def _handle_sigterm(signum, frame):
    os._exit(0)  # Use os._exit, NOT sys.exit — faster, no cleanup conflicts
signal.signal(signal.SIGTERM, _handle_sigterm)
signal.signal(signal.SIGINT, _handle_sigterm)

# Wrap main block:
if __name__ == "__main__":
    try:
        result = main()
        if result:
            print(result)
    except SystemExit:
        pass
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)
```

**Why `os._exit(0)` instead of `sys.exit(0)`**: `sys.exit()` triggers Python cleanup which can re-enter the same broken state. `os._exit()` terminates immediately at the OS level, bypassing all interpreter teardown.

**Scripts already fixed**: `crypto-trading-bot-scanner.py`, `crypto-stop-monitor.py`, `daily-heatmap-report.py`, `trading-day-review.py`, `fast-crypto-scanner.py`

### ⚠️ Long-Lived SDK Contexts Must Be Closed in `finally` — Or Process Hangs Forever (2026-06-28)

**Problem — silent hang, masquerading as success**: `ross-scalper.py` would print `[L2] Moomoo Level 2 connected`, scan top gainers, return `[SILENT]` (no candidates), then **never exit**. The cron runner's wall-clock timeout eventually killed it with exit=0, masking the hang as a successful run while doing no useful work.

**Root cause**: The Moomoo SDK spawns a **non-daemon** background thread (`Thread-2 (_loop)`) inside `OpenQuoteContext`. When the script's `main()` returned, the interpreter couldn't exit because that thread was still alive, held by the module-level `_LEVEL2_CTX` global.

**Reproduction**: Run the script standalone — it appears to print output but never returns to the shell prompt. `time python ross-scalper.py` shows the process hangs indefinitely after `main()` returns.

**Fix — `try/finally` close pattern**:
```python
def _shutdown_l2():
    """Close Moomoo Level 2 context to release its non-daemon background thread.
    Without this, the process hangs after main() returns because the moomoo SDK
    spawns a non-daemon Thread-2 (_loop) that keeps the interpreter alive.
    """
    if _LEVEL2_CTX is not None:
        try:
            close_fn = getattr(_LEVEL2_CTX, "close", None)
            if callable(close_fn):
                close_fn()
        except Exception:
            pass
        globals()["_LEVEL2_CTX"] = None


if __name__ == "__main__":
    try:
        main()
    finally:
        _shutdown_l2()
```

**Applies to ANY long-lived SDK context**, not just Moomoo:
- `OpenQuoteContext` / `OpenSecTradeContext` / `OpenCryptoTradeContext` (moomoo SDK)
- `alpaca_trade_api.StreamConn` (Alpaca legacy stream)
- `websockets.WebSocketClientProtocol` (if held open at module scope)
- Any client that creates a non-daemon background thread on init

**Verification — explicit hang test** (TDD pattern):
```python
# scripts/tests/test_<script>_termination.py
import subprocess, unittest, time

HANG_BUDGET_SEC = 30

class TerminationTest(unittest.TestCase):
    def test_terminates_when_scan_empty(self):
        start = time.time()
        r = subprocess.run(
            [sys.executable, "-u", SCRIPT_PATH],
            capture_output=True, text=True, timeout=HANG_BUDGET_SEC,
            cwd=str(SCRIPT_DIR),
        )
        self.assertLess(
            time.time() - start, HANG_BUDGET_SEC,
            f"{SCRIPT} hung; output before hang: {r.stdout[:300]!r}",
        )
```

**Diagnostic recipe (when you suspect a hung cron job)**:
1. Bisect with `print(..., flush=True)` after each step of `main()`
2. Note the LAST print before the hang — that's where the missing `close()` lives
3. Check `threading.enumerate()` for non-daemon threads that aren't MainThread
4. Each non-daemon thread you didn't spawn is held by an SDK context

**Companion rule**: the cron timeout at the scheduler level saves you from the hang *eventually*, but if the scheduler times out with SIGTERM, the SIGTERM-handler pattern above is also needed (separate concern, both patterns together = bulletproof).

**Test in this session**: `scripts/tests/test_ross_scalper_termination.py` — RED was a 30s timeout, GREEN is 2.87s after applying the fix.

See `references/long-lived-sdk-context-cleanup.md` for the full reproduction transcript, thread-enumeration output, and a reusable `_sdk_shutdown(sdk_globals, ctx_name)` helper.

### Converting LLM-Based Cron Jobs to Script-Based (Session 2026-06-09)

**Pattern**: When an LLM-based cron job (no_agent=False) keeps failing with "Message too long" or "Timed out", convert it to a no_agent script-based job.

**What to check**:
1. `cronjob list` — look for `last_delivery_error` containing "Message is too long" or "Timed out"
2. If the job is agent-driven (no `script` field), it's generating LLM output that exceeds Telegram's 4096 char limit
3. Create a Python script that fetches the same data via REST API and formats it compactly
4. Update the cron: set `script=<your-script>.py`, `no_agent=true`, `prompt="Run the ..."` 
5. Clear `skills=[]` if previously attached

**Applied to**:
- `daily-heatmap-visual-report`: LLM-based → `daily-heatmap-report.py` (compact market summary)
- `trading-day-review`: LLM-based → `trading-day-review.py` (EOD review with truncation at 3900 chars)
- `fast-crypto-scanner`: Added output truncation (`if len(result) > 3900: result = result[:3900] + "\\n... (truncated)"`)

**Telegram message limit**: 4096 chars. Always truncate at 3900 to leave room for metadata.

- `references/moomoo-level2-subscribe-pattern.md` — Canonical Moomoo OpenD subscribe-then-query pattern (data flows, SubType list, graceful degradation)
- `references/long-lived-sdk-context-cleanup.md` — Why bot hangs after `main()` returns; SDK context close pattern + reusable `_sdk_shutdown()` helper
- `references/ross-scalper-cron-swap-2026-06-25.md` — Cron swap from stock-gapper-trader.py to ross-scalper.py with parameter alignment audit
- `references/session-2026-06-09-cron-fixes.md` — the complete fix details and verification.

### ⚠️ PITFALL: LLM-Driven Scanners That Never Run (2026-06-09)

**Problem**: The `low-float-scanner-premarket` and `low-float-scanner-market` cron jobs had `last_run_at: null` — they NEVER executed despite being enabled and scheduled. Root cause: they were agent-driven (`no_agent=False`) with only a prompt, no `script` field.

**Why they fail silently**: An LLM-driven cron with just a prompt like "Run the low-float catalyst scanner" requires the LLM agent to interpret the prompt, find the script, and execute it. If the agent process fails to start, MCP tools aren't registered, or the agent times out, the job silently does nothing — no error, no delivery, `last_run_at` stays null.

**Fix**: Convert to script-based (`no_agent=True`, `script="low-float-scanner.py"`). The script runs directly via Python — no LLM, no MCP, deterministic.

**Verification after fixing**: Always check `cronjob list` → `last_run_at` must NOT be null within one scheduled interval. If null after a full interval, the job is broken.

**Rule**: ALL scanning/trading scripts should be `no_agent=True`. The only exception is tasks requiring LLM reasoning (EOD review, complex analysis). If a scanner cron has `no_agent: false` and no `script` field, it's almost certainly broken.

### Agent-Driven Cron — Only for LLM Reasoning
- `trading-bot-eod-cleanup`, `trading-day-review`, `autonomous-crypto-tradebot-agent`
- Full Hermes agent context — can reason, call MCP tools, verify orders
- Use ONLY when the task requires natural language analysis (EOD review, complex position decisions)
- **Avoid for scanning/trading**: LLM prompts generate huge messages (>4096 chars = Telegram delivery failure), cost tokens, and are slower than scripts

### Why Script-Based Wins for Trading
| Factor | Script (no_agent) | Agent-driven |
|--------|-------------------|-------------|
| Token cost | $0 | $0.01-0.10 per run |
| Message size | Compact (1-5 lines) | Often >4096 chars (Telegram fail) |
| Speed | 2-5 seconds | 10-30 seconds |
| Reliability | Deterministic | LLM can hallucinate orders |
| Delivery | Silent when nothing to report | May output verbose text |

### Cron Runner Cannot Pass CLI Arguments
The cron scheduler executes `python <script>` — it does NOT pass additional CLI args like `--monitor`. For scripts that need different modes, create **wrapper scripts**:

```python
# stock-monitor.py — wrapper for monitor mode
import importlib.util, os, sys
_dir = os.path.dirname(os.path.abspath(__file__))
sys.argv = [os.path.join(_dir, "stock-gapper-trader.py"), "--monitor"]
spec = importlib.util.spec_from_file_location("sgt", os.path.join(_dir, "stock-gapper-trader.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod.main()
```

Or use **env vars** (like fast-peak-scanner.py does with `SCANNER_TIER`):
```python
tier = os.environ.get("SCANNER_TIER", "peak")
```

## Tradier Data Source (v2.4)

Tradier Brokerage API provides a secondary market data feed alongside Alpaca. Also supports **crypto** (BTC/USD, ETH/USD) via the same quotes endpoint.

### Crypto Support
```bash
curl -s "https://api.tradier.com/v1/markets/quotes?symbols=BTC/USD,ETH/USD&greeks=false" \
  -H "Authorization: Bearer $TRADIER_TOKEN" \
  -H "Accept: application/json"
```
Returns bid/ask/volume for major crypto pairs — useful as a backup when CoinGecko is rate-limited.

See `tradier-api` skill for full API reference.

## Market Focus: Gaps, Gainers, Market Movers, Options & Weekend Crypto

**Mon-Fri: Pure equity market focus** — biggest gaps, biggest percentage gainers with volume, market movers, options scanners. Crypto equity scanners paused weekdays.

**Sat-Sun: Weekend crypto active 24/7** — crypto-weekend-scanner every 15 min, crypto-weekend-stop-monitor every 5 min. Full position sizing (no reduced sizing). Crypto positions persist across weekends.

**Crypto jobs active (weekends only as of 2026-06-27):**
- `crypto-weekend-scanner` — `*/15 * * * 0,6` (CoinGecko + Alpaca crypto data)
- `crypto-weekend-stop-monitor` — `*/5 * * * 0,6` (warning at -5%, hard stop at -8%)

**Extended hours rule (ALL sessions, Mon-Fri):** Scanners and bots operate across ALL sessions — pre-market (4AM-9:30AM ET), regular (9:30AM-4PM ET), and extended hours (4PM-8PM ET). Extended hours is NOT optional. The daily schedule covers 4AM-8PM ET every trading day.

### ⚠️ Cron Delivery Fix Pattern (2026-06-19)
When all cron jobs are disabled (system-wide), some jobs show `last_delivery_error: "platform 'telegram' not configured/enabled"`. After re-enabling with `cronjob action=resume`, jobs that previously had `last_status: ok` will fire correctly. Jobs with the Telegram delivery error may still fail on delivery — the error is historical from when the Telegram platform wasn't configured. The job itself runs fine; only the output delivery path is broken.

**Quick fix**: Set `deliver: "origin"` on affected jobs via `cronjob action=update` to route output back to the current session instead of relying on the Telegram platform integration.

### Aggressive Momentum Scalping Mode (2026-06-19)
User requested "minimum guardrails, no trade limits" for regular stock momentum scalping. The `stock-gapper-trader.py` config constants were loosened:

| Parameter | Before | After | Purpose |
|-----------|--------|-------|---------|
| MAX_POSITIONS | 10 | 25 | More concurrent positions |
| MAX_POS_PCT | 15% | 25% | Larger position sizing |
| STARTER_PCT | 8% | 12% | Bigger starter entries |
| HARD_STOP_PCT | 3.5% | 5% | Wider stops (room to breathe) |
| TRAILING_STOP_PCT | 5% | 7% | Wider trail (give room) |
| MIN_GAP_PCT | 3% | 1.5% | Catch more movers |
| MIN_REL_VOL | 2.0x | 1.0x | Any above-baseline volume |
| MIN_DOLLAR_VOL | $100K | $25K | Catch small movers |
| MAX_SPREAD_PCT | 3% | 5% | Wide spreads OK |
| PRICE_MAX | $100 | $300 | Catch big movers |
| TIME_STOP_MIN | 10 | 30 | Give trades more time |
| LOSS_LIMIT | 5 | 999 | No circuit breaker |
| PENNY_LOSS_LIMIT | 2 | 10 | Allow more penny attempts |
| MAX_POSITIONS_PER_SECTOR | 4 | 10 | No sector concentration limits |

**To revert**: Change these constants back in `stock-gapper-trader.py` lines 58-77.

## After-Hours Scanner Thresholds (User Preference — 2026-06-09)

The "quiet" scanner profile covers after-hours (4pm-7pm CT). Default 10% threshold is too restrictive for thin after-hours volume. **Lower to 5% minimum change** with wider filters ($1-$50 price, $5B mcap). Label: "BIGGEST % GAINERS". This ensures the user gets after-hours stock alerts instead of silence.

The quiet profile in `fast-market-scanner.py` was updated:
```python
"quiet": {
    "price_min": 1, "price_max": 50,
    "mcap_max": 5_000_000_000,
    "min_change": 5,  # was 10 — too restrictive for after-hours
    "volume_min": 100_000,
    "limit": 15,
    "label": "📊 BIGGEST % GAINERS",
}
```

## Complete Cron Schedule (29 jobs as of 2026-06-25 — Ross Scalper Live, Report Added)

### Gap & Gainers Scanners (Mon-Fri — PRIMARY FOCUS)
| Job | Schedule (ET) | Type | Script |
|-----|---------------|------|--------|
| `gap-scanner-premarket` | `*/3 4-9 * * 1-5` | **BIGGEST GAP % — premarket** | gap-scanner.py |
| `gap-scanner-market` | `*/5 10-18 * * 1-5` | **BIGGEST GAP % — market hours** | gap-scanner.py |
| `gap-scanner-sunday` | `*/3 20-23 * * 0` | Sunday premarket gaps | gap-scanner.py |
| `market-movers-scanner` | `*/10 4-19 * * 1-5` | Gainers + most active volume | market-movers-scanner.py |
| `top-gainers-scanner` | `*/3 3-19 * * 1-5` | Price movement #1 | top-gainers-realtime.py |
| `premarket-alert` | `*/3 4-10 * * 1-5` | Premarket quality setups | premarket-alert.py |
| `fast-peak-scanner` | `*/3 3-10 * * 1-5` | Premarket 5%+ gappers | fast-peak-scanner.py |
| `fast-peak-scanner-sunday` | `*/3 20-23 * * 0` | Sunday premarket | fast-peak-scanner.py |
| `fast-active-scanner` | `*/5 14-15 * * 1-5` | Afternoon 8%+ breakouts | fast-active-scanner.py |
| `fast-quiet-scanner` | `*/10 10-19 * * 1-5` | **BIGGEST % GAINERS** (lunch→after-hours) | fast-quiet-scanner.py |
| `market-gapper-breakout-scanner` | `*/3 10-19 * * 1-5` | Gappers + breakouts | fast-market-scanner.py |

### Options (Mon-Fri)
| Job | Schedule (ET) | Type | Script |
|-----|---------------|------|--------|
| `options-momentum-scanner` | `*/5 9-16 * * 1-5` | v4 Aggressive calls on gainers | options-momentum-scanner-v4.py |
| `options-speculative-scan` | `0 12,17 * * 1-5` | Midday + EOD options snapshot | options-momentum-scanner-v4.py |
| `options-contract-scanner-agent` | `*/15 * * * 1-5` | Options scan (no_agent v4) | options-momentum-scanner-v4.py |

### Execution & Monitoring (Mon-Fri)
| Job | Schedule (ET) | Type | Script |
|-----|---------------|------|--------|
| `trading-bot-scanner` | `*/3 6-15 * * 1-5` | **Ross scalper (scan + trade)** | ross-scalper.py |
| `trading-bot-monitor` | `*/3 9-16 * * 1-5` | **Ross scalper monitor** | ross-monitor.py |
| `sell-off-detector-1min` | `*/1 9-16 * * 1-5` | 1-min position monitor | sell-off-detector.py |
| `aggressive-momentum-watch` | `*/1 * * * 1-5` | Top-5 gainer watch | continuous-momentum-watch.py |
| `runner-tracker-1min` | `*/1 * * * 1-5` | Momentum death detector | runner-tracker.py |
| `trading-bot-eod-cleanup` | `50 15 * * 1-5` | Close all EOD | ross-eod.py |

### Low-Float (Mon-Fri)
| Job | Schedule (ET) | Type | Script |
|-----|---------------|------|--------|
| `low-float-scanner-premarket` | `*/3 4-8 * * 1-5` | Low float + catalyst | low-float-scanner.py |
| `low-float-scanner-market` | `*/5 9-20 * * 1-5` | Low float market hours | low-float-scanner.py |

### Reporting & Performance (Mon-Fri)
| Job | Schedule (ET) | Type | Script |
|-----|---------------|------|--------|
| `daily-scalper-report` | `30 16 * * 1-5` | Daily /learn report | ross-scalper-report.py |
| `trading-day-review` | `0 20 * * 1-5` | EOD performance review | trading-day-review.py |
| `trade-outcome-tracker` | `0 10-16 * * 1-5` | Hourly trade tracking | trade-outcome-tracker.py |
| `scanner-performance-eod` | `35 15 * * 1-5` | EOD scanner performance | (agent-driven) |
| `daily-heatmap-visual-report` | `0 13,17,1 * * *` | Market heatmap | daily-heatmap-report.py |
| `scalp-monitor` | `*/5 * * * *` | Practice trade monitor | momentum-scalp-practice.py |

### Crypto (ALL REMOVED 2026-06-24)
All 7 crypto jobs were removed: `fast-crypto-scanner`, `crypto-movers-24-7`, `crypto-trading-bot-scanner`, `autonomous-crypto-tradebot-agent`, `vision-scan-subagent`, `crypto-stop-monitor-1min`, `crypto-momentum-scanner`. Replaced with market gap/mover scanners (see Gap & Gainers section above).

## Boot-Loading Configuration (9 skills as of 2026-06-06)

Skills auto-load on every session via `prefill_messages_file: prefill_boot.md` in `config.yaml`.

### Current Boot-Loaded Skills
| Skill | Purpose |
|-------|---------|
| `self-improving-agent` | Self-reflection, verification, proactive behavior |
| `honcho` | Cross-session memory |
| `tradier-api` | Tradier Brokerage API reference |
| `tradingview-widget` | TradingView chart embed snippets |
| `vision-scanner` | Hybrid API + vision scanner |
| `polymarket` | Prediction market data |
| `automated-trading-bot` | This skill — trading bot architecture |
| `momentum-scalping-strategy` | Momentum scalping rules |
| `crypto-trading-bot` | 24/7 crypto trading (NEW) |

### How to Add/Remove
Edit `C:\Users\germi\AppData\Local\hermes\prefill_boot.md` to add/remove entries. No restart needed — next session picks it up.

## Dashboard Deployment & Local Logging

A local dashboard provides a visual UI with TradingView charts, TTS/STT voice, chat, and auto-persisting NDJSON logs.

See `references/dashboard-deployment.md` for full architecture, endpoints, and deploy command.

### Quick Deploy
```bash
python3 /c/Users/germi/AppData/Local/hermes/scripts/dashboard-server.py
```
Then open `C:\Users\germi\Hermes Trading Dashboard.html` in a browser.

### Persistence
The dashboard server runs as a Hermes background process. **It stops when the Hermes session ends** (exit code -15 = SIGTERM). For persistent operation:
- Double-click `C:\Users\germi\AppData\Local\hermes\scripts\start-dashboard.bat`
- Or add it to Windows Startup folder

Logs persist on disk regardless: `C:\Users\germi\AppData\Local\hermes\logs\dashboard-chat.ndjson` and `dashboard-trades.ndjson`

### Pitfalls

### Duplicated Pitfall Removal
The "Fills API Returns Massive Single-Line JSON" and "Cron Script Path Corruption" sections appeared twice in this file. Only the deduplicated versions below are valid.

### Related Pitfalls in This Skill

- "MCP Tools May Not Register in Cron Context (2026-06-09 — Critical)" — describes REST API fallback for no_agent scripts
- "Fast Crypto Scanner — MCP Fallback Pattern (2026-06-21)" — using MCP Alpaca tools directly when fast-crypto-scanner.py fails due to missing API keys (`references/fast-crypto-scanner-mcp-fallback.md`)
- "Cron Script Path Corruption" — verify script paths after creation
- "Cron Jobs Lost on Gateway Restart" — always verify with `cronjob action=list`
- "Headroom Proxy Verification" — Headroom proxy running but 0% compression because Hermes config bypassed it (`references/headroom-proxy-verification.md`)
- "Headroom Proxy Setup" — Windows Docker installation & 4-framework config (`references/headroom-setup.md`)

### Hard Stop & Scale-Out Order Placement Failures (2026-06-08)
**Session: Monday 2026-06-08 pre-market monitor cycle**

Two critical position management failures were detected and corrected manually:

| Position | Issue | Root Cause | Fix Applied |
|----------|-------|------------|-------------|
| **RMSG** (-29.3%) | Only limit sell @ $1.57 existed — ABOVE current $0.97 | Monitor didn't place hard stop at 9:30 AM ET after fill on prior session | Placed hard stop limit sell 5,080 @ $1.00 (extended_hours=true) |
| **SMTK** (+26.6%) | Scale-outs 14,400 shares @ $0.54 — BELOW current $0.58 | Monitor compared limit to entry price, not current price | Replaced with proper 50% @ $0.483 (+5%), 30% @ $0.506 (+10%), 20% trail stop @ $0.557 |

**Lesson**: The `trading-bot-monitor` cron must:
1. **Recalculate stops from current price, not entry** — scale-out prices must be > current bid
2. **Verify existing stop orders on every cycle** — ensure hard stops exist for ALL positions
3. **Partition exit orders without overlap** — limit_qty1 + limit_qty2 + stop_qty = total position

### Agent-Driven Cron Pattern: Alpaca MCP as Complete Data Source (2026-06-08)
**This session ran as an agent-driven cron (`trading-bot-scanner`, every 3 min during pre-market) and demonstrated that Alpaca MCP tools FULLY REPLACE the Tradier API for all trading bot operations.**

### MCP Tools May Not Register in Cron Context (2026-06-09 — Critical)
**Agent-driven cron jobs (`trading-bot-monitor`, `trading-bot-eod-cleanup`, `trading-day-review`) CANNOT assume MCP tools are available.** In the 2026-06-09 14:39 UTC monitor run, `mcp_alpaca_get_all_positions`, `mcp_alpaca_get_account_info`, and `mcp_alpaca_get_orders` all returned "not available in this session."

**Fallback Pattern (implemented in this session via direct curl):**
```bash
# 1. Extract credentials from config.yaml at runtime
import yaml, os, subprocess, json

config_path = os.path.expanduser(r"~\AppData\Local\hermes\config.yaml")
with open(config_path) as f: config = yaml.safe_load(f)
creds = config.get("mcp_servers", {}).get("alpaca", {}).get("env", {})
API_KEY = creds.get("ALPACA_API_KEY")
SECRET_KEY = creds.get("ALPACA_SECRET_KEY")

# 2. Use direct REST API with same auth headers
headers = {"APCA-API-KEY-ID": API_KEY, "APCA-API-SECRET-KEY": SECRET_KEY}
# GET /v2/positions, /v2/account, /v2/orders?status=open, etc.
```

**Rule:** If MCP tools are missing in an ad-hoc chat session or cron run, fall back to REST immediately. For day P&L, use `equity - last_equity`; position intraday P&L is only a partial view.

**Why this happens**: MCP tool discovery runs at agent startup. Cron jobs may start with a fresh agent process where MCP connection hasn't completed, or the MCP server (alpaca-mcp-server via uvx) takes longer to initialize than the agent's tool registration window.

**Rule for all agent cron scripts**: **Always implement REST fallback** — try MCP first, on failure fall back to direct curl with credentials from config.yaml. The `no_agent=True` scanner scripts (`sell-off-detector.py`, `fast-market-scanner.py`) already do this; agent crons need the same resilience.

See `references/monitor-session-2026-06-09-agent-cron.md` for the full session transcript demonstrating this pattern.

| Task | Alpaca MCP Tool | Replaces Tradier |
|------|-----------------|------------------|
| Account status & P&L | `mcp_alpaca_get_account_info` | Account API |
| Current positions | `mcp_alpaca_get_all_positions` | Positions API |
| Open orders | `mcp_alpaca_get_orders` | Orders API |
| Daily bars (60d) for MACD | `mcp_alpaca_get_stock_bars(symbols=X, timeframe="1Day", limit=60, feed="iex")` | `/markets/history` |
| Real-time quotes (bid/ask) | `mcp_alpaca_get_stock_quotes(symbols=X)` | `/markets/quotes` |
| Order placement/cancel | MCP tools (built-in) | `/accounts/{account_id}/orders` |

**Key finding**: The `TRADIER_TOKEN` in env is a placeholder (`VMCiAA...1V`) — the bot runs 100% on Alpaca MCP. No Tradier API calls needed.

### End-of-Day Review Workflow (`trading-day-review` cron, 8:00 PM ET)

The `trading-day-review` agent-driven cron runs after market close (4:00 PM ET) and produces a comprehensive daily performance analysis. **See `references/end-of-day-review-workflow.md` for the complete workflow, Alpaca MCP tools used, and report structure.**

#### Summary of EOD Review Steps:
1. **Market clock** — confirm closed, capture next open
2. **Today's fills** — `get_account_activities_by_type(FILL)` → group into round-trips
3. **Portfolio history** — daily equity/P&L curve
4. **Market movers** — gainers/losers (stocks + crypto) → identify missed >10% movers
5. **Most active stocks** — volume confirmation for movers
6. **Current prices** — `get_stock_latest_trade` for every sold symbol → premature exit analysis
7. **News catalysts** — `get_news` for top movers + traded symbols
8. **Current positions** — overnight unrealized P&L

#### Report Output (6 Sections):
- **Section 1:** Executed trades with P/L, hold time
- **Section 2:** Missed movers (>10% gain, not traded) with catalysts
- **Section 3:** Premature exits — $ left on table
- **Section 4:** Post-sale price action classification
- **Section 5:** Catalyst investigation (top 5 movers)
- **Section 6:** Lessons learned + tomorrow's watchlist

#### Key Metrics Tracked:
| Metric | Target |
|--------|--------|
| Win Rate | > 50% |
| Risk/Reward (avg winner/avg loser) | > 2:1 |
| Premature Exit $ | Minimize |
| Missed Mover % | < 20% |

**Executed 2026-06-08:** Report generated with 50+ data points, identified SMTK premature exit ($504 left), missed INHD (+3,661%) and SUNE (+420%) with clear catalysts, excellent loss mitigation on RMSG/BGMS.

---

## CRITICAL: Trailing Stop Calculation Bug — SMTK (2026-06-08 05:26 AM ET)
**The monitor cron placed a trailing stop based on ENTRY PRICE instead of CURRENT HIGH.**

| Position | Entry | Current High | Correct Trail (3% from high) | Actual Trail Placed | Error |
|----------|-------|--------------|------------------------------|---------------------|-------|
| **SMTK** | $0.46 | $0.69 | **$0.669** (3% below high) | $0.557 (5% below entry) | **19% below high — protects almost nothing** |

**Root Cause**: The `trading-bot-monitor` cron's profit protection logic (`Unrealized P&L ≥ +$500 → Activate 3% trailing stop from current high`) was computed as `entry_price * 1.03` instead of `current_high * 0.97`.

**Immediate Fix Required** (before 9:30 AM market open):
```bash
# Cancel incorrect stop
curl -X DELETE "https://paper-api.alpaca.markets/v2/orders/8eb8751f-c680-4a1b-9c47-8a9f31b3fa30" \
  -H "APCA-API-KEY-ID: $ALPACA_API_KEY" -H "APCA-API-SECRET-KEY: $ALPACA_SECRET_KEY"

# Place correct 3% trailing stop from current high ($0.69)
curl -X POST "https://paper-api.alpaca.markets/v2/orders" \
  -H "APCA-API-KEY-ID: $ALPACA_API_KEY" -H "APCA-API-SECRET-KEY: $ALPACA_SECRET_KEY" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"SMTK","qty":"3600","side":"sell","type":"stop","stop_price":"0.669","time_in_force":"day"}'
```

**Permanent Fix for `trading-bot-monitor` cron**:
- Track `high_water_mark` per position (max price since entry)
- Trailing stop = `high_water_mark * (1 - trail_pct)` where `trail_pct = 0.03`
- Update `high_water_mark` on every monitor cycle if `current_price > high_water_mark`
- Store in persistent state (file/Redis) across cron runs

### Penny Stock Circuit Breaker — Working as Designed (2026-06-08) — CONFIRMED 2026-06-09
After 2 penny stock losses (RMSG -29.3%, BGMS -$X realized), the circuit breaker correctly triggered: **no new sub-$5 entries for remainder of session**. This is working correctly and should NOT be overridden.

**Today's validation (2026-06-09):** MTEN buy limit order at $2.80 was **cancelled automatically** by the bot logic when penny circuit breaker was detected — confirming the breaker enforces correctly across cron runs.

### Penny Circuit Breaker PERSISTS Across Sessions (2026-06-09) — CRITICAL CONFIRMATION
**The penny stock circuit breaker does NOT reset daily.** It carries forward across trading sessions. Today's session (Tuesday) inherited the 3 losses from Monday (RMSG -29.3%, BGMS, TDIC -9.7%) and correctly blocked ALL new sub-$5 entries.

| Loss | Symbol | P&L | Date |
|------|--------|-----|------|
| 1 | RMSG | -29.3% | 2026-06-08 |
| 2 | BGMS | ~-18% | 2026-06-08 |
| 3 | TDIC | -9.7% | 2026-06-08 |

**Result:** Zero penny entries Tuesday (06:31 UTC monitor run). MTEN buy @ $2.80 auto-cancelled. SUNE (+419%), SMTK (+107%), NPT (+292%), MTEN (+71%) all blocked despite massive gaps.

**Rule Update:** The circuit breaker threshold is **2 losses in a rolling window** (not daily). Once triggered, **no sub-$5 entries until session ends AND next session starts fresh**. This is working as designed — protects from penny stock revenge trading spirals.

### TRADIER_TOKEN Missing/Placeholder — Scanning Completely Disabled (2026-06-08, CONFIRMED 2026-06-09)
**The cron job scanned for candidates but scanning was DISABLED because TRADIER_TOKEN was a placeholder (`VMCiAA...1V`), not a valid token.** Tradier API returns 401 Unauthorized. No new entries could be evaluated.

**Fix:** Add valid `TRADIER_TOKEN` to the environment (config.yaml, .env, or Windows env vars). Without it:
- `trading-bot-scanner` cron jobs will run but find no candidates (silent failure)
- MACD filter cannot compute — no daily bars available
- Tradier quotes for spread/volume checks unavailable
- **Only Alpaca data accessible** — limited to positions/orders/account, no market scanning

**Verification:** Run `python3 -c "import os; print('TRADIER_TOKEN' in os.environ)"` — must return `True`. Token must be valid (not placeholder).

**Current State (2026-06-09 10:31 ET):** Token still placeholder. MACD filter **completely disabled** for small/mid caps. Only large caps (QQQ, SPY, NVDA, AAPL) have Alpaca IEX daily bars. Pre-market scan: 18 candidates, 0 MACD computed, all fell back to estimated ATR.

### Penny Circuit Breaker PERSISTS Across Sessions (2026-06-09 — CRITICAL CONFIRMATION)
**The penny stock circuit breaker does NOT reset daily.** It carries forward across trading sessions. Today's session (Tuesday) inherited the 3 losses from Monday (RMSG -29.3%, BGMS, TDIC -9.7%) and correctly blocked ALL new sub-$5 entries.

| Loss | Symbol | P&L | Date |
|------|--------|-----|------|
| 1 | RMSG | -29.3% | 2026-06-08 |
| 2 | BGMS | ~-18% | 2026-06-08 |
| 3 | TDIC | -9.7% | 2026-06-08 |

**Result:** Zero penny entries Tuesday (06:31 UTC monitor run). MTEN buy @ $2.80 auto-cancelled. SUNE (+419%), SMTK (+107%), NPT (+292%), MTEN (+71%) all blocked despite massive gaps.

**Rule Update:** The circuit breaker threshold is **2 losses in a rolling window** (not daily). Once triggered, **no sub-$5 entries until session ends AND next session starts fresh**. This is working as designed — protects from penny stock revenge trading spirals.

### Background Process Lifecycle (CRITICAL)
Hermes background processes (created with `terminal(background=true)`) are **tied to the session lifecycle**. When the session ends, all background processes are killed with SIGTERM (exit code -15). This affects:
- Dashboard server (`dashboard-server.py`)
- WebSocket live data feed (`live-data-feed.py`)
- Any long-running Python HTTP server

**Mitigations:**
- Use `start-dashboard.bat` (in the scripts directory) for Windows persistent startup via double-click
- For the live data feed, run in a separate terminal: `python3 live-data-feed.py`
- Logs persist on disk regardless of process termination
- Scripts detect port-in-use and skip if already running (future improvement)

### Platform Awareness (Windows/MSYS vs Linux)
Hermes runs on **Windows** using MSYS2/git-bash for its terminal tool, NOT Linux. The terminal shell is `/usr/bin/bash` running through the MSYS compat layer.

**Critical differences:**
- **Curl quoting on MSYS**: Double-quoted curl headers with `\` line continuation MERGE the next line into the quote. Close quotes before `\` or use Python's `urllib` instead.
  ```bash
  # WRONG — the \ continues the double-quoted string
  curl -H "Authorization: Bearer $TOKEN \
    -H "Accept: application/json"
  # CORRECT — close the quote before the backslash
  curl -H "Authorization: Bearer $TOKEN" \
    -H "Accept: application/json"
  ```
- **Path separators**: Use `/c/Users/germi/...` (MSYS) or `C:\Users\germi\...` (Windows) depending on context
- **Python scripts**: Always prefer Python over bash for cross-platform reliability. Python's `urllib` avoids shell quoting issues entirely.
- **Always verify platform**: `uname -o` returns `Msys` on this system

### Cron Script Path Corruption
Script paths in cron jobs can silently change to non-existent files between sessions. ALWAYS:
1. Verify after creation: `cronjob action=list` → check `script` field
2. If error "Script not found": re-update with correct path
3. Test manually first: `python <script_path>` before creating the cron job

### Cron Jobs Lost on Gateway Restart
Cron jobs can be lost when the gateway restarts or sessions change. ALWAYS verify with `cronjob action=list` after creation. Never assume jobs persisted.

### Broker SDK Endpoints Return "not installed" but Gateway Is Listening (2026-06-28)
**Symptom**: Dashboard `/api/moomoo/paper` returns `{"error":"moomoo SDK not installed"}` even though OpenD is running on :11111, `/api/health` reports `moomoo_python: true`, and the skill scripts print `[ERROR] moomoo-api not installed`. The dashboard's direct-import path (`from moomoo import OpenSecTradeContext`) silently fails the same way.

**Root cause — not the code, the package**: `moomoo-api` Python package was never installed in the venv the dashboard / cron scripts use. `/api/health` `moomoo_python: true` is a **false positive** — it only checks that the venv `python.exe` file exists, not whether `moomoo` is importable. The skill scripts check the package and refuse to run.

**The fix is one pip install, not a code rewrite**:
```bash
# Dashboard server runs from the hermes venv; install there
"C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe" -m pip install --upgrade "moomoo-api>=10.5.6508"
# Restart the dashboard so it re-imports moomoo
powershell -NoProfile -Command "Get-ScheduledTask -TaskName 'HermesDashboard' | Start-ScheduledTask"
```

**Verification — sentinel pattern for SDK calls**:
```python
# When verifying SDK connections via subprocess, the SDK's logging
# (moomoo, alpaca-py, etc.) writes to stdout BEFORE your code runs.
# Multi-line log entries break naive `print(result)` parsing.
# Always emit a sentinel line via sys.stdout.write:
sys.stdout.write('RESULT: OK server_ver=' + str(data.get('server_ver')))
sys.stdout.write(' qot=' + str(data.get('qot_logined')) + '\n')
# Then in the caller, parse the line that starts with 'RESULT:'.
```

**Same shape applies to**: alpaca-py, polygon-api-client, polygon-trade-client, td-ameritrade-python-api, ib_insync — any broker/data SDK that's "obviously running" but endpoints return ImportError.

See `references/broker-sdk-install-and-verify.md` for the full install + verify workflow.

### Alpaca API Keys
- For `no_agent=True` scripts: both `ALPACA_API_KEY` and `ALPACA_SECRET_KEY` must be in env or extracted from config.yaml at runtime
- For agent-driven jobs: use MCP tools instead
- Paper trading endpoint: `https://paper-api.alpaca.markets`

### Dual-Key Pattern — Paper Orders + Live Data (CRITICAL)
**Paper accounts cannot authenticate to the live market data WebSocket** (`stream.data.alpaca.markets`). You MUST use live Alpaca keys for the data stream even when paper trading.

| Connection | Keys | Endpoint | Purpose |
|-----------|------|----------|---------|
| Trade Updates (orders/fills/cancels) | `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` (paper) | `wss://paper-api.alpaca.markets/stream` | Order lifecycle events |
| Market Data (trades/quotes/bars) | `ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY` (live) | `wss://stream.data.alpaca.markets/v2/iex` | Real-time streaming data |

**Setup:**
```bash
# In api/.env or AppData/Local/hermes/.env:
ALPACA_API_KEY=***  # paper key
ALPACA_API_SECRET=***  # paper secret
ALPACA_LIVE_DATA_API_KEY=***  # LIVE key
ALPACA_LIVE_DATA_SECRET_KEY=***  # LIVE secret
```

**Important:** Live data keys get their own dedicated env var names (`ALPACA_LIVE_DATA_*`) so both key pairs coexist in the same `.env`. The WS client falls back to paper keys if live keys aren't set — safe for local dev.

**WS Client auth routing:**
- `trade_updates_stream()` → authenticates with `ALPACA_API_KEY` (paper) — matches the account you're trading on
- `market_data_stream()` → authenticates with `LIVE_DATA_API_KEY` (live) — required by `stream.data.alpaca.markets`

See `references/dual-key-websocket-setup.md` for the complete implementation walkthrough.

### Keep WS Connections Local (CRITICAL)
Alpaca WebSocket connections should run **directly from the local Hermes agent** (via the CLI scripts), NOT proxied through Cloudflare Workers or other middle-layers. Multiple WS connections from different layers can conflict or exceed connection limits.

**DO:**
- Run `alpaca_ws_client.py --symbols AAPL,TSLA` directly from local terminal
- Let me (the local Hermes agent) manage WS connections directly
- Use cron jobs to control when WS streams are active

**DON'T:**
- Create Cloudflare Worker WS proxy endpoints (`/ws/trade-updates`, `/ws/market-data`)
- Route WS through any API gateway — adds latency, complexity, and duplicate connections
- Frontend WS services connecting to API server for proxying — keep it direct

### TRADIER_TOKEN Missing (Critical Failure - 2026-06-08)
**The cron job scanned for candidates but scanning was DISABLED because TRADIER_TOKEN was not set in the environment.** No new entries could be evaluated.

**Fix:** Add `TRADIER_TOKEN` to the environment (config.yaml, .env, or Windows env vars). Without it:
- `trading-bot-scanner` cron jobs will run but find no candidates (silent failure)
- MACD filter cannot compute — no daily bars available
- Tradier quotes for spread/volume checks unavailable
- **Only Alpaca data accessible** — limited to positions/orders/account, no market scanning

**Verification:** Run `python3 -c "import os; print('TRADIER_TOKEN' in os.environ)"` — must return `True`

### Daily Order Limit Severely Exceeded (2026-06-08)
**70+ equity orders placed vs 15/day limit** — multiple scanner cron jobs (`trading-bot-scanner`, `fast-peak-scanner`, `market-gapper-breakout-scanner`) ran in parallel without coordination, each placing orders independently. Confirmed in 10:59 AM ET monitor run.

**Root Cause:** No centralized order gatekeeper. Each cron job checks limits independently but doesn't see orders placed by other crons in the same window.

**Fix Required:** 
1. Implement a shared daily counter (file-based or Redis) that all cron jobs atomically increment
2. Or consolidate scanners into a single agent-driven cron that coordinates all entry logic
3. Add pre-flight check: `mcp_alpaca_get_orders status=all limit=200` → count today's orders before placing new ones

**Immediate Workaround:** Agent-driven monitor cron must cancel excess open orders and enforce hard stop on new entries when limit exceeded.

### Patch Tool Context Matching (Pitfall)
When using `patch()` to replace auth key variables (e.g. changing `ALPACA_API_KEY` to `LIVE_DATA_API_KEY`), the same pattern like `"key": ALPACA_API_KEY` can appear in **multiple functions** (both `trade_updates_stream` and `market_data_stream`). The patch tool's fuzzy matching may hit the wrong one.

**Always include enough surrounding context lines in `old_string` to uniquely identify the target function.** After applying, verify only the intended function was changed — if both were hit, fix the wrong one back immediately.

This applies to any find-and-replace where the target string is shared across multiple functions, classes, or methods in the same file.

### TradingView Crypto Scanner
- `/crypto/scan` returns empty `{totalCount: 0}` — use CoinGecko API instead

### NO Hardcoded Ticker Symbols in Scanners (User Preference)
Never hardcode AAPL, NVDA, TSLA, etc. Always query a dynamic screener:
- `mcp_alpaca_get_market_movers(market_type="stocks", top=50)`
- `POST https://scanner.tradingview.com/america/scan` with filter JSON
- CoinGecko `/coins/markets` for crypto

### Bracket Orders & OTO Pattern
- **Wash trade prevention**: Use bracket orders for new entries, OTO for re-entries on symbols with active stops
- **Stop price**: Must be < current market price (else 422 error)
- **Stop verification**: Every monitor cycle must recalculate -5% stop from `avg_entry_price` and verify against existing stop orders

### Sell-Off Detector — No Open Positions
When `sell-off-detector.py` runs with zero open positions, it outputs nothing (returns empty string). This is correct — the cron delivers `[SILENT]` and the user sees nothing. Zero delivery cost.

### WebSocket — Not Connected Errors
The `live-data-feed.py` requires the `websockets` Python package (install: `pip install websockets`). If not installed, it will fail with `ModuleNotFoundError`. Install globally to avoid this.

### Alpaca Has NO Historical Bars for Micro-Cap Stocks on ANY Feed (2026-06-09 — CONFIRMED)
**Critical finding**: IEX, delayed_sip, AND sip feeds all return zero daily bars for micro-cap/penny stocks (INHD, CCTG, EPSM, AZI, CHAI, AHMA, PAVS, etc.). These stocks ARE tradeable on Alpaca (assets show `status: active`) but have no historical bar data.

| Feed | Live Quotes | Historical Bars (Micro-Caps) |
|------|-------------|------------------------------|
| `iex` | Stale | ❌ None |
| `delayed_sip` | Live pre-market | ❌ None |
| `sip` | Live | ❌ None |

**Impact**: MACD filter (requires 30+ daily bars) is **completely disabled** for micro-caps on all Alpaca feeds.

**Solution (implemented in stock-gapper-trader.py)**: Trade micro-caps without MACD — rely on:
1. TradingView gap % (already filtered ≥5%)
2. TradingView volume (already filtered ≥100K)
3. Alpaca spread filter (bid/ask from delayed_sip quotes)
4. Fallback ATR: 4% of price for stops
5. Compact position sizing (5% starter, 10% max)

**Rule**: If no bars available after trying all 3 feeds, still trade the stock — TradingView already validated momentum and volume.

### Crypto Positions Must Not Count Toward Equity Limits (2026-06-09)
**Bug**: `stock-gapper-trader.py` initially counted ALL Alpaca positions (crypto + equity) toward the 10-position and 15-buy-order daily limits. With 9 crypto positions + 4 equity positions = 13 total, the bot thought it was at max capacity.

**Fix**: Filter by `asset_class`:
```python
# Positions
open_syms = {p["symbol"] for p in positions if float(p.get("qty", 0)) > 0 and p.get("asset_class") == "us_equity"}
# Orders
buy_count = sum(1 for o in today_orders if o.get("side") == "buy" and o.get("asset_class") == "us_equity")
```

**Rule**: When running both crypto and equity bots on the same Alpaca account, always filter by `asset_class` for position/order limits. Each bot tracks its own limits independently.

### Alpaca IEX Feed Lacks Historical Bars for Small Caps (2026-06-08) — CONFIRMED 2026-06-09
**MACD filter cannot compute for many small-cap/penny stocks** — the Alpaca data API (`/v2/stocks/bars` with `feed=iex`) returned 0 bars for symbols: RMSG, SMTK, SNBR, STAK, MRLN, VERU, HKIT, MTVA, BESS, HKIT, BCDA, MASK, DEVS. Only BGMS and large caps (AAPL, NVDA, QQQ, SPY) had data.

**Impact:** MACD filter (daily timeframe) is effectively **disabled for small caps** on Alpaca IEX feed.

**Workarounds:**
1. **Use Tradier `/markets/history`** for daily bars — has full history for all traded symbols
2. **Use Alpaca SIP feed** (`feed=sip`) — requires paid subscription, broader coverage
3. **Skip MACD for symbols with <30 bars** and fall back to RSI(14) or raw volume breakout
4. **Pre-market snapshot check** — use `/v2/stocks/snapshots?feed=iex` for gap % and current quote, but bars require history

**Verification:** Before MACD compute, check `len(bars) >= 30`. If not, log warning and skip MACD filter for that symbol.

### Alpaca `delayed_sip` Feed Rejected by MCP Tool (2026-06-09)
**The `delayed_sip` feed parameter is rejected by MCP tool** — calling `mcp_alpaca_get_stock_quotes` with `feed=delayed_sip` returns:
```json
{"error": {"message": "invalid feed: delayed_sip"}}
```
Despite the feed working via direct Alpaca REST API (observed 2026-06-08 07:58 AM ET with live pre-market quotes), the MCP wrapper does not accept this feed parameter. This blocks real-time pre-market quotes for spread filtering on small caps.

**Workaround:** Use direct REST API calls for `delayed_sip` quotes, or use `feed=iex` (stale) / `feed=overnight` (8 AM snapshot only) via MCP.

### Alpaca `delayed_sip` Feed Has Live Quotes But NO Historical Daily Bars for Small Caps (2026-06-09 — CONFIRMED)
**Critical distinction**: The `delayed_sip` feed provides **real-time pre-market quotes** (bid/ask) but **does NOT provide historical daily bars** for small-cap/penny stocks.

| Feed | Live Pre-Market Quotes | Historical Daily Bars (Small Caps) |
|------|------------------------|------------------------------------|
| `iex` | ❌ Stale (prior day close) | ❌ None (SUNE, NPT, BYAH, TDIC, SMTK, MTEN, ITOC, etc.) |
| `overnight` | ❌ 8 AM snapshot only | ❌ None |
| `delayed_sip` | ✅ **Live pre-market** | ❌ **None** |

**Impact**: MACD filter (requires 60 daily bars) is **completely disabled for small caps** on ALL Alpaca feeds. Even `delayed_sip` — which works for quotes — has zero historical bars for symbols like SUNE, NPT, BYAH, TDIC, SMTK, MTEN, ITOC.

**Workaround**: 
1. **Use Tradier `/markets/history`** for daily bars (requires valid `TRADIER_TOKEN`)
2. **Use Alpaca SIP feed** (`feed=sip`) — requires paid subscription
3. **Skip MACD for symbols with <30 bars** and fall back to:
   - RSI(14) from available bars
   - Raw volume breakout (current vol > 5x 20-day avg if any bars exist)
   - Price action: gap % + pre-market volume from quotes
4. **Fallback ATR**: Estimate as 3% of price (>$5) or 5% of price (<$5) when no bars available

**Verification**: Before MACD compute, check `len(bars) >= 30`. If not, log warning and skip MACD filter for that symbol.

### Pre-Market Execution at 4:46 AM ET (2026-06-08)
**Cron ran at 04:46 ET (before traditional 4:00 AM pre-market open)** — extremely early scan caught initial momentum spike.

**Key Observations:**
- First 5-minute bar (04:00-04:05 ET) captures entire initial momentum spike
- BGMS showed +43.4% gap, 19.6× rel volume at 04:46 scan
- RMSG showed +62.7% gap but -17% P&L (stop violated overnight)
- SMTK +27.6% gap, +25% unrealized winner

**Rules for Ultra-Early Pre-Market (4:00-5:00 AM ET):**
1. **Don't chase the initial spike** — wait for pullback to VWAP or pre-market low
2. **MACD on daily bars still applies** — but compute from Tradier (not Alpaca IEX)
3. **Limit orders with `extended_hours=true`** for entries; stops without `extended_hours` (activate at 9:30 AM)
4. **Market orders for stop losses DON'T WORK in pre-market** — must use limit orders at bid
5. **Penny stock spreads extreme** — BGMS spread 1.74%, RMSG 2.48%, SMTK 0% (no ask)
6. **Position sizing: half-size starters** — scale in at 9:30 AM open on confirmation

### Alpaca `delayed_sip` Feed Works for Live Pre-Market Quotes (2026-06-08 07:58 AM ET)
**Critical discovery**: The `delayed_sip` feed provides **real-time pre-market quotes** during 4:00-9:30 AM ET, unlike:
| Feed | Pre-Market Behavior | Timestamp Example |
|------|---------------------|-------------------|
| `iex` | Stale (prior day close) | `2026-06-05T20:00:00Z` |
| `overnight` | 8:00 AM ET snapshot only | `2026-06-08T08:00:00Z` |
| `delayed_sip` | **Live pre-market** | `2026-06-08T11:43:25Z` (07:43 AM ET) |

**Use `delayed_sip` for pre-market scanning and quote validation** — provides real-time bid/ask with tight spreads for spread filtering. This enabled accurate spread checks on SPHL (3.1%), CMND (1.9%), BNAI (2.5%) at 07:58 AM ET.

### Stop Order Partition Workflow — qty_available=0 Fix (2026-06-09)
**Problem:** When a stop_limit order is placed for the full position size, Alpaca sets `qty_available=0` for that symbol — ALL shares are held for the stop order. This prevents placing scale-out limit orders (insufficient qty available).

**Solution — Partition Stop Order After Scale-Outs Placed:**
1. Place entry limit order (fills)
2. Place stop_limit for FULL position size (holds all shares)
3. Place scale-out limit orders (50% at +5%, 30% at +10%) — **FAILS with qty_available=0**
4. **Cancel the full-size stop order**
5. **Replace with reduced stop qty**: `stop_qty = total_qty - scale1_qty - scale2_qty`
6. Now scale-out limits + reduced stop = total position (no overlap)

**Monitor Cron Automation (2026-06-09 — Added):**
The partition logic must run on **EVERY monitor cycle** — not just at entry. Positions can accumulate broken partitions over time (e.g., OCC today: full-size stop at breakeven placed in prior session, scale-out limits blocked). The `trading-bot-monitor` cron should:
1. For each position, check: `existing_stop_qty == total_position_qty` AND scale-out limits exist but `qty_available == 0`
2. If true: cancel full-size stop, compute `stop_qty = total - scale1 - scale2`, place reduced stop
3. This prevents stale full-size stops from permanently blocking profit-taking

**Today's Execution (INHD, BYAH, OCC, TDIC):**
| Symbol | Total | Scale1 (50%) | Scale2 (30%) | Stop (20%) |
|--------|-------|--------------|--------------|------------|
| INHD   | 139   | 70 @ +5%     | 42 @ +10%    | 27 @ -5%   |
| BYAH   | 2000  | 1000 @ +5%   | 600 @ +10%   | 400 @ -5%  |
| OCC    | 303   | 152 @ +5%    | 91 @ +10%    | 60 @ -5%   |
| TDIC   | 2000  | 1000 @ +5%   | 600 @ +10%   | 400 @ -5%  |

**Today's Fix (2026-06-09 10:02 AM ET):** OCC had full-size stop at entry price ($17.78) + scale-outs (152+91=243 shares). Cancelled full stop, placed reduced stop for remaining 60 shares @ $16.89 (-5%). Scale-out limits now have qty_available > 0.

**Code Pattern:**
```python
# After fills confirmed, for each position:
stop_qty = total_qty - scale1_qty - scale2_qty
# Cancel existing full-size stop
cancel_order(stop_order_id)
# Place reduced stop
place_stop_limit(symbol, stop_qty, stop_price, limit_price)
# Then place scale-out limits (now qty_available > 0)
place_limit(symbol, scale1_qty, scale1_price)
place_limit(symbol, scale2_qty, scale2_price)
```

**Critical:** Do this BEFORE market open if possible, or immediately after fills. The monitor cron must automate this partition logic.

### Extended Hours Stop Loss Handling (2026-06-08)
**Alpaca rejects market/stop orders with `extended_hours=true`** — 422 error: "stop orders are not eligible for extended hours trading"

**Correct Pattern for Pre-Market Stop Losses:**
1. Place entry limit order WITH `extended_hours=true`
2. Place stop limit/stop order WITHOUT `extended_hours` — queues for 9:30 AM regular session
3. For immediate pre-market exit: use LIMIT sell at current bid WITH `extended_hours=true`
4. Scale-out limit sells: place without `extended_hours` (queue for regular session)

**Real Example (RMSG):**
- Canceled market sell (would fail in pre-market)
- Placed limit sell @ 1.57 (bid) with `extended_hours=true` — pending fill
- Would need separate stop order without extended_hours for regular session protection

### Pre-Market Hard Stop Execution — BYAH (2026-06-09 10:28 UTC)
**Position:** 2,000 BYAH @ $1.55 avg entry | **Current:** $1.43 bid (no ask) | **P&L:** -6.5% (violated -5% hard stop)

**Workflow Executed Successfully:**
1. **Cancel all stale orders** on symbol first (prevents qty_available=0 block):
   - 2 limit sells (1000@$1.67, 600@$1.75)
   - 1 stop order (400@$1.47)
   - 1 stop_limit (400@$1.49 limit / $1.51 stop)
2. **Place limit sell at current bid** with `extended_hours=true`:
   - `curl -X POST ... -d '{"symbol":"BYAH","qty":"2000","side":"sell","type":"limit","time_in_force":"day","limit_price":"1.43","extended_hours":true}'`
3. **FILLED @ $1.45 avg** (positive slippage vs $1.43 limit — bid was $1.43, fill at $1.45)

**Key Rules for Pre-Market Hard Stops:**
- **NEVER use market/stop orders** in extended hours — rejected 422
- **ALWAYS cancel stale orders first** — full-position stops block scale-outs (qty_available=0)
- **Limit at current bid** with `extended_hours=true` — fills if liquidity exists
- **Verify fill** — check `filled_avg_price` vs limit

### Regular-Session Hard Stop Execution — TNGX (2026-06-09 10:22 AM ET) — PITFALL
**Position:** 139 TNGX @ $31.50 avg entry | **Current:** $29.50 bid | **P&L:** -4.94% (violated -5% hard stop at $29.925)

**What Happened:**
1. Market sell 139 shares placed → **filled @ $29.52 avg** as `sell_short` (not `sell`)
2. **Root cause**: Position was already partially closed by earlier scale-outs (119 shares sold at $29.51–$29.83). Only ~20 shares remained long. Market order for full 139 shares opened a 139-share short.
3. Emergency buy-to-close 139 @ $29.99 avg executed immediately to flatten.

**Critical Fix — Hard Stop Qty Must Match CURRENT Position, Not Original:**
- **Always use `qty_available` (or current `qty` if flat) for hard stop orders**, not the original entry quantity
- If scale-outs have filled, `qty_available` < original qty — placing full-size stop creates short risk
- For regular session: **use LIMIT at current bid** (not market) for immediate hard stops — prevents short if qty mismatch
- **Always verify position side after fill** — `sell_short` means short was opened, `sell` means long was closed

**Correct Pattern for Regular-Session Hard Stops:**
```bash
# 1. Get current position qty (from /v2/positions)
# 2. Cancel all open orders for symbol
# 3. Place LIMIT sell at current bid for CURRENT qty (not original)
curl -X POST "https://paper-api.alpaca.markets/v2/orders" \
  -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"SYMBOL","qty":"CURRENT_QTY","side":"sell","type":"limit","time_in_force":"day","limit_price":"BID"}'
```

### Crypto Positions — Missing Hard Stops (2026-06-09):**
All 8 crypto positions had scale-out limit orders but **zero -5% hard stops placed**. Closest to violation:
- SOLUSD: -2.9% (stop needed @ $63.73)
- DOTUSD: -2.6% (stop needed @ $0.93)
- XRPUSD: -1.9% (stop needed @ $1.11)
**Action**: On every monitor cycle, verify hard stops exist for ALL positions (equity + crypto). Place if missing.

**Code Pattern:**
```bash
# 1. Cancel all open orders for symbol
for id in $(get_open_order_ids SYMBOL); do
  curl -X DELETE "https://paper-api.alpaca.markets/v2/orders/$id" -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET"
done
# 2. Place hard stop limit at bid
curl -X POST "https://paper-api.alpaca.markets/v2/orders" \
  -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"SYMBOL","qty":"QTY","side":"sell","type":"limit","time_in_force":"day","limit_price":"BID","extended_hours":true}'
```

### Crypto Limit Sell Rejection — qty_available=0 from Scale-Out Limits (2026-06-09 15:54 UTC)
**NEW FINDING**: Alpaca paper trading rejects **LIMIT sell orders** for crypto when existing GTC scale-out limit orders consume all `qty_available` — distinct from stop order rejection.

```bash
# Attempted: DOT/USD sell 3305 limit $0.93 GTC
# Error: HTTP 403 { "available": "661", "balance": "3305", "code": 40310000, "message": "insufficient balance for DOT (requested: 3305, available: 661)" }
```

**Root Cause**: Existing scale-out limits (e.g., DOT/USD sell 991 @ $1.077 + 1,652 @ $1.028) hold 2,643 shares. Only 661 available for new orders.

**Workarounds**:
1. **Cancel scale-out limits → place hard stop limit → re-place scale-outs** (partition workflow, same as equities)
2. **Rely on sell-off detector (1-min cron)** to place MARKET sell on -5% breach — accepts slippage but guarantees exit

**Critical Difference from Equities**: 
- Equities: Stop orders work, partition workflow frees qty_available for scale-outs + stop
- Crypto: NO stop orders allowed, AND limit sells rejected when qty_available=0 → must cancel scale-outs first OR use sell-off detector market sell

See `references/crypto-stop-order-limitations.md` for stop order rejection; this session documents the **limit order rejection due to qty_available=0**.

### Bracket Orders Don't Support Extended Hours (2026-06-09)
**Alpaca rejects bracket orders with `extended_hours=true`** — 403 error: "bracket orders do not support extended hours trading"

**Workaround for Pre-Market Entries with Bracket Logic:**
1. Place entry limit order WITH `extended_hours=true` (simple limit, not bracket)
2. Place stop_limit sell order WITHOUT `extended_hours` (queues for 9:30 AM)
3. Place scale-out limit orders WITHOUT `extended_hours` (queue for regular session)
4. For true bracket behavior, use OTO (one-triggers-other) pattern or place orders sequentially

**Today's Example (MTEN):** Attempted bracket order with `extended_hours:true` failed. Placed entry limit + separate stop_limit instead.

### Alpaca Fills API — Different Field Names (2026-06-13)

**Pitfall**: The Alpaca account activities endpoint (`/v2/account/activities?activity_types=FILL`) returns fills with different field names than expected:

| Expected Field | Actual Field | Notes |
|---------------|-------------|-------|
| `filled_avg_price` | **`price`** | The fill price |
| `filled_at` | **`transaction_time`** | When the fill occurred |
| `asset_class` | *(absent)* | Not in fill objects — detect crypto by `/` in symbol |
| `symbol` | `symbol` | Same, but crypto uses `DOGE/USD` format |

**Code pattern**:
```python
# WRONG — these fields don't exist on fill objects
buy_price = float(buy.get("filled_avg_price", 0))
buy_time = buy.get("filled_at", "")

# CORRECT — use the actual Alpaca field names
buy_price = float(buy.get("price", 0))
buy_time = buy.get("transaction_time", "")
# Detect crypto: "/" in symbol
is_crypto = "/" in fill.get("symbol", "")
```

**Verification**: Always print a raw fill object first to confirm field names before writing matching logic.

### Trade Outcome Tracking (2026-06-13)

**Scripts**: `trade-outcome-tracker.py`, `scanner-performance.py`, `ruflo-pattern-learner.py`

**Purpose**: Track which scanners produce winning trades, learn patterns from outcomes, score scanner performance.

**How it works**:
1. `stock-gapper-trader.py` logs each entry to `scanner_log.json` via `log_scanner_signal(sym)`
2. `trade-outcome-tracker.py` matches buys to sells (FIFO), calculates win rate, avg RR, hold time
3. `scanner-performance.py` scores scanners by actual trade outcomes (composite: win_rate × 0.4 + avg_pnl × 0.3 + recent_trend × 0.3)
4. `ruflo-pattern-learner.py` extracts reusable patterns (hold time sweet spots, day-of-week effects, anti-patterns)

**Cron jobs**:
- `trade-outcome-tracker`: hourly 10AM-4PM ET M-F (no_agent, delivers to telegram)
- `scanner-performance-eod`: 3:35 PM ET M-F (agent-driven, combined EOD report)

**Data files** (in scripts directory):
- `trade_outcomes.json` — all matched round trips with P&L, hold time, scanner attribution
- `scanner_log.json` — which scanner found each symbol (date → symbol → scanner_name)
- `learned_patterns.json` — extracted patterns with confidence scores

**Key patterns discovered (28 historical trades)**:
- 5-15min holds avg +24.8% P&L (sweet spot)
- Scale-outs avg +17.0%
- Stop-losses avg 46min hold (hitting late)
- Wednesday: 0% WR (worst day)

### ⚠️ Parameter Drift — Documented Optimizations Never Applied (2026-06-23)

**Critical finding during bot evaluation**: The self-improving-agent skill documents "Backtest-Driven Bot Improvements" with optimized parameters (MIN_GAP_PCT=7, MIN_REL_VOL=4, MIN_DOLLAR_VOL=$1M, MAX_SPREAD_PCT=0.5%, PRICE_MIN=$1, loss limits=2). However, the actual `stock-gapper-trader.py` file still has the loose aggressive-mode settings from 2026-06-19 (MIN_GAP_PCT=1.5, MIN_REL_VOL=1.0, MIN_DOLLAR_VOL=$25K, MAX_SPREAD_PCT=5.0, etc.).

**Pattern**: A skill section describes improvements that were "applied" but the actual code never changed. This happens when:
- The skill is updated with improvement proposals (what should change) but the actual edit to the bot file was deferred or bypassed
- Future sessions assume the change already landed because the skill says so
- Result: The bot runs with unoptimized parameters for days/weeks while the skill misleadingly claims they were fixed

**Prevention — always verify parameter changes landed**:
1. Before trusting any documented improvement, grep the actual file: `grep -E "^(MIN_|MAX_|STOP_|PRICE_|GAP_|MACD_)" /c/Users/germi/AppData/Local/hermes/scripts/stock-gapper-trader.py`
2. Compare actual values against the skill's documented targets
3. If they don't match, the change was never committed
4. Apply the change now (do NOT defer it), then verify again

**Bot evaluation checklist**: See `references/bot-evaluation-checklist.md` for the full systematic evaluation pattern including parameter drift checks, missing features audit, script duplication audit, and SECTOR_MAP verification.

### ⚠️ learned_patterns.json Mixed Schema Pitfall (2026-06-19)

**Problem**: `learned_patterns.json` accumulates two different entry types in the same `patterns` array:
1. **Pattern entries** — from `ruflo-pattern-learner.py`: have `type`, `condition`, `description` keys
2. **Optimization snapshots** — from `scanner-auto-optimizer.py`: have `date`, `win_rate`, `optimization_score` keys (NO `type` key)

The pattern learner script crashed with `KeyError: 'type'` when iterating `existing_patterns` because optimization snapshot entries lack the `type` field.

**Fix applied**: Changed `p["type"]` to `p.get("type", "")` in `ruflo-pattern-learner.py` line 117. The script now handles mixed schemas gracefully.

**Root cause**: Two independent cron scripts (`ruflo-pattern-learner.py` and `scanner-auto-optimizer.py`) append to the same `patterns` array in `learned_patterns.json` without schema coordination. The optimizer writes optimization snapshots as pattern objects; the learner expects all patterns to have a `type` field.

**Prevention**: Any script that reads `learned_patterns.json` patterns must use defensive `.get("type", "")` instead of `p["type"]`. See `references/learned-patterns-schema.md` for the full schema documentation.

### Alpaca Paper Account Data Limitations (2026-06-13)

**Paper accounts return 403 on stock data endpoints** — this affects any script that tries to fetch underlying prices via Alpaca data API.

| Endpoint | Paper Account | Live Account |
|----------|--------------|-------------|
| `/v2/stocks/trades/latest` | ❌ 403 Forbidden | ✅ |
| `/v2/stocks/bars/latest` | ❌ 403 Forbidden | ✅ |
| `/v2/stocks/snapshots` | ❌ 403 Forbidden | ✅ |
| `/v1beta1/options/snapshots/{symbol}` | ✅ Works | ✅ |
| `/v2/stocks/quotes/latest` | ⚠️ Intermittent 403 | ✅ |

**Workaround — Yahoo Finance fallback for underlying price:**
```python
req = urllib.request.Request(
    f"https://query1.finance.yahoo.com/v8/finance/chart/{underlying}?range=1d&interval=1d",
    headers={"User-Agent": "Mozilla/5.0"}
)
with urllib.request.urlopen(req, timeout=10) as r:
    data = json.load(r)
    price = float(data["chart"]["result"][0]["meta"]["regularMarketPrice"])
```

**Rule**: Any `no_agent` script that needs live stock prices should try Alpaca first, then fall back to Yahoo Finance. Options snapshots (`/v1beta1/options/snapshots`) work on paper and can be used for option chain data.

### Options Snapshots Pagination (2026-06-13)

**Problem**: The Alpaca options snapshots API returns only the nearest expiries by default (`limit=200`). For QQQ, this means only DTE 2-4 contracts — useless for scanning weekly/monthly setups.

**Fix**: Paginate with `limit=1000` + `page_token`:
```python
all_snaps = {}
url = f"{ALPACA_DATA}/v1beta1/options/snapshots/{symbol}?feed=indicative&limit=1000"
for _ in range(5):  # max 5 pages = 5000 contracts
    data = api_get(url)
    all_snaps.update(data.get("snapshots", {}))
    token = data.get("next_page_token")
    if not token: break
    url = f"...&page_token={token}"
```

**Result**: 5 pages returns 5000 contracts covering DTE 2-34+ for QQQ, including weeklies and monthlies.

**Feed choice**: `feed=indicative` (free) vs `feed=opra` (paid subscription). Indicative works for scanning but quotes are delayed/modified.

## Alpha Vantage Integration (Added 2026-06-09)

**API Key:** `NFKX0R2UNTV6Q84L` (free tier, 5 calls/min)
**Skill:** `official/finance/stocks` — installed via `hermes skills install`
**Script:** `skills/stocks/scripts/stocks_client.py`

### What Alpha Vantage Provides (that Alpaca doesn't)
| Data | Alpaca | Alpha Vantage |
|------|--------|---------------|
| Market cap | ✅ (via bars) | ✅ (more reliable for micro-caps) |
| PE ratio | ❌ | ✅ |
| 52-week high/low | ❌ | ✅ |
| Company name | ❌ | ✅ |
| Price history | ✅ (bars) | ✅ (1mo, 3mo, 6mo, 1y, 5y) |
| Crypto prices | ✅ | ✅ (backup to CoinGecko) |

### Canonical Risk Parameters (2026-07-25)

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
## Integration in stock-gapper-trader.py
```python
AV_KEY = os.environ.get("ALPHA_VANTAGE_KEY", "NFKX0R2UNTV6Q84L")
AV_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
    "..", "skills", "stocks", "scripts", "stocks_client.py")

def av_enrich(symbols):
    """Enrich symbols with Alpha Vantage data (market cap, PE, 52w levels)."""
    # Calls stocks_client.py quote for top 5 candidates
    # Returns dict: {symbol: {market_cap, pe_ratio, 52w_high, 52w_low, short_name}}

def av_history(symbol, range_str="1mo"):
    """Get price history from Alpha Vantage via stocks_client."""
    # Calls stocks_client.py history for MACD fallback when Alpaca bars unavailable
```

### Usage
```bash
# Quote enrichment
ALPHA_VANTAGE_KEY=NFKX0R2UNTV6Q84L python stocks_client.py quote CCTG CHAI RGNT

# History for MACD fallback
ALPHA_VANTAGE_KEY=NFKX0R2UNTV6Q84L python stocks_client.py history CCTG --range 1mo
```

### Pitfall
- AV free tier: 5 calls/min. Batch top 5 candidates, don't call per-symbol.
- If AV_KEY not set, enrichment is silently skipped (graceful degradation).

## Telegram Alert Delivery

### Text + Voice Pattern (2026-06-19)

For urgent alerts (stop loss hits, significant moves), send BOTH text and voice to Telegram.

**Script:** `scripts/telegram_notifier.py` — unified text + voice sender

```bash
# Text only
python3 telegram_notifier.py --text "🚨 ALERT: DOT down 6%, approaching stop"

# Voice only (for voice alerts)
python3 telegram_notifier.py --voice /path/to/alert.mp3 --caption "DOT stop alert"

# Both (recommended for urgent alerts)
python3 telegram_notifier.py --text "🚨 ALERT MESSAGE" --voice /path/to/alert.mp3
```

**Voice Alert Pattern (Hermes cron context):**
1. Run monitor script (e.g., `crypto-stop-monitor.py`)
2. If alert triggered: generate voice via `text_to_speech` tool
3. Send voice via `hermes send` with `MEDIA:` prefix (proven 2026-06-19):

```bash
# Send voice — MEDIA: prefix handles binary upload correctly
hermes send --to telegram "MEDIA:C:\Users\germi\AppData\Local\hermes\audio_cache\tts_alert.mp3"

# Send text separately (if auto-delivery is not active)
hermes send --to telegram "🚨 Alert text here"
```

**Key finding (2026-06-19):** `hermes send --to telegram "MEDIA:<path>"` works for MP3 files from cron agent context. The `--file` flag does NOT work for binary (UTF-8 decode error), but `MEDIA:` prefix does. See `cron-scripting-patterns` skill for details.

**Telegram Bot API Notes:**
- Text: simple JSON POST to `/sendMessage`
- Voice: multipart form data to `/sendVoice`
- Max text length: 4096 chars (truncate at 3900)
- Voice caption: included in multipart form

**Credentials:**
- Env: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_HOME_CHANNEL` (NOT `TELEGRAM_CHAT_ID` — this var does not exist)
- Fallback: read from `.env` file at `C:/Users/germi/AppData/Local/hermes/.env` (see `cron-scripting-patterns` skill for discovery pattern)

### Cron Delivery Modes

| Mode | Script | Delivery | Use Case |
|------|--------|----------|----------|
| Silent when empty | `no_agent=True` | `[SILENT]` suppression | Normal monitoring |
| Always deliver | `no_agent=True` + print | Telegram text | Status updates |
| Urgent alert | `no_agent=True` + TTS | Text + voice | Stop loss, flash crash |

---

### Scripts (New as of 2026-06-25)
- `ross-scalper.py` — **PRIMARY execution bot** (Ross Cameron-style aggressive scalper). Scans top 10 gainers for 30%+ gaps with 5x+ volume, 10% portfolio per entry, 6% hard stop, 3% trailing, RSI/MACD/volume stall detection, auto re-entry on volume spike. Replaces `stock-gapper-trader.py` as the active trading bot.
- `gap-scanner.py` — Biggest gap % scanner. TradingView-based, sorted by gap DESC. Filters: $0.50-$200 price, 100K+ vol. Silent when empty. Cron: premarket every 3 min, market hours every 5 min. See `references/gap-market-mover-scanners.md`.
- `market-movers-scanner.py` — **NEW** Dual-view scanner (gainers + most active by volume). TradingView-based, no API keys needed. Cron: every 10 min 4AM-7PM. See `references/gap-market-mover-scanners.md`.
- `options-momentum-scanner-v4.py` — **NEW** Aggressive call options scanner. Scipy-free BS Greeks, 30-90 DTE, 0.40-0.70 delta, +100-200% targets. Replaces v3. Cron: every 5 min market hours, 2x daily spec scan. See `references/gap-market-mover-scanners.md`.
- `trading-rules.json` — Machine-readable trading rules
- `fast-market-scanner.py` — TradingView-based stock scanner (no_agent=True)
- `fast-crypto-scanner.py` — CoinGecko crypto scanner v2 with MACD (no_agent=True)
- `crypto-trading-bot-scanner.py` — Three-stage crypto momentum scalper (Volume Spike → Momentum → MACD). Uses Alpaca 1Hour bars via data API. Returns `[SILENT]` when no candidates pass all filters. Designed for cron execution with stdlib only.
- `sell-off-detector.py` — 1-min position monitor (no_agent=True)
- `live-data-feed.py` — Alpaca WebSocket stream (requires `websockets`)
- `small_cap_gappers.py` — Lightweight Alpaca-based gapper scanner
- `dashboard-server.py` — Local HTTP bridge for the trading dashboard
- `scripts/daily_report.py` — Pre-market/post-market report generator (run manually or via cron)
- `scripts/trading_bot_cycle.py` — **Full trading bot execution loop** (account → scan → MACD filter → entries → position management)
- `scripts/verify_broker_sdk.py` — **Ad-hoc broker-SDK + dashboard endpoint verifier** (sentinel pattern; works for moomoo, alpaca, IB, polygon)
- `stock-gapper-trader.py` — **Script-based stock gapper scanner + executor** (TradingView scan → MACD filter → Alpaca orders, no_agent=True)
- `stock-monitor.py` — Wrapper for monitor-only mode (scale-outs, stops, trails)

### Crypto Three-Stage Scanner (2026-06-24)
The `crypto-trading-bot-scanner.py` implements a three-gate filter for crypto momentum scalping:
1. **Volume Spike**: Recent 3-bar avg volume > 1.5x overall avg (from Alpaca 1h bars)
2. **Momentum**: Price > 0.3% over 3 bars AND RSI < 70
3. **MACD**: Bullish crossover on real 1h candles (MACD > Signal)

**Weekend data limitation**: Alpaca returns ~30 bars Fri-Sun; script uses `start=4 days ago` to guarantee 50+ bars for MACD(12,26,9).

**CRITICAL FIX (2026-06-24): End Parameter Required for Current Data**

**Problem**: The `get_bars()` function was only passing a `start` parameter to the Alpaca data API, which caused it to return stale bars from the weekend (June 20-22) even on Monday June 24. The scanner was analyzing 3-day-old data and finding no momentum signals.

**Root Cause**: Without an `end` parameter, the Alpaca API defaults to returning bars from the `start` date forward, but the weekend has reduced trading so only ~30 bars are available. The script would get the first 30 bars starting from the `start` date (Fri 4 days ago) and never reach the current bars.

**Fix**: Add `end=datetime.now(timezone.utc)` parameter to fetch the MOST RECENT bars:

```python
def get_bars(pair, timeframe="1Hour", limit=50):
    import urllib.parse
    try:
        encoded = urllib.parse.quote(pair, safe="")
        from datetime import timedelta
        start = (datetime.now(timezone.utc) - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ")
        end = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        data = data_request(f"/bars?symbols={encoded}&timeframe={timeframe}&limit={limit}&start={start}&end={end}")
        if data and "bars" in data and pair in data["bars"]:
            return data["bars"][pair]
    except:
        pass
    return []
```

**Result**: After this fix, the scanner correctly detected 3 candidates (XRP, DOGE, DOT) passing all three stages on 2026-06-24, and placed 2 orders (XRP and DOGE). DOT was skipped because it was already held in the portfolio.

**Key Learning**: Always use BOTH `start` AND `end` parameters with the Alpaca crypto data API to ensure you get the most recent trading bars, not just the first N bars from the start date.

See `crypto-trading-bot` skill's `references/three-stage-crypto-scanner-logic.md` for complete filter logic, thresholds, and diagnostic results for all 12 Alpaca pairs, and `references/session-2026-06-24-end-parameter-fix.md` for the full fix details.

### Continuous Self-Improvement Loop

A cron-driven engine (`scripts/self_improvement_loop.py`) runs every 6 hours to verify, learn, optimize, and decide on trading system health. Phases: SCAN (verify scanners) → LEARN (feed trade outcomes to AgentDB/DSPy) → OPTIMIZE (auto-tune thresholds by win rate) → VERIFY (syntax+smoke test) → DECISION (3-agent MoA vote: READY/IMPROVE/PAUSE). Verdicts logged to `scripts/logs/self_improvement_loop.jsonl`, checkpoints to `checkpoints/loop_status.json`.

Reference: `references/self-improvement-loop-engine.md` (full architecture, integration with DSPy/AgentDB/Ruflo, file map).

### MSYS Bash String-Escaping Trap (Windows)

**Symptom:** `SyntaxError: unterminated string literal` when running inline `python -c "..."` with Windows paths — even when the string looks correct in context.

**Root cause:** MSYS bash interprets `\\` in `python -c` strings before Python receives it. `r'C:\Users\...'` loses the `r` prefix through shell expansion. Even `'C:\\Users\\...'` can collapse depending on quoting depth (the shell consumes one layer, Python gets `C:\Users...` where `\U` is an invalid escape).

**Universal fix:**
1. **Write to a script file first** (`write_file` tool or `tempfile`), then `subprocess.run([path])` — zero shell interpolation.
2. **Or use POSIX paths** (`/c/Users/germi/...`) which MSYS handles natively without backslashes.
3. **Or use single-quoted heredocs** with `'EOF'` (uppercase, no expansion) in `terminal()`.

```python
# BROKEN — shell double-escapes before Python sees it
terminal('python -c "import ast; ast.parse(open(r\'C:\\Users\\germi\\foo.py\').read())"')

# FIXED — write file, run file
write_file("/c/Users/germi/AppData/Local/Temp/check.py", "import ast; ast.parse(open(r'C:\\Users\\germi\\foo.py').read())")
terminal("python /c/Users/germi/AppData/Local/Temp/check.py")

# FIXED — POSIX path, single quotes
terminal('python -c "import ast; ast.parse(open(chr(99)+chr(58)+chr(92)+"Users"..."')
```

**When it bites:** Three times this session — `disk_cleanup.py`, `cleanup_orphans.py`, and `self_improvement_loop.py` all failed inline execution because `terminal()` evaluated the Python string through MSYS before Python got it. Every time, the fix was "write to a real file, then run the file."

## Quick Reference Patterns
- `references/cron-telegram-alert-patterns.md` — Working curl and Python patterns for sending Telegram alerts from cron jobs (verified 2026-06-22)
- `references/scanner-inventory-reference.md` — canonical scanner file list, log locations, and latest observed scanner output
- `references/live-monitoring-infrastructure.md` — Sell-off detector, live WebSocket data feed, boot sequence
- `references/crypto-stop-order-limitations.md` — **Alpaca crypto stop order limitations & workaround (sell-off detector + market sell)**
- `references/monitor-session-2026-06-09-premarket.md` — **Tuesday 6:03 AM ET pre-market execution: 2 new entries (SUNE, SDOT), penny breaker blocked 6, MACD filter gap**
- `references/monitor-session-2026-06-09-midday.md` — **Tuesday 11:54 AM ET midday monitor: both circuit breakers active, crypto limit sell rejection (qty_available=0), lunch adjust, OCC 25% spread**
- `references/monitor-session-2026-06-09-postmarket.md` — Tuesday post-market review
- `references/after-hours-scanner-fixes-2026-06-09.md` — **After-hours scanner fixes: low-float never-ran bug, quiet threshold lowered to 5%, crypto paused weekdays, coverage extended to 7pm CT**
- `references/monitor-session-2026-06-09-agent-cron.md` — 14:19 UTC position monitor: TNGX hard stop filled (-6.32%), OCC scale-out blocked by full-size stop
- `references/monitor-session-2026-06-08.md` — Monday 5:20 AM ET monitor: hard stop fix, scale-out repair, TRADIER_TOKEN missing
- `references/monitor-session-2026-06-08-premarket-v2.md` — Monday 7:58 AM ET monitor v2: SMTK trailing stop fix, delayed_sip feed works, penny breaker confirmed
- `references/monitor-session-2026-06-08-cron-report.md` — Monday 10:59 AM ET monitor: order limit breach, penny breaker, TRADIER_TOKEN missing
- `references/monitor-session-2026-06-08-crypto-positions.md` — Monday 3:05 PM ET crypto position monitor: ADA scale-out blocked (qty_available=0), MCP close_position fails for crypto, MCP server unreachable
- `Hermes Trading Dashboard.html` — Glassmorphic liquid UI dashboard frontend
- `references/alpaca-api-parsing.md` — Patterns for parsing large Alpaca responses
- `references/sunday-premarket-execution-2026-06-07.md` — Sunday premarket bot execution case study (RMSG, BGMS)
- `references/sunday-premarket-2026-06-07-v2.md` — Sunday premarket bot execution case study (RMSG, BGMS)
- `references/premarket-execution-2026-06-08.md` — Sunday premarket bot execution case study (RMSG, BESS, SMTK)
- `references/monitor-session-2026-06-08-crypto-positions.md` — Monday 3:05 PM ET crypto position monitor: ADA scale-out blocked (qty_available=0), MCP close_position fails for crypto, MCP server unreachable
- `Hermes Trading Dashboard.html` — Glassmorphic liquid UI dashboard frontend
- `references/alpaca-api-parsing.md` — Patterns for parsing large Alpaca responses
- `references/sunday-premarket-execution-2026-06-07.md` — Sunday premarket bot execution case study (RMSG, BGMS)
- `references/sunday-premarket-2026-06-07-v2.md` — Sunday premarket bot execution case study (RMSG, BGMS)
- `references/premarket-execution-2026-06-08.md` — Sunday premarket bot execution case study (RMSG, BESS, SMTK)