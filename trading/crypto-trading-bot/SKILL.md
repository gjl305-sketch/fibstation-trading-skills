---
name: crypto-trading-bot
description: "Automated 24/7 crypto trading bot — CoinGecko scanners, Alpaca crypto API integration, position management, stop-loss enforcement, and Telegram alert delivery."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [trading, crypto, alpaca, coingecko, telegram, automation]
---

# Crypto Trading Bot

Automated 24/7 crypto trading bot with CoinGecko scanners, Alpaca crypto API integration, position management, stop-loss enforcement, and Telegram alert delivery.

## Status
**Active** — Running on Alpaca paper trading account. Weekend scanner `*/15` and stop monitor `*/5` on Sat-Sun. Equity scanners Mon-Fri.

## Related Skills
- `automated-trading-bot` — trading bot architecture, scanners, live data feed, cron patterns
- `momentum-scalping-strategy` — equity momentum rules (crypto mirrors these)
- `crypto-momentum-strategy` — crypto-specific momentum scalping rules
- `cufolio` — GPU-accelerated Mean-CVaR portfolio optimization (cuOpt)
- `copilotkit-agui` — AG-UI protocol for real-time agent-to-frontend streaming
- `writing-plans` — TDD implementation planning for complex multi-phase deployments
- `self-improving-agent` — self-reflection, verification, proactive behavior
- `honcho` — cross-session memory
- `ruflo` — AgentDB, autopilot, neural, swarm, hive-mind
- `cron-scripting-patterns` — cron path, workdir, delivery, delivery, and no_agent troubleshooting

## Weekend Mode

**User preference**: On Saturdays and Sundays, crypto trading is the **primary focus**. Equity scanners are Mon-Fri only and are idle on weekends. The user expects crypto scanning, stop monitoring, and position management to be active on weekends.

**Cron jobs** — Weekend-specific (day-of-week `0,6`):
- `crypto-weekend-scanner` — `*/15 * * * 0,6`, no_agent, `crypto-momentum-scanner.py`
- `crypto-weekend-stop-monitor` — `*/5 * * * 0,6`, no_agent, `crypto-stop-monitor.py`

### Pitfall: Weekend Volume Dip Causes Silent Scanners

**Problem**: On Saturdays and Sundays, crypto trading volume drops significantly. The Alpaca-based three-stage scanner (`crypto-momentum-scanner.py`, `crypto-trading-bot-scanner.py`) uses a Stage 1 filter requiring volume > $5M + spike 1.5x average — this blocks everything on low-volume weekends, producing `[SILENT]` even when there are real price moves.

**Detection (2026-06-27)**: `crypto-scanner-diagnostic.py` showed:
```
Stage 1 (Volume > $5M + spike 1.5x avg): 0 coins
Stage 2 (Momentum + RSI<70): 0 coins
Stage 3 (MACD bullish): 0 coins
```

**Fix**: Fall back to the CoinGecko broad scanner (`cron_crypto_scan.py`) which uses lower volume thresholds (vol/mcap ratio) and scans top 250 coins instead of just Alpaca-tradable pairs. This finds signals even in quiet weekend markets — but those signals may not be tradable on Alpaca. Always cross-check against Alpaca's available crypto pairs.

Also ensure `crypto-momentum-scanner.py` has the `--top 15` or similar flag to expand its search scope on weekends.

### Moomoo Crypto Limitation

Moomoo OpenD (this instance, PID on port 11111) does **not** support crypto pairs. All crypto market data, trading, and position management go through Alpaca only. Moomoo is for US/HK equities and Level 2 confirmation.

See `references/session-2026-06-27-saturday-crypto-mode.md` for the full Saturday execution pattern.

## Pitfall: execute_code Blocked in Cron Mode

**CRITICAL**: In cron/scheduled mode, the `execute_code` tool is blocked (raises `RuntimeBlocked`) because it runs arbitrary local Python, including subprocess calls. There is no user present to approve it.

**Fix**: Use one of these patterns instead:

