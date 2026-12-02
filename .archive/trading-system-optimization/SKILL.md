---
name: trading-system-optimization
description: Continuously improve trading system performance across sessions. Daily auto-optimization of scanner parameters, pattern analysis from trade outcomes, optimization scoring, and persistent autopilot improvement loops. Integrates Ruflo AgentDB for pattern storage and Ruflo Autopilot for cross-session goal tracking.
metadata:
  hermes:
    tags: [trading, optimization, autopilot, scanner, performance, agentdb]
---

# Trading System Optimization

Continuous improvement loop for scanner/trading system performance. Uses trade outcome
data, pattern analysis, and autopilot-driven iteration to systematically improve win
rates, profit factor, and parameter tuning.

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│ Trade Data      │────▶│ Pattern Analysis │────▶│ Parameter Tuning │
│ (outcomes.json) │     │ (WR, PF, P&L,    │     │ (min_move, vol,  │
│                 │     │  hold time, day, │     │  spread, dollar) │
│                 │     │  scanner)        │     │                  │
└─────────────────┘     └──────────────────┘     └──────────────────┘
                               │                          │
                               ▼                          ▼
                        ┌──────────────────┐     ┌──────────────────┐
                        │ Optimization     │     │ AgentDB Pattern  │
                        │ Score (0-100)    │     │ Storage          │
                        │ (WR + PF + N +   │     │ (episodic tier)  │
                        │  consistency)    │     │ + autopilot      │
                        └──────────────────┘     └──────────────────┘
```

## Core Workflow: Scanner Auto-Optimizer

The daily auto-optimization workflow scans trade data, scores performance, tunes parameters,
and stores patterns — all as a `no_agent=true` cron job.

### Step 1: Load Trade Data
- Read `trade_outcomes.json` (dict with `trades`, `daily_stats`, `scanner_stats` keys)
- Read `scanner_log.json` and `learned_patterns.json`
- Handle both flat-list and dict formats

### Step 2: Analyze Patterns
- **Win Rate**: trades > 0 PnL / total trades
- **Profit Factor**: gross winnings / gross losses
- **Day-of-week breakdown**: identify weak days (e.g., Wednesday 0% WR = scale back sizing)
- **Scanner attribution**: which scanner produced which outcomes
- **Hold time**: winners avg vs losers avg (short holds = scalping success)

### Step 3: Fetch Top Gainers
- Try Alpaca REST API (`data.alpaca.markets/v2/stocks/movers`) with API key auth
- Fallback: silently skip — gainers are informational, not critical for optimization

### Step 5: Calculate Optimization Score (0-100)
A composite score from 4 components:

| Component | Max Points | Logic |
|-----------|-----------|-------|
| Win Rate | 30 | ≥60% = +20, ≥40% = +10, ≥25% = +5, <25% = -10 |
| Profit Factor | 25 | ≥2.0 = +20, ≥1.5 = +15, ≥1.0 = +5, <1.0 = -10 |
| Sample Size | 20 | ≥50 = +15, ≥20 = +10, ≥10 = +5, <10 = -5 |
| Consistency | penalty | -5 per weak day (<25% WR with ≥2 trades) |

**Day-of-Week Edge Detection**:
- Strong days (WR ≥ 40%): Increase position sizing by 1.5x
- Weak days (WR < 25%): Reduce sizing by 0.5x or skip trades
- Day performance calculated separately — does NOT affect overall WR but informs sizing rules

### Step 5: Tune Scanner Parameters
Compare current win rate against thresholds to suggest adjustments:

| Parameter | Low WR (<30%) | High WR (>60%) |
|-----------|---------------|----------------|
| `min_price_movement` | ↑ tighten | ↓ loosen |
| `min_volume_ratio` | ↑ increase | ↓ relax |
| `min_dollar_volume_k` | ↑ raise (liquidity) | — |
| `max_spread_pct` | ↓ tighten | — |

### Step 6: Store Patterns (AgentDB Hermes Session)
The standalone cron script saves output to local JSON files. The NEXT Hermes session
reads those files and stores them to AgentDB via MCP tools:

```
Bootstrap ingestion:
  1. Read scripts/optimization_report_YYYY-MM-DD.txt
  2. Parse optimization score + parameter suggestions
  3. agentdb_hierarchical_store(key="scanner:optimization:YYYY-MM-DD", tier="episodic",
     value='{"score":45,"wr":21.6,"wins":11,"losses":40,"pnl":-650.19,"pf":0.71}')
     NOTE: value MUST be a JSON-encoded string, NOT an object literal
  4. agentdb_pattern_store(type="trading", confidence=<win_rate/100>,
     pattern="Scanner optimization: score X, WR Y%...")
  5. mcp_ruflo_memory_store(namespace="context_reduction",
     key="trading:optimization:YYYY-MM-DD", upsert=true,
     value={"score":45,"wr":21.6,"pnl":-650.19,...})
  6. Delete report file after ingestion
