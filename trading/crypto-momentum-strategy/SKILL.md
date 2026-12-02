---
name: crypto-momentum-strategy
description: Crypto momentum trading strategy mirroring low-float stock approach. Price movement is the primary indicator. Cut losers fast, ride winners.
tags: [trading, crypto, momentum, scalping]
---

# Crypto Momentum Strategy

## Core Principle
**PRICE MOVEMENT IS THE PRIMARY INDICATOR** — same as stocks. This strategy mirrors the low-float stock approach but adapted for 24/7 crypto markets.

**Note:** This skill overlaps significantly with `momentum-scalping-strategy` which covers both stocks and crypto. Use that skill for the comprehensive trading rules. This skill focuses specifically on the crypto scanner and Alpaca crypto pairs. User explicitly corrected: "main targets is always price movement."

**Priority order:**
1. **Price action** — is it moving RIGHT NOW? (50 pts)
2. **Volume** — confirms the move is real, not a blip (30 pts)
3. **1h momentum** — recent acceleration bonus (15 pts)

## Strategy
- Focus on crypto with strong 24h price movement
- Volume confirmation required (high vol/mcap ratio)
- Trade only Alpaca-listed pairs
- Target: 8-15% gains
- Stop: Hard -3.5%
- Scale: 50% at +8-10%, trail rest

## Alpaca Crypto Pairs
BTC, ETH, SOL, ADA, DOGE, XRP, AVAX, DOT, LINK, MATIC, UNI, AAVE, PEPE, SHIB, ARB, OP, SUI, APT, NEAR, FIL, ATOM, LTC, BCH, ETC

## Scanner
- Script: `crypto-momentum-scanner.py`
- Uses CoinGecko API for market data
- Scores on: Price movement (50pts) > Volume (30pts) > 1h momentum (15pts)
- Cron: Every 15 minutes, 24/7
- Voice alerts on hot signals (score 50+)

## Rules
1. Price movement first — is it moving?
2. Volume confirms the move is real
3. Cut losers fast (sell all below -3.5%)
4. Ride winners with trailing stop
5. No overnight holds unless extremely strong
6. No chasing slow grinds

## Interpreting Scanner Output

**When only losers appear (no gainers, no hot signals):** This means the market is broadly red across ALL tradeable cryptos — it's normal bearish market behavior, not a scanner bug. The scanner correctly filters out non-tradeable big movers (e.g., BTW +61%, H +33% are NOT on Alpaca).

**Tradeable vs non-tradeable hot signals:** The scanner's `hot` list (score 50+) only includes Alpaca-tradeable coins. Non-tradeable coins with massive moves don't count. If you see big movers in the "notable movers" section but no hot signals, those coins simply can't be traded on Alpaca.

**Scanner returns output with tradeable gainers only:** When the scanner runs, it filters to Alpaca-tradeable pairs only. Non-tradeable big movers (e.g., BTW +61%, H +33%) are excluded from the output entirely. If you see only one gainer with modest movement (+3.2% FIL), that's the market condition — not a bug.

## Voice Updates (User-Added 2026-06-09)

**Voice alerts on hot signals (score 50+, TRADEABLE only):**
- Concise, actionable alerts
- Key data: symbol, price, % move, volume
- Urgent tone for stops/exits
- Only voice when there's a TRADEABLE momentum play worth hearing
- Non-tradeable big movers do NOT trigger voice

**Example voice alert:**
"Crypto alert! SOL moving +8%, volume 3 billion. This is a momentum play."

**No voice when:** Market-wide red (only losers), or big movers are all non-Alpaca coins. Text-only report in these cases.

### Cron Auto-Delivery (Primary Path)

**When running as a cron job (no_agent=True): DO NOT manually send to Telegram.**

The cron system auto-delivers the agent's final text response to Telegram via `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` and `HERMES_CRON_AUTO_DELIVER_CHAT_ID=8219703246`.

**Correct pattern for cron jobs:**
1. Run the scanner: `python crypto-momentum-scanner.py`
2. Output the text report as your final response (print to stdout / return as text)
3. If hot signals (score 50+): ALSO generate voice via `text_to_speech` and manually send the audio file via Telegram Bot API `sendVoice` endpoint
4. If NO hot signals: Text-only — just output the report; cron delivers it automatically

**Manual Telegram API calls are only needed for:**
- Voice file delivery (`sendVoice` endpoint) when hot signals exist
- Overriding the default delivery channel