**Pattern A — Standalone script (preferred for complex scanning):**
Write a `.py` file using `skill_manage(action='write_file')`, then run it via `terminal`:
```bash
python3 /c/Users/germi/AppData/Local/hermes/scripts/cron_crypto_scanner.py
```
The script should use only Python stdlib (`urllib.request`, `json`, etc.) so it has no dependency requirements.

**Pattern B — Inline `terminal` + `python3 -c` (simple computations):**
```bash
curl -s -H "APCA-API-KEY-ID: $KEY" ... | python3 -c "
import json,sys
data=json.load(sys.stdin)
# compute and print
"
```

**Pattern C — Direct curl + shell filtering:**
Use `grep`, `awk`, `jq` for simple field extraction without Python.

See `scripts/cron_crypto_scanner.py` for a complete standalone example.

## Pitfall: MCP Server Disconnected - Use curl Fallback

**CRITICAL**: When MCP server 'alpaca' returns "not connected", immediately fall back to direct REST API calls. The MCP server uses `uvx alpaca-mcp-server` which can fail silently.

**Fix**: Use curl commands with credentials extracted from `config.yaml`:

```bash
# Extract keys from config (correct path on Windows)
API_KEY=$(grep ALPACA_API_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')
SECRET=$(grep ALPACA_SECRET_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')

# Get crypto positions only
curl -s -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/positions" | python3 -c "import json,sys; data=json.load(sys.stdin); print(json.dumps([p for p in data if p.get('asset_class')=='crypto'], indent=2))"

# Check open orders
curl -s -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open" | python3 -c "import json,sys; data=json.load(sys.stdin); print(f'{len([o for o in data if \"USD\" in o.get('symbol','')])} crypto orders active')"
```

**Windows path note**: Use `/c/Users/germi/...` (MSYS-style) not `C:\Users\...` for bash scripts.

## Modules
- `scanner.py` — CoinGecko market data fetcher, identifies momentum signals
- `trader.py` — Alpaca order placement, position tracking
- `stop_monitor.py` — Stop-loss/take-profit enforcement
- `delivery.py` — Telegram text+voice alert delivery

## Output Enhancement Pattern

**Problem**: Scanner reports `N signals (vol+momentum confirmed)` but shows no orders. This creates ambiguity about whether signals were detected but filtered, or no signals existed.

**Solution (applied 2026-06-23)**: Add candidate display block before skipped list:

```python
if candidates:
    lines.append("")
    lines.append("📊 CANDIDATES:")
    for c in candidates[:3]:
        lines.append(f"  {c['pair']}: vol:{c['vol_ratio']:.1f}x mom:{c['momentum']:.1f}% rsi:{c['rsi']}")
```

**Result**: Clear visibility into what signals passed filters, even when orders are skipped due to existing positions. See `references/session-2026-06-23-scanner-near-miss.md` for full example.

See `references/session-2026-06-23-15min-cycle-stop-failure.md` for the 15-min cycle stop protection failure + hot signal combined alert pattern.

## Diagnostic Tools
- `scripts/verify_stop_protection.py` — Quick diagnostic for positions lacking stop protection (run before reporting healthy). Proactive detection for -2% to -5% range.
- `scripts/emergency_sell.py` — Handles stop violations: cancels pending orders, places market sell for full position
- `scripts/cron_crypto_scan.py` — Standalone CoinGecko scanner using only Python stdlib (no pip deps). Designed for cron mode where `execute_code` is blocked. Runs via `terminal`: `python3 /c/.../cron_crypto_scan.py`. Fetches top 250 coins, applies momentum scoring formula (threshold ≥50), outputs structured report.
- `scripts/crypto-trading-bot-scanner.py` — Three-stage momentum scalper (Volume Spike → Momentum → MACD). Uses Alpaca 1Hour bars via data API. Returns `[SILENT]` when no candidates pass all filters. Designed for cron execution with stdlib only.
- `scripts/crypto-scanner-diagnostic.py` — Stage-by-stage filter breakdown when scanner returns `[SILENT]`. See `references/three-stage-filter-diagnostic.md`.