```

**Important**: `agentdb_hierarchical_store` requires `value` as a JSON string, not an
object. If you pass an object it returns `"value must be a string"`. Use
`JSON.stringify()` or a pre-serialized string. `mcp_ruflo_memory_store` accepts objects
directly.

### Step 7: Generate Report
- Text report with: score, WR, P&L, PF, scanner rankings, day performance, tuning suggestions
- Saved to `scripts/optimization_report_YYYY-MM-DD.txt`
- **Include day-of-week WR analysis** — size up 1.5x on strong days (Thursday), reduce/skip on weak days (Wednesday)
- Delivered via Telegram (cron delivery: origin)

## Ruflo Autopilot Integration

Autopilot keeps the optimization loop running across sessions:

```yaml
Enable:  mcp_ruflo_autopilot_enable()
Config:  mcp_ruflo_autopilot_config(maxIterations=50, timeoutMinutes=240)
Goal:    "Continuously improve scanner performance by analyzing daily trade outcomes"
Check:   mcp_ruflo_autopilot_status() on every Hermes boot
```

Autopilot tracks task completion via AgentDB — even if the session ends, the goal persists
and the cron job continues running.

## AgentDB Key Conventions

| Key Pattern | Tier | Purpose |
|-------------|------|---------|
| `workflow:scanner-auto-optimizer` | semantic | Workflow definition |
| `scanner:params:baseline-YYYY-MM-DD` | semantic | Parameter baseline snapshots |
| `scanner:optimization:YYYY-MM-DD` | episodic | Daily optimization score + findings |
| `session:YYYY-MM-DD:*` | episodic | Per-session summaries |

## Event-Driven Architecture (2026-07-23)

**User preference: event-driven > polling.** "Why can't we subscribe to events that wake up the agents then they by default execute scripts?"

### Architecture
```
Market Event (Alpaca WS / Moomoo push)
  → trading-event-daemon.py (:5002) receives event
  → Writes to trading_events.jsonl
  → Broadcasts via SSE (/events/stream)
  → Dashboard updates in real-time
  → Agent wakes only on significant changes (fill, reject, stop hit)
```

### Components
| Service | Port | Script | Purpose |
|---------|------|--------|---------|
| Event Daemon | 5002 | trading-event-daemon.py | Alpaca WS trade_updates + Moomoo OpenD push + REST 60s fallback, SSE streaming |
| Live Data Feed | 5003 | live-data-feed.py | yfinance WebSocket live quotes (14 symbols), price API |
| Alpaca Scalper | — | ruthless-momentum-scalper.py | Alpaca paper execution (cron, 3 min) |
| Moomoo Scalper | — | moomoo-ruthless-scalper.py | Moomoo SIMULATE execution (cron, 3 min) |
| Moomoo Desk | 5000 | moomoo-desk.html | Trading desk UI (Overview, Level 2, Ledger, Chat) |

### Polling Rules (User-Corrected 2026-07-23)
- **REST fallback:** 60 seconds (NOT 10 seconds — user explicitly corrected "polling every 10 seconds is too much")
- **Cron intervals:** 3 minutes for scalpers (NOT 2 minutes — user said "cron should run every 3 minutes")
- **WebSocket:** Alpaca `trade_updates` stream (push, instant reaction)
- **Moomoo:** OpenD push callbacks for order updates (push)
- **SSE:** `/events/stream` endpoint for dashboard real-time updates

### Alpaca WebSocket Setup
```python
# Requires: pip install websocket-client
import websocket, json
ws = websocket.create_connection("wss://paper-api.alpaca.markets/stream")
ws.send(json.dumps({"action": "auth", "key": API_KEY, "secret": SECRET}))
ws.send(json.dumps({"action": "listen", "data": {"streams": ["trade_updates"]}}))
# Events: fill, partial_fill, canceled, expired, rejected, new
# NOTE: Alpaca free tier WS returns 404 for data feeds — only trade_updates works
```

### Moomoo Push Setup
```python
from moomoo import OpenSecTradeContext, SubType
ctx = OpenSecTradeContext(filter_trdmarket=TrdMarket.US, host="127.0.0.1", port=11111)
ctx.subscribe([SubType.ORDER], subscribe_push=True)
ctx.set_handler(SubType.ORDER, callback_fn)
# IMPORTANT: always close context in finally block to avoid hang
```

### yfinance Live Feed
```python
from yfinance.live import WebSocket  # NOT SyncWebSocket — that name doesn't exist
ws = WebSocket()
ws.subscribe(["AAPL", "MSFT", "NVDA", ...])
ws.listen(message_handler=on_quote)
# Serves prices on port 5003 via HTTP API
# Requires: pip install websockets protobuf
```

### Key Lesson
Polling every 10s creates unnecessary load and stale-data confusion. Event-driven with 60s REST fallback gives sub-second reaction on real events (fills, stops) while keeping API calls minimal. The daemon catches events between cron cycles.

## Cron Job Configuration

```yaml
name: scanner-auto-optimizer-daily
schedule: "0 16 * * 1-5"    # 4PM ET weekdays (Mon-Fri)
script: scanner-auto-optimizer.py
no_agent: true               # Script-based, no LLM cost
workdir: C:\Users\germi\AppData\Local\hermes
deliver: origin              # Telegram DM
```

## Trading Hours Configuration

**Regular Stocks (Equity)**: Trade during ALL market hours including pre-market (4:00 AM ET), regular hours (9:30 AM - 4:00 PM ET), and extended hours (until 8:00 PM ET). Active Monday-Friday.

**Crypto**: **WEEKEND-ONLY (user directive 2026-08-27 — supersedes all prior "weekday crypto, reduced size" guidance).** Crypto entries are prohibited Monday–Friday entirely; weekday overnight drift is smaller than spread+fees, so weekday crypto is a guaranteed churn tax (2026-08-27: 23 round-trips, all rank_rotation exits, −$193 realized). The window gate must be enforced inside `crypto_scalper.py` itself and fail CLOSED — cron `weekly_windows` config alone is insufficient (uncommitted edits, event-path bypass). See `trading-pitfalls` skill → `references/session-2026-08-27-crypto-churn-and-desk-isolation.md`.

**Schedule Summary**:
- Mon-Fri: Equity scalping only (pre-market + regular + extended). NO crypto entries.
- Sat-Sun: Crypto scalping (full size, 24/7).
- Market holidays: Crypto only (if market closed).

## Setup

The script lives at `HERMES_HOME/scripts/scanner-auto-optimizer.py`. It requires:
- Python 3.9+ standard library only (no pip dependencies)
- Read access to trade_outcomes.json, scanner_log.json
- Write access to scripts/ directory
- Network access to Alpaca REST API (optional, for gainers)

## System Audit (Green-Check) Procedure

When the user asks to verify "all servers up / all systems green / all crons have skills" across the trading profiles, run the reusable checklist in `references/system-audit-checklist.md`. Key non-obvious rules learned from a 2026-07-17 audit:

- **`no_agent: true` crons with `skills: []` are CORRECT** — they run as plain scripts. Do NOT assign skills to them; it breaks the job. Only agent-type crons need skills.
- **"Ruflo neural trader" is a script scorer, not a trained model.** `neural_status` shows `models: 0` normally. Real trades are in each profile's `scripts/trade_outcomes.json`, not in Ruflo.
- **Chrome CDP recovery**: relaunch headless on :9222 if down (see checklist). The recurring "could not reach browser CDP" error is this service being down, not a tool failure.
- Verify real trades + cron liveness — don't just confirm processes exist.

## MCP Server Integration

Hermes Agent supports Model Context Protocol (MCP) servers to extend functionality with external services like trading platforms, data providers, and utilities.

To add an MCP server:
1. Identify the server command and required arguments
2. Add to the `mcp_servers` section in your profile's `config.yaml`
3. Configure necessary environment variables (API keys, account IDs, etc.)
4. Restart Hermes gateway to activate

Example:
```yaml
mcp_servers:
  my-service:
    args:
      - "--port"
      - "3000"
    command: my-mcp-server
    enabled: true
    env:
      API_KEY: your_key_here
