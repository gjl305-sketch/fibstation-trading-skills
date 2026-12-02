# Premarket Scan Workflow (When `premarket-alert.py` is Missing)

**Date:** 2026-07-06 | **Time:** 07:27 AM ET | **Result:** 1 quality setup (CLRO) found and delivered

## Context

The `premarket-alert.py` script no longer exists on this system (confirmed missing from all 3 previously-documented paths). This reference documents the replacement pipeline that was used successfully.

## Full Pipeline (Working)

### Step 1: TV Scanner for Candidates

```bash
python "C:/Users/germi/AppData/Local/hermes/scripts/cron-tv-scan.py"
```

Returns up to 30 candidates sorted by % change descending. Columns: `name`, `close`, `change`, `change_abs`, `volume`, `market_cap_basic`, `description`, `volume_20d_avg`, `relative_volume_10d_calc`.

**Output (2026-07-06):** 30 candidates including CLRO (+101.2%), CWD (+90.6%), DSY (+55.2%), SURG (+38.1%), PPCB (+22.9%), USDE (+33.7%), SLBT (+34.6%).

### Step 2: Alpaca MCP Data Enrichment

```python
# Get live premarket OHLCV for top candidates (one call):
get_stock_bars(symbols="CLRO,CWD,DSY,SURG,PPCB,SLBT,USDE",
               timeframe="5Min",
               start="2026-07-06T04:00:00Z")

# Get Friday close reference:
get_stock_snapshot(symbols="CLRO,CWD,DSY,SURG,PPCB,SLBT,USDE")

# Get news/catalyst:
get_news(symbols="CLRO,CWD,DSY,SURG,PPCB", sort="desc", limit=3)
```

**What each provides:**
- `get_stock_bars` — 5-min OHLCV from 4 AM ET onward. First bar open = premarket session open. Bar sum = premarket vol. Latest bar close = current price. Range (H-L) = volatility gauge. Returns ONLY symbols with active overnight trading (silently omits inactive).
- `get_stock_snapshot` — Friday's `dailyBar.c` (close) and `prevDailyBar.c` for change computation. These are STALE during premarket — use for reference only.
- `get_news` — Live during weekday premarket as early as ~6:15 AM ET. Fresh Benzinga articles with timestamps.

### Step 2a: Float Calculation (No yfinance)

When `yfinance` is not available (no pip in hermes venv), compute float from mcap:

```python
# float = mcap / price
float_shares = mcap / price
```

Where `mcap` comes from TV scanner's `market_cap_basic` column and `price` from `close` column.

### Step 3: Quality Scoring

Use the standard scoring table from the main skill (volume ratio, price change, catalyst, R/R, range tightness). Score 0-100. During premarket (7-8 AM ET), threshold is ≥ 50 for alert-worthy.

**2026-07-06 Example — CLRO scored 85/100:**
- Volume: 300K+ premarket from `get_stock_bars` (36 bars from 4 AM-7:15 AM ET)
- Change: +7.6% from Fri close $6.56 to overnight $7.06
- Float: ~2.6M ($17M mcap / $6.56)
- Catalyst: Circuit breaker Thursday (+116%), continuation Friday (+99%)
- R/R: 2:1 ($7.06 entry, $6.71 stop, $7.77 target)

### Step 4: Delivery (Python urllib, Cron-Safe)

Write a temp Python script via `write_file`, execute with `terminal()`, then clean up.

**Pattern (tested 2026-07-06, both returned True):**

```python
import json, urllib.request, os, ssl

BOT = "REPLACE_WITH_TELEGRAM_BOT_TOKEN"  # @GermL_Bot
CHAT = "8219703246"
AUDIO = "C:\\Users\\germi\\AppData\\Local\\hermes\\audio_cache\\premarket_alert_0706.mp3"

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

# Step 1: sendMessage (JSON)
payload = json.dumps({"chat_id": CHAT, "text": alert_text}).encode()
req = urllib.request.Request(
    f"https://api.telegram.org/bot{BOT}/sendMessage",
    data=payload, method="POST",
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=20, context=ssl_ctx) as resp:
    r = json.loads(resp.read())
    assert r.get("ok") is True

# Step 2: sendVoice (multipart/form-data)
boundary = "----FormBoundary7MA4YWxkTrZu0gW"
body = bytearray()
body += f"--{boundary}\r\n".encode()
body += b'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
body += f"{CHAT}\r\n".encode()
body += f"--{boundary}\r\n".encode()
body += b'Content-Disposition: form-data; name="voice"; filename="alert.ogg"\r\n'
body += b"Content-Type: audio/ogg\r\n\r\n"
with open(AUDIO, "rb") as f:
    body += f.read()
body += b"\r\n"
body += f"--{boundary}--\r\n".encode()

req2 = urllib.request.Request(
    f"https://api.telegram.org/bot{BOT}/sendVoice",
    data=bytes(body), method="POST",
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
)
with urllib.request.urlopen(req2, timeout=30, context=ssl_ctx) as resp2:
    r2 = json.loads(resp2.read())
    assert r2.get("ok") is True
```

**Note on `text_to_speech` output_path:** Use `C:/Users/...` (forward slashes) to avoid the MSYS path translation bug where `/c/Users/...` becomes `C:\c\Users\...`.

**Note on `hermes send`:** Timed out at 60s (gateway lock contention). Direct Bot API via Python urllib is the reliable cron fallback.