### Weekend Data Limitation (2026-06-24)
- Alpaca 1Hour bars only return ~30 bars on weekend (Fri-Sun reduced trading)
- Need `start` parameter 4 days back to guarantee 50 bars for MACD(12,26,9)
- Script uses: `start = (datetime.now(timezone.utc) - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ")`
- Without this, MACD computation fails due to insufficient bars (<30)

### CRITICAL FIX: End Parameter Required for Current Data (2026-06-24)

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

## Diagnostic Tools
- `scripts/crypto-scanner-diagnostic.py` — Shows stage-by-stage filter breakdown when scanner returns [SILENT]

## References
- `references/coingecko-api-format-evolution.md` — CoinGecko field name changes
- `references/stop-loss-coingecko-fallback.md` — CoinGecko-based price checking when Alpaca auth fails
- `references/coingecko-fallback-for-cron.md` — CoinGecko API pattern when Alpaca credentials unavailable (cron jobs, fresh installs)
- `references/alpaca-crypto-availability-check.md` — Verify Alpaca availability before reporting hot signals (updated 2026-06-23 with non-tradable signal example)
- `references/alpaca-fast-crypto-scoring.md` — Alpaca-based scoring formula and thresholds
- `references/crypto-stop-thresholds.md` — Stop thresholds differ: -8% hard stop / -5% warning for crypto vs -3.5% for equities
- `references/no-stop-warning-2-5-range.md` — Proactive warning pattern for positions 2-5% underwater without stop orders (includes 2026-06-23 trigger pattern)
- `references/proactive-stop-warning-script.md` — `verify_stop_protection.py` implementation details and usage
- `references/stop-protection-verification-command.md` — Direct API verification commands for checking stop orders on crypto positions
- `references/session-2026-06-23-no-stop-detection.md` — Implementation gap: cycle scan warns P&L without stop order verification
- `references/session-2026-06-23-position-warnings.md` — Positions in warning zone (-2% to -5%) without stops need escalation
See `references/three-stage-filter-diagnostic.md` — Debug pattern for silent scanners showing filter stage breakdown
- `references/three-stage-crypto-scanner-logic.md` — Complete three-stage filter logic, thresholds, and 2026-06-24 diagnostic results for all 12 Alpaca pairs
See `references/emergency-sell-resolution-2026-06-23.md` for step-by-step emergency sell resolution pattern.

### Session 2026-06-23 — Stop Protection Warning
See `references/quiet-market-stop-protection-failure.md` for the pattern when no hot signals are found but positions in the -2% to -5% range lack stop orders — this requires immediate warning even though it's not a [SILENT] cycle.
See `references/session-2026-06-23-stop-protection-warning.md` for the warning pattern when positions have no stop orders in the -2% to -5% range.
- `references/session-2026-06-23-scanner-near-miss.md` — Scanner output enhancement: display candidates table even when orders skipped due to existing positions
- `references/session-2026-06-23-nontradable-hot-signals.md` — When CoinGecko finds hot signals but none are available on Alpaca

## Stop-Loss Fallback
See `references/stop-loss-coingecko-fallback.md` for CoinGecko-based price checking when Alpaca auth fails.

## Configuration
- Hot signal threshold: ≥3.0% 1h change AND vol/mcap ratio ≥0.05
- Scan scope: Top 50 coins (expanded to 250 for broader signal detection)
- Delivery: Text via auto-delivery, voice via Telegram Bot API `sendVoice`

### CoinGecko API Notes
See `references/coingecko-api-format-evolution.md` for the critical field name changes:
- Query params: `price_change_percentage=1h,24h` (short names)
- Response fields: `price_change_percentage_1h_in_currency`, `price_change_percentage_24h_in_currency`

### Pitfall: price_change_percentage Returns None
When querying CoinGecko with `price_change_percentage=1h,24h`, the response field `price_change_percentage` may be `null` in the JSON rather than a dict or list. Always access the individual percentage fields (`price_change_percentage_1h_in_currency`, `price_change_percentage_24h_in_currency`) directly and use `or 0` fallback to handle None values.

## Delivery Pattern (Score-Based)