```

### Critical: Profile-Specific MCP Configuration

**Different trading profiles serve different purposes and require different MCP server configurations.** Never assume all trading profiles need the same MCP servers.

Key profile considerations:
- **alpaca-crypto**: Cryptocurrency trading (Alpaca crypto, Binance data, etc.)
- **hermes-trading**: Equity trading bot (Alpaca is core; **Tradier is optional per explicit user preference**)
- **moomoo**: Moomoo trading platform access
- **jarvis**: Voice assistant (may benefit from market data APIs for information, but not necessarily trading execution)
- **default**: General orchestration (minimal MCP configuration needed)
- **cloudforge**: Scheduler/automation (minimal MCP configuration for cron job context)

**User Preference Example**: The user explicitly stated "i dont care if hermes-trading had tradier" - meaning they do **not** want or require the Tradie MCP server configured in the hermes-trading profile. This demonstrates that MCP server configuration must be tailored to each profile's specific needs and user preferences.

**Configuration Strategy**:
1. Determine the primary function of each profile
2. Only add MCP servers that directly support that profile's core purpose
3. For informational profiles (like jarvis for voice assistance), consider market data APIs but not necessarily trading execution APIs
4. When in doubt, start with minimal configuration and add only what's specifically needed
5. Always verify profile-specific requirements rather than applying universal configurations

### Tradie MCP Server Configuration
To add the Tradie Brokerage API as an MCP server for appropriate profiles:
```yaml
mcp_servers:
  tradier:
    args:
      - mcp
      - start
    command: tradier-mcp-server
    enabled: true
    env:
      TRADIER_TOKEN: your_tradier_api_key_here
      TRADIER_ACCOUNT_ID: your_tradier_account_number_here