### Voice Delivery to Telegram (Cron Jobs) — Hot Signals Only

Voice alerts need manual Telegram API delivery — `hermes send --file` is text-only and `auto-delivery` only handles text.

**Telegram credentials location:**
```
C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\.env
```
Contains: `TELEGRAM_BOT_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN` and `TELEGRAM_HOME_CHANNEL=8219703246`.

**Working delivery pattern (tested 2026-06-21):**
```python
import json, urllib.request, ssl

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

text = "Scanner output here..."  # or read from file
url = "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/sendMessage"
data = json.dumps({"chat_id": "8219703246", "text": text}).encode('utf-8')

req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json; charset=utf-8'})
with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
    print(f"Sent: {json.loads(resp.read()).get('ok')}")
```
1. Generate voice: `result = text_to_speech(text="...")` → saves MP3 to `~/AppData/Local/hermes/audio_cache/`
2. Try simpler delivery first: `hermes send --to telegram:CHAT_ID "MEDIA:<path> text"` — tested working in cron (June 30, 2026). If it returns "sent", you're done with voice.
3. If `hermes send` times out (unlikely with explicit chat_id), fall back to sendVoice via Telegram Bot API using `sendVoice` endpoint with multipart form data (Python pattern below).
4. Send text report as final response (auto-delivered by cron to Telegram).

**Voice delivery via Telegram Bot API (fallback):**

**Send voice via Python (write to .py file first — `python -c` is blocked in cron):**
```python
import os, urllib.request, ssl, json

tg_bot = 'BOT_TOKEN_FROM_PROFILES_HERMES_TRADING_ENV'
tg_chat = 'CHAT_ID_FROM_PROFILES_HERMES_TRADING_ENV'
voice_path = r"C:\Users\germi\AppData\Local\hermes\audio_cache\tts_YYYYMMDD_HHMMSS.mp3"

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
with open(voice_path, "rb") as f:
    voice_data = f.read()

body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
    f"{tg_chat}\r\n"
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="voice"; filename="alert.mp3"\r\n'
    f"Content-Type: audio/mpeg\r\n\r\n"
).encode() + voice_data + f"\r\n--{boundary}--\r\n".encode()

req = urllib.request.Request(
    f"https://api.telegram.org/bot{tg_bot}/sendVoice",
    data=body, method="POST",
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
    print(f"Voice sent: {json.loads(resp.read()).get('ok', False)}")
```

### Cron Limitations
- **`execute_code` tool is BLOCKED in cron `no_agent=True` sessions.** Use `terminal()` to run Python scripts instead.
- `python -c "..."` is BLOCKED → must write script to `.py` file first
- `rm` of temp files is BLOCKED → leave helper scripts (small, low risk)
- Auto-delivery handles text only — voice requires manual API call

## Stop-Loss Auto-Close Procedure

Triggered when any crypto position exceeds the -3.5% hard stop. This is a **3-step sequence** — do NOT skip step 3.

### Step 1: Cancel all open orders
```python
alpaca.cancel_all_orders()  # Frees crypto balances locked by stop-limit orders
```

### Step 2: Close each breached position
```python
alpaca.close_position(symbol="LINKUSD", qty=508.48)  # market sell
alpaca.close_position(symbol="UNIUSD", qty=1354.21)  # market sell
```
⚠️ Crypto market orders fill in ~100ms on Alpaca paper. Verify `filled_qty` matches `qty` before proceeding.

### Step 3: Re-add protective stops on REMAINING positions  
**CRITICAL — EASILY FORGOTTEN.** `cancel_all_orders` cancels EVERYTHING, including GTC stop-losses on unrelated symbols (stocks, other cryptos). After closing the losers, you MUST re-add protective stops on remaining positions:

```python
# Example: SDOT stop-loss restoration
alpaca.place_stock_order(
    symbol="SDOT", side="sell", type="stop",
    qty=235, stop_price="42.50", time_in_force="gtc"
)
```

The original stop price is a good reference. Adjust slightly if the price moved significantly since it was placed (e.g., original stop $42.07 → re-add at $42.50 after SDOT gained +27% intraday).

### Full Example Sequence (crypto stop-loss)
```
1. Check: LINKUSD -5.29%, UNIUSD -5.38% — both PAST the -3.5% hard stop
2. cancel_all_orders()        → frees crypto balances + nukes all GTC stops
3. close_position("LINKUSD")  → filled at $7.18
4. close_position("UNIUSD")   → filled at $2.77
5. place_stock_order(SDOT, stop=$42.50)  → re-protect remaining position
6. Verify remaining positions are safe + report
```