**Scanner scoring threshold:** Score ≥50 from `crypto-momentum-scanner.py` (integrated scoring)  
**Hot signal criteria:** Both conditions must be met:
- 1h change ≥3.0% AND vol/mcap ratio ≥0.05 (CoinGecko-based filter) AND score ≥50 (integrated scoring)

When the cron job references `fast-crypto-scanner.py` but it does not exist, the agent must resolve to `crypto-momentum-scanner.py` which has a compatible scoring formula. Both scripts use the same threshold of 50 for hot signals.

**Alert conditions:**
- Hot signals (meets all three): Generate voice via `text_to_speech`, send text + voice to Telegram
- Warm/momentum candidates (score 30-49 or single criterion): Text-only to Telegram (no voice alert)
- No significant signals: Text-only with position status

## Stop Protection Verification (CRITICAL)

**Before reporting healthy, ALWAYS verify stop orders exist.** Positions in -2% to -5% without stops are high-risk — they will likely hit -8% hard stop before next cycle.

**Quick check command:**
```bash
# Check stop orders on crypto positions
curl -s -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open&symbols=SYMBOL" | jq '.[] | select(.order_class=="oco" or .type=="stop")'
```

If no stop/oco orders exist on a position with -5%+ unrealized loss, place a market sell immediately (Alpaca does not support stop_limit for crypto).

The `crypto-momentum-scanner.py` uses integrated scoring:
- 24h price movement (50 pts max): +20% = 50 pts, +10% = 40 pts, +5% = 30 pts, +3% = 20 pts
- 1h momentum bonus (15 pts max): +5% = 15 pts, +2% = 10 pts
- Volume confirmation (30 pts max): vol/mcap ≥0.3 = 30 pts, ≥0.15 = 20 pts, ≥0.05 = 10 pts

See `references/alpaca-fast-crypto-scoring.md` for the Alpaca-based scoring formula details.

### Voice Templates

**Hot Signal (score ≥50)**: `Crypto scanner alert! [Symbol] moving [X]%, volume [Y]. Momentum play detected.`

This follows the cron job prompt specification for concise voice alerts when hot signals are found.
**Stop Warning**: `Crypto stop alert! [Symbol] at [X]% loss, approaching stop. Position unprotected.`
**Stop Protection Failure** (position in -2% to -5% with ZERO stop orders): `Crypto stop alert! [Symbol] at negative [X] point [Y] percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected.`
**No-Stop Violation** (2026-06-23 DOTUSD incident): `Crypto stop alert! DOTUSD at negative eleven point zero one percent loss, exceeding negative eight percent hard stop. Emergency market sell order placed for three hundred thirty eight point nine DOTUSD. Position closed. No stop order was active. Stop protection failure confirmed.`

**Voice generation rules (updated 2026-06-23):**
- **Hot signals (score ≥50)**: Generate voice + text
- **Stop protection failures (positions in -2% to -5% with NO sell orders)**: Generate voice + text — **even in quiet markets**
- **No hot signals AND all positions healthy**: Text-only (skip voice)
- **Profits evaporating without trailing stops**: Text-only with warning note

## Pitfall: Non-Tradable Hot Signals on Alpaca

**Problem**: CoinGecko API returns hot signals for coins that are not available on Alpaca (e.g., SYN/USD, ARX/USD, DEXE/USD, RESOLV/USD). When scanner finds hot signals via CoinGecko but Alpaca REST API is unavailable or returns empty, the candidate pool appears valid but trading is not possible.

**Detection Pattern**: Run CoinGecko scan first, then cross-check with Alpaca symbol availability via `GET https://paper-api.alpaca.markets/v2/assets?asset_class=crypto`. If hot signals exist but none overlap with Alpaca tradable symbols, report "market momentum detected but no tradable symbols available."

**Example** (2026-06-23):
- CoinGecko found: SYN (90), ARX (75), RE (70), DEXE (68), WLD (58), RESOLV (50)
- Original script pairs: BTC/USD, ETH/USD, SOL/USD, etc. — none achieved hot scores
- Result: Strong market momentum, but original target pairs were not in hot zone