```

### File Permission Pitfalls
When editing Hermes profile configuration files (`config.yaml`):
- You may encounter "mv: cannot move" errors on Windows due to:
  - Antivirus software interfering with file operations
  - Insufficient write permissions to the Hermes directory
  - File locking by other Hermes processes
- **Solutions**:
  1. Use `hermes config` command instead of direct file edits when available
  2. Ensure you have write permissions to `C:\Users\<user>\AppData\Local\hermes\`
  3. Close any Hermes GUI applications that might be locking the files
  4. As a last resort, use the skill management tools (`skill_manage`, `write_file`) which handle file operations more reliably

### Verification Steps
After adding an MCP server:
1. Restart the Hermes gateway to load the new configuration
2. Verify the server is recognized: `hermes mcp list`
3. Test that the expected tools are available through your agent interactions
4. Confirm the configuration works in the intended profile(s) only

### Troubleshooting MCP Server Issues
If an MCP server doesn't appear to be working:
- Check that the command (`tradier-mcp-server` in this case) is available in your system PATH
- Verify environment variables are set correctly in the config
- Ensure the Hermes gateway has been restarted after configuration changes
- Check Hermes logs for MCP-related error messages

## Reference Files

- `references/scanner-auto-optimizer-impl.md` — Full implementation details, data format specs, error handling patterns, and 2026-06-15 session notes
- `references/free-data-sources.md` — Free market data sources for backtesting: yfinance (v1.4.1 MultiIndex pitfall), Alpaca free tier, Alpha Vantage, TradingView screener. Data availability, limitations, and preferred pipeline.
- `references/aggressive-momentum-config.md` — stock-gapper-trader.py config constants for aggressive vs conservative momentum scalping modes (2026-06-19)
- `references/day-of-week-sizing.md` — Day-of-week performance analysis and sizing multipliers (Thursday +1.5x, Wednesday 0.5x, WR-based rules)
- `references/scanner-diagnostic-workflow.md` — Full diagnostic trace procedure for investigating scanner attribution ("unknown" entries), learned_patterns vs code mismatch, and Telegram delivery verification (2026-06-21 session)
- `references/dspy-integration.md` — DSPy declarative LM integration for trading optimization: entry decision optimizer (BootstrapFewShot), optimized scanner prompts (MIPRO), pattern learning from trade outcomes, hybrid heuristic+DSPy approach, known pitfalls (2026-06-27 session)
- `references/tdd-debugging-patterns.md` — TDD RED→GREEN patterns for data pipeline bugs, importlib for hyphenated modules, bisecting hangs, unittest stderr capture, subprocess pitfalls on Windows (2026-06-28 session)
- `references/external-intelligence-fusion.md` — World Monitor integration for catalyst detection, A/B test architecture for trading strategies, neural prediction heuristic fallback pattern (2026-06-30 session)
- `references/eod-pipeline-reliability.md` — EOD pipeline gaps: --summary broken on no-fill days, learned_patterns malformed entries, consolidated fallback patterns (2026-07-05 session)
- `references/self-improvement-loop-engine.md` (in automated-trading-bot) — Full architecture of the cron-driven 5-phase improvement loop (SCAN→LEARN→OPTIMIZE→VERIFY→DECISION) integrating DSPy, AgentDB, Ruflo neural, and scanner auto-optimizer (job_id 058341504664, every 6h)
- `references/cron-auto-optimization.md` (below) — How the self-improvement loop feeds scanner thresholds to the daily auto-optimizer pipeline
- `references/system-audit-checklist.md` — Parallel green-check procedure: ports, Docker, MCP/broker health, cron `skills`/`no_agent` interpretation, real-trade verification, Ruflo neural interpretation, Chrome CDP recovery, disk-safe checks
- `references/pattern-learner-pipeline.md` — Continuous pattern extraction from decision_log.jsonl + trading_events.jsonl, cron'ed every 15m, stores to learned_patterns.jsonl + Ruflo AgentDB.
- `references/performance-diagnosis-2026-07-23.md` — Full root-cause analysis of -39% Alpaca / -$54K Moomoo performance. 6 root causes, all fixes applied, 10% loss goal enforcement.
- `references/fib-station-ui-fixes-2026-07-23.md` — Dashboard patches: Pelosi spotlight → congress performance ranking, legends sorted by performance, AI overlay badge, LIVE pulse indicator, x-dc template engine notes.

### Known Pitfalls

#### Always Check Latest API Docs Before Writing Integration Code (2026-07-23)
User corrected: "check the latest alpaca And moomoo docs" before writing order placement code. Broker APIs change, and assumptions from memory are often stale. Before writing any code that places orders, streams data, or uses broker-specific features:
1. Fetch the broker's current API docs (use `web_extract` on their docs URL)
2. Verify order type names, parameter shapes, and restrictions
3. Check extended hours limitations — they differ between brokers and change over time
4. Alpaca docs index: `https://docs.alpaca.markets/us/llms.txt` — find the right page
5. Moomoo docs: `https://openapi.moomoo.com/moomoo-api-doc/en/trade/place-order.html`

**What changed (2026-07-23):** Alpaca now supports `trailing_stop` as a native equity order type with `trail_percent` or `trail_price`. Prior assumption was that trailing stops had to be managed manually in code. They don't — the broker handles it.