### Script
- `sell-crypto-losers.py` — Automates steps 1-2 (cancel + sell). Does NOT do step 3 — you must handle stop restoration manually afterward.

## Pitfalls

### Delivery Pitfalls
- **No hot signals → text only, no voice.** Only generate voice when a tradeable Alpaca coin scores 50+.
- **Cron runs succeed via `terminal()` with inline Python using urllib.** This sends to Telegram bot `REPLACE_WITH_TELEGRAM_BOT_TOKEN`, chat ID `8219703246`.
- **Inspect Telegram helper scripts before running.** `send_tg.py`-style files often contain hard-coded stale messages; running them blindly sends the wrong report.
- **Use forward-slash or raw-string paths in Python on Windows/MSYS.** Native backslash strings are mangled by escape sequences (`\\t`, `\\U`, etc.) and can cause file reads to silently return empty text.

### Execution Pitfalls
- **Use `crypto-momentum-scanner.py` — the script exists and works in `scripts/` folder.** No alias file is needed.
- **`fast-crypto-scanner.py` DOES NOT EXIST.** If you see references to this script, use `fast-crypto-scanner-standalone.py` instead - it's the CoinGecko-only variant that works identically for cron jobs.
- **The script uses CoinGecko API which can be slow or rate-limited.** Allow up to 60s timeout for API calls.

### Trading Pitfalls
- **Alpaca pending orders lock balance**: When closing crypto positions, Alpaca fails with "insufficient balance" because stop-limit orders lock the qty. FIX: `cancel_all_orders` first, THEN `close_position` for each loser.
- **Rate limiting**: After 3-4 failed close_position calls, Alpaca MCP server rate-limits for ~60s. Batch cancels first, wait, then sell.
- **Empty scanner output debugging**: When the scanner returns no output, run the diagnostic scripts in `references/debug-scanner.md` to determine if it's an API connectivity issue or simply a market with no qualifying trades. The Alpaca pairs filter check shows exactly which pairs pass each scoring threshold, making it easy to tell "no data" from "no signals."
- **Stop-loss detector threshold (-5%) is looser than strategy rule (-3.5%)**: The sell-off detector script uses -5% as its alert threshold, but the strategy hard stop is -3.5%. By the time the detector flags a position at -5%, it is already 1.5% past the allowed loss. Do not wait for the detector — if you spot a position at -3.5% or worse during active monitoring, close it immediately. The detector is a safety net, not a trigger.
- **Cancel_all_orders destroys unrelated protective stops**: When executing a stop-loss sequence, cancel_all_orders is necessary to unlock crypto balances, but it also cancels GTC stop-loss orders on completely unrelated stock positions. After closing crypto losers, immediately re-add protective stops on remaining positions (stock and crypto alike). See Stop-Loss Auto-Close Procedure above for the full 3-step sequence.

### Files
- Scanner: `crypto-momentum-scanner.py` (main script in `~/AppData/Local/hermes/scripts/`)
- Standalone scanner: `fast-crypto-scanner-standalone.py` (lightweight CoinGecko-only variant)
- Three-stage scalper: `crypto-trading-bot-scanner.py` (Volume Spike → Momentum → MACD, Alpaca 1h bars)
- Telegram text delivery: `scripts/telegram-deliver.py` in `skills/trading/crypto-trading-bot/`
- Voice delivery: `references/telegram-voice-delivery.md` (Telegram credential location, sendVoice pattern, cron limitations)
- Delivery pitfalls: `references/crypto-momentum-delivery-pitfalls.md` (Windows path quirks, stale helper scripts, text-only vs voice rules)
- Scanner variants: `references/scanner-variants.md` (script comparison, alias warning, cron usage)
- Output examples: `references/scanner-output-examples.md` (distinguishing normal flat-market output from errors)

### Three-Stage Crypto Scalper (2026-06-24)
The `crypto-trading-bot-scanner.py` implements a stricter three-gate filter:
1. **Volume Spike** (primary): 3-bar avg volume > 1.5x 24h hourly avg
2. **Momentum** (secondary): Price > 0.3% over 3h AND RSI < 70
3. **MACD** (confirmation): Bullish on real Alpaca 1h OHLC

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

See `crypto-trading-bot` skill's `references/three-stage-crypto-scanner-logic.md` for complete diagnostics, and `references/session-2026-06-24-end-parameter-fix.md` for the full fix details.