**Example** (2026-06-23 evening cycle):
- BEAT/USD (Audiera) score 70 — +4.99% 1h, +34.27% 24h, vol/mcap 0.0724
- Cross-check via `GET /v2/assets?asset_class=crypto&status=active` — 0 matches for "BEAT" (Alpaca has 73 tradable cryptos, none include BEAT)
- Result: Market momentum detected but no tradable symbols available for this move

Stablecoins (USDC, USDT) have massive trading volume but zero price momentum. They ALWAYS pass Stage 1 volume filter but fail Stage 2 momentum check. When debug output shows only stablecoins at Stage 1, the scanner is correctly filtering out false positives.

### Pitfall: Stop-Limit Orders Rejected for Crypto

**CRITICAL**: Alpaca paper trading does NOT support `stop` or `stop_limit` order types for crypto symbols. Attempting to place these orders returns `422 invalid order type for crypto order`. The `crypto-stop-monitor.py` script places stop_limit orders at line 100 — these will fail.

**FIX IMPLEMENTED 2026-06-23**: The script must use `type: market` for crypto exits, not `stop_limit`. The corrected logic at line 94-109 uses market orders when P&L < -8%.

### Pitfall: Emergency Sell When Scale-Out Orders Block Qty

**Scenario**: Position has scale-out limit sells placed above current price. When price drops below -8% stop threshold, `qty_available` can show 0 because pending orders hold the quantity.

**Resolution Pattern** (2026-06-23):
1. Cancel ALL open orders for the symbol first:
   ```bash
   curl -X DELETE -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
     "https://paper-api.alpaca.markets/v2/orders?symbols=$SYMBOL"
   ```
2. Verify qty_available is now full via positions endpoint
3. Place full market sell with the symbol format `DOT/USD` (not `DOTUSD`)
4. Use `qty` from positions endpoint (string format accepted by API)

### Correct Approach
Stops are enforced **programmatically** by placing **market sell orders** when price triggers. Never attempt stop_limit orders for crypto. See `references/crypto-stop-monitor-fix-2026-06-23.md` for the emergency sell workaround when partial qty available due to pending orders.

See `references/emergency-sell-resolution-2026-06-23.md` for step-by-step resolution pattern with bulk order cancel and market sell.

## Pitfall: Positions Without Stop Protection

**CRITICAL**: Always verify stop orders exist on positions before reporting healthy. A position can be -5%+ with only scale-out limit sells (above current price), which provide zero downside protection. **Proactive detection** is required: positions in the -2% to -5% range without stop orders are unprotected and will likely breach hard stop before next cycle.

## Pitfall: Quiet Market ≠ Safe Positions

**CRITICAL**: A "quiet market" scan (no hot signals) does **NOT** mean "safe to report [SILENT]". Positions in the -2% to -5% range without stop orders represent risk exposure even when no new trade opportunities exist.

**Pattern**: Market momentum flat → scanner returns no signals → position at -5% with only scale-out limits above market → **STILL requires warning**.

**Detection**: Check `sell_orders_count == 0` OR all sell orders have `limit_price > current_price` for positions with -2% to -5% P&L. If true, escalate to voice warning.

**If no stop orders on position with -5%+ P&L**: This is a system failure requiring immediate voice alert, regardless of market conditions. Use the `quiet-market-stop-protection-failure.md` reference for the full pattern.

### Proactive Warning Pattern (2026-06-23)

When scanning detects positions at:
- **-5%+**: WARNING + voice alert if NO sell orders linked (stop protection failure)
- **-2% to -5%**: **ESCALATE** when `pl_pct < -0.02 and sell_orders_count == 0` → Generate voice warning "approaching stop threshold, position unprotected"

**CRITICAL**: Always verify sell orders exist via `GET /v2/orders?status=open&symbols=SYMBOL` before reporting positions as protected. The script may report P&L status but positions without any sell orders are **unprotected** regardless of the P&L level. If `sell_orders_count == 0` on a position with -2% to -5% P&L, this is a **stop protection failure** requiring immediate voice alert.

**Quick check**:
```bash
# Check stop orders exist on a position
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open&symbols=$SYMBOL" | \
  jq '.[] | select(.side=="sell")'
```