#### Session-Dependent Exit Logic (2026-07-23)
See `references/session-dependent-exit-logic-2026-07-23.md` AND `references/limit-orders-only-and-session-exits-2026-07-23.md` for full details. Key rule: Extended hours = limit orders only (no stops/trails/brackets). Regular hours = native trailing_stop. NO market orders ever. Cron intervals: 3 min (not 2), REST poll 60s (not 10s).

#### Forced Flatten in Pre-Market Fails (2026-07-23)
`DELETE /v2/positions/{symbol}` places a **market order**, which is rejected during pre-market (4-9:30 AM ET). To close positions in extended hours:
1. Cancel ALL open orders (they lock shares via `held_for_orders`)
2. Wait 2 seconds
3. Place limit sell orders with `extended_hours: true` at 2% from current price
4. NEVER use `DELETE /v2/positions/{symbol}` during extended hours

Real incident: 4 positions stuck, all `DELETE` attempts returned 403 because pending orders held all shares. Fix: cancel orders first, then limit orders filled within minutes.

#### Short Positions Consume All Buying Power (2026-07-23)
Short positions on Alpaca paper consume ~50% of short value as margin. A single $83K short consumed ALL buying power ($0 BP). Momentum scalping is LONG-ONLY — if shorts appear, flatten immediately.

#### Alpaca Credentials in .env, Not config.yaml (2026-07-23)
Alpaca API keys live in `.env` files (`ALPACA_API_KEY`, `ALPACA_SECRET_KEY`), not in `config.yaml`. Scripts must read from env vars. The ruthless scalper's `load_alpaca_creds()` falls back to env vars if config.yaml doesn't have them.

#### Delegate Subagent Model Must Be Valid (2026-07-23)
`delegate_task` subagents inherit the parent's model. If the active model is a custom/provider-specific ID (e.g., `accounts/fireworks/models/glm-5p2`), subagents fail instantly with `HTTP 400: not a valid model ID`. When delegating, either:
1. Use `delegate_task` with a known-good model override in the delegation config
2. Or do the work yourself if the active model is non-standard
The subagent failed in 1.83s with 1 API call — not enough time to do anything useful.

#### Fib Station UI: x-dc Template Engine (2026-07-23)
The Fib Station dashboard is a legacy x-dc web-component app, NOT React. Key patterns:
- `sc-for` = list iteration, `sc-if` = conditional, `{{ var }}` = binding
- App logic is in inline `<script>` in index.html (not separate JS)
- `support.js` is the dc-runtime, NOT app logic
- To add new pages: add filename to `_PUBLIC_ROOT_FILES` in server script
- Build verification: `npm run build` (vite, builds legacy app successfully)

#### Moomoo SDK (Not MCP) for Broker Integration (2026-07-23)
No `moomoo-api-mcp` npm package exists. Moomoo uses the Python SDK (`pip install moomoo-api`) connecting to OpenD on port 11111. The SDK has native trailing stop support (`OrderType.TRAILING_STOP`). Alpaca scripts also don't need MCP — they use REST API directly from .env credentials.

#### Diagnosing Poor Trading Bot Performance
When trading bots show poor performance (low win rate, negative P&L, etc.), systematically check:
1. **Data Quality**: Verify market data is accurate and timely - check for gaps, delays, or incorrect pricing
2. **Parameter Drift**: Ensure scanner parameters still match current market conditions (run scanner-auto-optimizer)
3. **Execution Issues**: Confirm orders are being filled at expected prices (slippage analysis)
4. **Signal Validation**: Review that entry/exit signals are still valid (market regime changes)
5. **Risk Management**: Check if stop-loss and position sizing are appropriate for current volatility
6. **Technical Issues**: Look for API connection errors, rate limiting, or missing data feeds
7. **Comparison Baseline**: Compare current performance to historical periods to identify when degradation started

**When the system is NET NEGATIVE, check these concrete things FIRST (observed 2026-08-25 and 2026-08-27 — do not skip to parameter tuning):**

0. **Check WHAT the bot was trading, not just how well.** A losing day may be a scope violation, not a strategy problem. On 2026-08-27 the "losses" were entirely weekday crypto entries the user had prohibited — the fix was a scheduling gate, not parameters. Before analyzing trades, verify the traded set matches the allowed window/universe (query broker fills by asset class and hour).

1. **Stops are blowing through the configured level.** The canonical 10% fixed hard stop only matters if the protective order actually fills near -10%. On 2026-08-25, alpaca-1 equity exits averaged **-17.0%** and alpaca-2 **-15.1%**, with 71–85% of stops filling DEEPER than 10% (worst: -43.9%). A `stop` decision-log entry reading `hard stop hit -20.3% @ $2.08 | entry $2.61` means the position ran from $2.61 to $2.08 *before* the stop fired — either the protective order never armed at the broker, or it was a limit that could not fill through a gap. A stop that exits at -20% instead of -10% turns a breakeven book into a losing one. **Check this before anything else** — it is the single biggest lever on negativity.

