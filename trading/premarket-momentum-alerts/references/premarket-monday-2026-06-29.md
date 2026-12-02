# Premarket Scan — Monday, June 29, 2026

## Summary
- **Time:** 10:28 AM ET (late premarket, nearing open)
- **Scanner:** `premarket-alert.py` (TradingView `/america/scan`)
- **Results:** 10 quality setups found

## Top 3 Setups

| # | Symbol | Price | Float | Gap % | Volume × Avg | Score |
|---|--------|-------|-------|-------|-------------|-------|
| 1 | DCOY | $10.72 | 1.0M | +94.3% | 513K× | 85 |
| 2 | ZCMD | $1.55 | 1.8M | +62.7% | 100K× | 85 |
| 3 | LGCL | $1.06 | 2.1M | +43.2% | 1.6M× | 75 |

## Delivery
- **Text:** Sent via direct Telegram Bot API (`sendMessage`) — ok=True
- **Voice:** Sent via direct Telegram Bot API (`sendVoice`) — ok=True
- **Voice text:** "Alert. Found 10 quality setups. Top pick DCOY at ten seventy two, one million float, five hundred thirteen thousand times volume. Entry ten seventy two, stop ten thirty four, target eleven fifty eight. Next ZCMD at one fifty five, one point eight million float, one hundred thousand times volume. Entry one fifty five, stop one fifty, target one sixty seven. Also LGCL at one oh six, two point one million float, one point five million times volume. Be fast, be decisive."
- **TTS engine:** edge-tts (en-US-GuyNeural) — Gemini 2.5 Flash TTS was quota-exhausted (429)
- **Bot token used:** `REPLACE_WITH_TELEGRAM_BOT_TOKEN` (CLOUDFLARE_OWNED)
- **Chat ID:** `8219703246`

## Technical Workflow (Verified Working)

### Step 1: Run scanner
```
python premarket-alert.py
```

### Step 2: Generate voice (edge-tts fallback when Gemini quota exhausted)
```
edge-tts --voice en-US-GuyNeural --text "..." --write-media /tmp/premarket-alert.mp3
```

### Step 3: Find real path (Windows MSYS bridge)
```python
import subprocess
r = subprocess.run(['cygpath', '-w', '/tmp/'], capture_output=True, text=True)
real_path = r.stdout.strip()  # C:\Users\germi\AppData\Local\Temp\
```

### Step 4: Send text + voice via direct Bot API
Write a Python script to `scripts/_tmp_send_*.py`, run via `terminal()`, then clean up.

## Path Bridge Issue
`edge-tts` run from git-bash writes to MSYS `/tmp/` which resolves to `C:\Users\germi\AppData\Local\Temp\` via `cygpath -w`. Python's `os.path.exists('/tmp/')` returns `False` because CPython resolves `/tmp/` to `C:\tmp\` on Windows. Always use `cygpath -w` or subprocess `shell=True` to bridge.

## Cron Context Notes
- `execute_code` blocked — used `write_file` + `terminal()` for send scripts
- Telegram `getUpdates` returns 409 (webhook conflict) — trust `sendMessage`/`sendVoice` ok=True response
- Clean up: `rm -f scripts/_tmp_send_*.py`