If no sell orders on a position with -5%+ P&L, this is a **system failure**.

### Session 2026-06-23 (Evening Cycle) — Stop Protection Warning

**Scanner**: No hot signals (GRASS +2.65% 1h top mover, below 3% threshold)
**Positions**: 4 crypto positions, 3 with "profits evaporating" (LINKUSD +0.52%, SOLUSD +1.54%, UNIUSD +0.37%)
**Critical Finding**: **AAVEUSD at -2.84% with ZERO stop orders** — position in -2% to -5% danger zone, completely unprotected

**Actions Taken**:
1. Text alert sent with full position breakdown
2. **Voice alert generated**: "Crypto stop alert! AAVEUSD at negative two point eight four percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected."
3. Voice + text delivered to Telegram

**Required Action**: Place stop orders immediately on AAVEUSD before it breaches -5% warning threshold. Per crypto-stop-monitor logic, use market sell orders (Alpaca does not support stop_limit for crypto).

---

### Session 2026-06-24 (15-min Cycle) — AAVEUSD Stop Protection Failure in Quiet Market

**Scanner**: No hot signals (top mover: BTW +2.31% 1h, below 3% threshold)
**Positions**: 6 crypto positions
**Critical Finding**: **AAVEUSD at -3.97% with ZERO stop orders** — position worsened from -2.84% (prior cycle) to -3.97%, still completely unprotected

**Key Detail**: AAVEUSD moved from -2.84% (2026-06-23 evening) to -3.97% (2026-06-24 15-min cycle) — a 1.13% deterioration with NO stop protection added in between.

**Actions Taken**:
1. Scanner: `cron_crypto_scan.py` via terminal (stdlib only)
2. Position check: Direct REST API (MCP server returning 500 errors)
3. Stop verification: Queried `/v2/orders?status=open` — zero crypto sell orders
4. Voice alert generated via `text_to_speech`
5. Text + voice delivered to Telegram via multipart/form-data

**Voice Template Used**:
```
Crypto stop alert! AAVEUSD at negative three point nine seven percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected. No hot signals detected.
```

**Key Learning (Reinforces Quiet Market Pitfall)**:
A quiet market scan does NOT mean "all clear." Even with zero hot signals, positions in the -2% to -5% range without stop orders represent active risk exposure and require voice alert escalation.

See `references/session-2026-06-24-aave-stop-failure.md` for full details.
See `references/session-2026-06-27-saturday-crypto-mode.md` for the Saturday crypto execution pattern — weekend volume dip, DOT hard stop exit, and weekend cron deployment.

### Confirmed Working: Telegram Voice Delivery via Multipart Form Data

The voice delivery in this session confirmed the working pattern for sending voice messages to Telegram via Bot API using multipart/form-data (not base64 encoding):

```python
import http.client
import os

boundary = '----WebKitFormBoundary' + os.urandom(16).hex()
body = (
    f'--{boundary}\r\n'
    f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
    f'{CHAT_ID}\r\n'
    f'--{boundary}\r\n'
    f'Content-Disposition: form-data; name="voice"; filename="voice.mp3"\r\n'
    f'Content-Type: audio/mpeg\r\n\r\n'
).encode() + voice_data + (
    f'\r\n--{boundary}--\r\n'
).encode()

headers = {
    'Content-Type': f'multipart/form-data; boundary={boundary}',
    'Content-Length': str(len(body))
}

conn = http.client.HTTPSConnection('api.telegram.org')
conn.request('POST', f'/bot{TG_TOKEN}/sendVoice', body=body, headers=headers)
```

## Integration with text_to_speech Tool

The Hermes `text_to_speech` tool returns a local file path:
```
MEDIA:C:\\Users\\germi\\AppData\\Local\\hermes\\audio_cache\\tts_20260623_210457.mp3
```

Extract the file path and read it directly for the multipart upload.

## Combined Alert Pattern (2026-06-23)

When hot signal AND stop protection failure coexist in the same cycle, combine into a single voice message:

```
Crypto stop alert! [Symbol] at negative [X] point [Y] percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected. [HotSymbol] hot signal detected at plus [X] point [Y] percent one hour, score [Z]. Momentum play detected.
```

**Example from session:**
```
Crypto stop alert! AAVEUSD at negative three point six nine percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected. BTW USD hot signal detected at plus eleven point eight six percent one hour, score seventy five. Momentum play detected.
```

This reduces alert fatigue while ensuring both critical pieces of information are delivered.

## Cron Job Pattern
```bash
# Quick check for stop orders on crypto positions
python scripts/verify_stop_protection.py

# Direct API check
curl -s -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open&symbols=$SYMBOL" | jq '.[] | select(.order_class=="oco" or .type=="stop")'
```

If no stop/oco orders exist on a position with -5%+ unrealized loss, this is a **system failure** requiring urgent voice alert.

See `references/session-2026-06-22-stop-violation.md` and `references/session-2026-06-22-cron-cycle-1.md` for DOT/USD case studies where scale-out limits above market provided no downside protection.

See `references/session-2026-06-22-cycle-quiet.md` for a quiet market cycle with no hot signals (text-only delivery).

See `references/session-2026-06-22-stop-monitor-execution.md` for successful stop monitor run with Telegram delivery.

See `references/voice-delivery-templates.md` for voice alert templates and delivery patterns.

Hot signal threshold: **score ≥50** (integrated scoring system in `crypto-momentum-scanner.py`)

### Session 2026-06-23 Cron Scan
See `references/session-2026-06-23-fast-scan-resolution.md` for script resolution pattern when `fast-crypto-scanner.py` is referenced but missing, and the actual scoring formula used.

Scoring breakdown:
- 24h price movement (50 pts max): +20% = 50 pts, +10% = 40 pts, +5% = 30 pts, +3% = 20 pts
- 1h momentum bonus (15 pts max): +5% = 15 pts, +2% = 10 pts
- Volume confirmation (30 pts max): vol/mcap ≥0.3 = 30 pts, ≥0.15 = 20 pts, ≥0.05 = 10 pts

### Session 2026-06-22
**SUI** +3.0% 1h, +3.5% 24h, $0.73, Vol $300M, vol/mcap 0.099
- Triggered full delivery: text + voice alert to Telegram
- Voice text: "Crypto movers alert! SUI moving plus 3.0 percent in one hour, volume $300 million. Momentum detected."

**GRASSUSD** +4.83% 1h, +10.10% 24h, $0.455, Vol $26.3M, vol/mcap 0.095
- 15-min scan detected hot signal
- Meets threshold: ≥3% 1h AND ≥0.05 vol/mcap

### Session 2026-06-23 (15-min Scan - Stop Violation Resolved)
- **No hot signals** (>=3% 1h AND vol/mcap >=0.05) - market in weak momentum state
- **DOT/USD stop violation**: -11.01% P&L, NO stop orders verified via orders endpoint
- Scale-out limit sells at $1.11 and $1.06 were above market ($0.90) — zero downside protection
- **Resolution**: Canceled 2 pending orders via bulk cancel, placed full market sell for 338.09 DOT/USD
- Order filled at ~$0.905 — position closed
- AAVEUSD: -2.71% (watching)
- XRPUSD: -3.60% (watching)

**Note:** Positions in the -2% to -5% range without stop orders represent risk exposure. The stop monitor checks for `pl_pct < -2 and sell_orders_count == 0` pattern to proactively warn before hitting -5% threshold.

### Crypto Stop Monitor (Current)
- Threshold: -8% hard stop (auto-execute), -5% warning
- DOTUSD resolved: -11.01% stopped via emergency market sell (orders canceled, position closed)
- AAVEUSD: -2.84% (⚠️ stop protection warning — no sell orders, in -2% to -5% range)
- UNIUSD: -1.85% (below -2% threshold, watching)
- LINKUSD: +0.27% (healthy)
- SOLUSD: +0.99% (healthy)

**FYI:** Alpaca crypto stop monitor has separate thresholds from equity (-8% vs -3.5%).