2. **"Winners" in the log are dust/broken artifacts, not real trades.** Profitable `broker_exit` events showing +401%, +1448%, +163% are impossible for a real position — they are dust residues (qty 0.000000001) or a broken entry-price capture. They corrupt every win-rate/PF calculation. Filter them out before computing stats: exclude exits where `|pct| > 500%` or where the source position qty is below the dust threshold (`DUST_USD` / `CRYPTO_QTY_QUANTUM` in `broker_adapters.py`).

3. **The authoritative ledger is still zeroed.** `trade_cases.realized_pnl` read 0.00 across all 207 cases on 2026-08-25 — the exit-fill capture gap (first noted 2026-08-23) was never actually closed. Do NOT trust `realized_pnl` for the P&L answer; hand-parse `desks/*/logs/decision_log*.jsonl` instead (recipe in `references/decision-log-pnl-parsing.md`).

**Quick Diagnostic Commands**:
- `hermes cronjob list` - check if optimization jobs are running
- `cat scripts/optimization_report_*.txt` - review latest parameter suggestions
- `mcp_ruflo_agentdb_pattern_search --query "trading performance"` - review learned patterns
- `hermes trading get_account_info` - verify buying power and positions

### yfinance MultiIndex Columns (v1.4.1+)
yfinance 1.4.0+ returns MultiIndex columns: `df[('Close', 'SNOW')]` not `df['Close']`.
Old scripts using `df['Close']` will KeyError. Fix: access with `.xs('Close', axis=1, level=0)`
or reference by `('Close', symbol)` tuple. This affects ALL backtesting and data-fetching scripts
that use yfinance. The `trading_backtest.py` fetch functions need to be aware of this when
operating with single-ticker DataFrames.

### agentdb_hierarchical_store
`value` must be a JSON-encoded string, NOT an object/dict. Passing an object returns
`"value must be a string"`. Serialize with `json.dumps()` or use a pre-formatted string.
`mcp_ruflo_memory_store` accepts objects directly — use that when you need object storage
and Ruflo's semantic search.

### Scanner Attribution Gap
Trades logged with `"scanner": "unknown"` have two possible causes. **Distinguish before
debugging:**

1. **Pre-scanner-log dates**: The scanner_log.json was introduced on 2026-06-15. Any trade
   BEFORE this date will show "unknown" — this is expected, not a bug.
2. **Current missing attribution**: The entry point (scanner/trader) didn't call
   `log_scanner_signal()` before placing orders.

**Diagnostic trace**: Start at `trade_outcomes.json`, look at the `buy_time` field:
   - If date < 2026-06-15 → expected (pre-log). No fix needed.
   - If date >= 2026-06-15 → check `scanner_log.json` for that date + symbol.
     - If missing from scanner_log → the scanner script that placed that trade lacks
       the `log_scanner_signal()` call. Add it.
     - If present in scanner_log → the trade-outcome-tracker.py lookup logic is
       working. Attribution should show correctly.

**Verification**: The lookup in `trade-outcome-tracker.py` uses
`buy.get("transaction_time", "")[:10]` to extract the date (ISO format like
`"2026-06-15T14:00:00.123Z"` → `"2026-06-15"`). This matches `scanner_log.json` date
keys exactly. The scanner_log format is `{"YYYY-MM-DD": {"SYMBOL": "scanner-name"}}`.

**Fix for missing attribution**: Add `log_scanner_signal(symbol, scanner_name)` immediately
after identifying a candidate in any scanner script. The `stock-gapper-trader.py` already
calls this — other scanners (low-float, options, etc.) may need the hook.

### Learned Pattern Parameter Mismatch
The `learned_patterns.json` file may contain `parameter_suggestions` entries whose "from"
values **do not match** the current code constants in `stock-gapper-trader.py`. This was
observed on 2026-06-21:

```
learner suggested:  min_price_movement from=5  to=7
code has:           MIN_GAP_PCT = 1.5

learner suggested:  min_volume_ratio from=3  to=4
code has:           MIN_REL_VOL = 1.0

learner suggested:  min_dollar_volume_k from=500  to=1000
code has:           MIN_DOLLAR_VOL = 25000 (i.e. $25K)
```

This means the parameter_suggestions came from a **different analysis context** (different
scanner, different config version, or external analysis) — never apply them blindly.
**Always verify** suggested parameter "from" values against the actual code before acting.
If they don't match, the suggestion is stale or from a different config and should be ignored.

For the ground-truth config reference, see `references/aggressive-momentum-config.md`
which documents both the current aggressive mode and the old conservative defaults.

### SCANNER_PARAMS Baseline Must Match Primary Bot (2026-06-28)
The `scanner-auto-optimizer.py` has a `SCANNER_PARAMS` dict with `"current"` baselines for
each tunable parameter. **These MUST match the actual constants in `ross-scalper.py`** (the
primary execution bot), not `stock-gapper-trader.py` (legacy) and not hardcoded stale values.

As of 2026-06-28, `ross-scalper.py` constants:
```python
MIN_GAP_PCT = 30.0        # min_price_movement
MIN_REL_VOL = 5.0          # min_volume_ratio
MIN_DOLLAR_VOL = 500_000   # min_dollar_volume_k = 500 ($K)
MAX_SPREAD_PCT = 2.0       # max_spread_pct
```

**Bug observed**: optimizer had `min_price_movement: {current: 5}` but ross-scalper uses `30.0`.
Suggesting "5 → 7" for gap when the real value is 30 is useless and misleading.

**Fix pattern**: Use `_load_scanner_baseline()` to read actual constants via importlib:
```python
import importlib.util
spec = importlib.util.spec_from_file_location("ross_scalper_mod", SCRIPTS_DIR / "ross-scalper.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
baseline = {
    "min_price_movement": float(getattr(mod, "MIN_GAP_PCT", 30.0)),
    "min_volume_ratio": float(getattr(mod, "MIN_REL_VOL", 5.0)),
    "min_dollar_volume_k": float(getattr(mod, "MIN_DOLLAR_VOL", 500_000)) / 1000,
    "max_spread_pct": float(getattr(mod, "MAX_SPREAD_PCT", 2.0)),
}
```
Always include a fallback dict in case the import fails (file moved, syntax error, etc.).

### Day-of-Week Extraction Requires buy_time Parsing (2026-06-28)
The `analyze_patterns()` function in `scanner-auto-optimizer.py` groups trades by weekday.
**Bug**: it read `t.get("day", "unknown")` but `trade_outcomes.json` trades have a `buy_time`
ISO timestamp (`"2026-06-23T08:30:00Z"`), NOT a `"day"` field. Result: every trade showed up
under `"unknown"`, producing a useless single-bucket "day performance" report.

**Fix**: derive weekday name from `buy_time`:
```python
_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
buy_time = t.get("buy_time") or t.get("day")
if not buy_time:
    day = "unknown"
else:
    try:
        ts = buy_time.replace("Z", "+00:00") if isinstance(buy_time, str) else buy_time
        day = _WEEKDAYS[datetime.fromisoformat(ts).weekday()]
    except Exception:
        day = "unknown"
```

### Moomoo SDK Context Must Be Closed (2026-06-28)
The Moomoo `OpenQuoteContext` spawns a **non-daemon background thread** (`Thread-2 (_loop)`)
that keeps the Python process alive even after `main()` returns. If the context is held by
a module-level global and never closed, the script **hangs forever** on exit.

**Symptom**: cron job appears to run successfully (exit 0 in logs) but actually hangs until
the cron scheduler's timeout kills it — silently doing no useful work.

**Fix**: always close the context in a `finally` block:
```python
def _shutdown_l2():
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

**Verification**: run the script with a 30s timeout — if it exits cleanly within 5-10s, the fix works.
If it times out, the context is still leaking.

 a Hanging Script (2026-06-28)
When a script hangs with no output, use `importlib.util.spec_from_file_location` to load
the module and replicate `main()` step-by-step with timing prints:

```python
import importlib.util, time
spec = importlib.util.spec_from_file_location("mod", "path/to/script.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

t0 = time.time()
account = mod.get_account()
print(f"get_account: {time.time()-t0:.2f}s", flush=True)

t1 = time.time()
mod._init_l2()
print(f"_init_l2: {time.time()-t1:.2f}s", flush=True)
# ... continue until you find the step that hangs
```

Use `-u` flag for unbuffered output. Run with a short timeout (5-8s) to catch hangs quickly.
The step that doesn't print its timing line is where the hang occurs.

### Neural Models Undertrained (< 100 Trades) (2026-06-30)
Ruflo neural models return confidence ~0.33 (random) when trained on fewer than ~100 trades.
**Symptom**: All 3 models (classifier, MoE, transformer) return identical confidence of 0.3333.
**Impact**: Neural gate is effectively useless — cannot distinguish winners from losers.

**Fix**: Use local heuristic scoring as fallback (see `references/external-intelligence-fusion.md`).
The heuristic is derived from `learned_patterns.json` and Ross Cameron-style rules. When model
confidence exceeds 0 average, switch to actual model predictions. Keep heuristic as
permanent fallback for daemon-downtime resilience.

**Detection**: Log average confidence of last 10 predictions. If mean < 0.40, models are
undertrained — report "neural fallback active" in scan output.

### EOD Pipeline: --summary Silent on No-Fill Days (2026-07-05)
The `trade-outcome-tracker.py --summary` flag fetches fills from Alpaca API for
the last day BEFORE printing the summary. If zero fills (weekend, holiday), the
script exits silently at `len(fills)==0` without ever reaching the summary code.

**Impact**: Sunday EOD cron delivers empty output even though `trade_outcomes.json`
has 572 trades of data. The `--summary` flag requires API access when it shouldn't.

**Fix**: Restructure so `--summary` reads from the local file directly:
```python
if "--summary" in sys.argv:
    outcomes = load_outcomes()
    if outcomes["trades"]:
        stats = compute_stats(outcomes["trades"])
        # print from local file, skip API entirely
        return
```

### learned_patterns.json Malformed Entries (2026-07-05)
15 of 25 entries in `learned_patterns.json` are `condition: ?` / `type: ?` noise —
optimization records (`date`, `win_rate`, `parameter_suggestions`) leaked into the
patterns array without required `type`/`condition` fields.

**Fix**: Add a validation filter before saving:
```python
patterns["patterns"] = [p for p in patterns.get("patterns", [])
                        if p.get("type") and p.get("condition") and p["condition"] != "?"]
```

### External Intelligence Data Freshness (2026-06-30)
When fusing external data sources (World Monitor catalyst_output.json, news feeds, RSS):
always check the `scan_time` timestamp before using scores. Reject data older than 60 minutes
— stale news produces false catalyst signals. Use this guard:

```python
st = datetime.fromisoformat(scan_time.replace("Z", "+00:00"))
age_min = (datetime.now(timezone.utc) - st).total_seconds() / 60
if age_min > 60:
    return 0, []  # stale data
```

### Cross-Profile Memory at Capacity (2026-06-30)
Hermes MEMORY.md store has a 20,048 char limit. When full, new `add` operations fail.
**Signal**: "Memory at 99% — 19,990/20,048 chars"

**Resolution pattern** (all in one turn):
```python
1. Use `replace` to merge overlapping entries into shorter ones
2. Remove solvable/non-durable entries (resolved bugs, session-specific notes, CLI commands)
3. Then retry the add
```

**Durable entries to keep**: Account structures, trading rules, architecture decisions, pitfalls, user corrections.
**Safe to consolidate/remove**: Session-specific bug fixes that worked (captured in skills instead), "session X produced Y" narrative entries, entries across memory and skills.

**Rule of thumb**: Memory = current state. Skills = durable knowledge. If a "lesson" appears in both, drop from memory, keep in skills.

### Market Stream: Dynamic Top Gainers, NOT Hardcoded Symbols (2026-07-21)
**Rule**: `alpaca_market_stream.py` must NEVER use hardcoded symbol lists. Every session
pulls fresh top 10 gainers from TradingView scanner API, refreshes every 5 minutes.

**Config**: `GAINER_REFRESH_SEC=300`, `DEFAULT_POLL_SEC=30`, `DEFAULT_LIMIT=10`
**Endpoint**: `scanner.tradingview.com/america/scan` with columns
`[name, close, change, volume, relative_volume_10d_calc, market_cap_basic]`
**Filters**: close>$1, volume>100K, change>5%, is_primary=True
**Also includes**: current Alpaca positions (always visible regardless of gainers)
**Deployed to**: all 4 profiles (`default`, `hermes-trading`, `moomoo`, `tradier`)

**Alpaca free tier**: WebSocket returns 404. REST polling at 30s interval is the only
working approach. Do NOT attempt WS connection on free tier.

**Verification**: `process(action='poll')` on the background stream should show different
symbols every 5 minutes as gainers rotate. Same symbols all day = refresh broken.

### Alpaca Free Tier Data Constraints for Backtesting (2026-07-20)
Alpaca's free tier IEX feed has significant limitations for backtesting small-cap momentum strategies:

1. **1-min bars**: 7 days max lookback
2. **5-min bars**: 30 days max lookback
3. **IEX feed sparse for small caps**: Many sub-$5 stocks have very few bars even within the lookback window (SDOT: 101 bars over 5 days, SLND: 93 bars)
4. **Must use `start_date` parameter**: Without it, the bars endpoint returns only today's data for small caps
5. **Format**: `get_bars(symbol, "5Min", limit=1000, start_date="2026-07-15T00:00:00Z")`
6. **TradingView symbols need stripping**: `NASDAQ:AAPL` → `AAPL` (split on `:` and take last part) before passing to Alpaca API
7. **get_previous_close can return None**: Always guard with `if not bars: return None`
8. **Free tier WebSocket returns 404**: Use REST polling fallback (every 10s) instead of WebSocket for real-time data
9. **Snapshot data stale during pre-market**: Never trust Alpaca snapshots for gap detection — use TradingView scanner API with `premarket_change` column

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
| Trailing stop | **10% (base, widens dynamically)** | 10% default, auto-widens on runners (see below) |
| Hard profit target | **30%** | Sell full position if hit |
| Ratchet (profit taking ONLY) | +8% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +15% → partial | Does NOT move the stop |
| Ratchet (profit taking ONLY) | +23% → partial | Does NOT move the stop |

### Dynamic Stop Widening
Base 10%. Widen automatically based on trade context (validated by 21-symbol, 99-trade sweep):

| Condition | Trail | Rationale |
|-----------|-------|-----------|
| Default | **10%** | Sweep-verified optimal (16.76x profit factor) |
| Up 100%+ (runner) | **15%** | Let winners breathe |
| Up 200%+ (mega-runner) | **18%** | Don't shake out of life-changing moves |
| Entry gap > 100% | **12%** | More volatility needs more room |
| Sub-$1 entry price | **12%** | Penny stocks need wider berth |

Applied via `compute_trail_pct()` in ruthless-momentum-scalper.py. Verifies entry_price, current_price, and gain% to select the appropriate trail.

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | Only during regular market hours |
| Preferred order type | Limit orders near mid-price |
| Execution | Listening sockets + broker-side price alerts |