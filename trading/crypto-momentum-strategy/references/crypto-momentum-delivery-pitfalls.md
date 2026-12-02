# Crypto Momentum Delivery Pitfalls

Session-tested fixes for delivering `crypto-momentum-scanner.py` results to Telegram, especially under cron / `no_agent=True`.

## 0. Cron Auto-Delivery is the Primary Path (NEW — 2026-06-23)

**When running as a cron job (`no_agent=True`): DO NOT manually send text to Telegram.**

The cron system auto-delivers the agent's final text response to Telegram via:
- `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram`
- `HERMES_CRON_AUTO_DELIVER_CHAT_ID=8219703246`

**Correct pattern for cron jobs:**
1. Run the scanner: `python crypto-momentum-scanner.py`
2. Output the text report as your final response (print to stdout / return as text)
3. If hot signals (score 50+): ALSO generate voice via `text_to_speech` and manually send the audio file via Telegram Bot API `sendVoice` endpoint
4. If NO hot signals: Text-only — just output the report; cron delivers it automatically

**Manual Telegram API calls are only needed for:**
- Voice file delivery (`sendVoice` endpoint) when hot signals exist
- Overriding the default delivery channel

---

## 1. Always Inspect Telegram Helper Scripts Before Running

Scripts like `send_tg.py` in the scripts directory are often **session-specific scratch files** with hard-coded placeholder messages. Running them blindly can deliver the wrong report.

**What happened:** `send_tg.py` contained a stale `CRYPTO STOP MONITOR` message. Executing it sent that wrong text to Telegram before the real scanner output went out.

**Fix / habit:**
- Read the file first (`read_file` or `cat`) before executing any `send_*.py` helper.
- Prefer generating a fresh sender script in a tmp dir for each run, or use the Telegram Bot API directly from an inline Python file.
- When auto-delivery is active, do not manually send text at all — just print the report to stdout (see `cron-scripting-patterns` skill).

## 2. No Hot Signals → Text Only, No Voice

The scanner only produces "hot signals" when a tradeable Alpaca coin scores 50+ (currently requires ~20% 24h change plus volume confirmation). When the hot list is empty:

- Send the text report to Telegram.
- Do **not** generate a voice summary.
- The text report still contains gainers/losers and risk notes; it is the deliverable.

## 3. Windows/MSYS Path Quirk When Reading Scan Output

When a Python script reads a file written by a prior `terminal()` step on Windows MSYS, using a native backslash path inside a normal string can be silently mangled by Python escape handling.

**Failing pattern:**
```python
path = "C:\\Users\\germi\\AppData\\Local\\hermes\\tmp\\crypto_scan_output.txt"
# "\t" becomes tab, "\U" starts a unicode escape, file read returns empty or errors
```

**Working patterns:**
```python
# Forward slashes (MSYS-safe and Python-safe)
path = "C:/Users/germi/AppData/Local/hermes/tmp/crypto_scan_output.txt"

# Raw string
path = r"C:\\Users\\germi\\AppData\\Local\\hermes\\tmp\\crypto_scan_output.txt"

# os.path.expanduser
import os
path = os.path.expanduser("~/AppData/Local/hermes/tmp/crypto_scan_output.txt")
```

## 4. Telegram Text Send via urllib — Encoding & Truncation (Legacy Manual Pattern)

**DEPRECATED for cron jobs** — Use cron auto-delivery instead (output text as final response).

Use `json.dumps(..., ensure_ascii=False).encode('utf-8')` and set `Content-Type: application/json; charset=utf-8`. Telegram rejects empty or over-long messages (limit 4096 chars).

```python
import json, urllib.request

token = "BOT_TOKEN"
chat_id = "CHAT_ID"

with open("C:/Users/germi/AppData/Local/hermes/tmp/crypto_scan_output.txt", "r", encoding="utf-8") as f:
    text = f.read()

if len(text) > 4000:
    text = text[:3990] + "\n..."

data = json.dumps({"chat_id": chat_id, "text": text}, ensure_ascii=False).encode("utf-8")
req = urllib.request.Request(
    f"https://api.telegram.org/bot{token}/sendMessage",
    data=data,
    headers={"Content-Type": "application/json; charset=utf-8"}
)
with urllib.request.urlopen(req, timeout=30) as resp:
    print(resp.read().decode())
```

**Note:** This pattern is for non-cron contexts only. In cron (`no_agent=True`), just print the report and let auto-delivery handle it.

## 5. Voice Delivery Pattern (Hot Signals Only)

If hot signals exist, generate voice with `text_to_speech` and send via `sendVoice`. Text is already auto-delivered by cron, so only the audio file needs manual Telegram API delivery.

Concise voice template:
> "Crypto alert! [Symbol] moving [X]%, volume [Y]. This is a momentum play."

See `SKILL.md` Voice Updates section for the full `sendVoice` multipart example.

## 6. Checklist Before Calling a Helper Script

1. Read the helper script — is the message hard-coded and stale?
2. Does the scan output file exist and have content?
3. Are there hot signals? If yes → generate voice; if no → text only.
4. Use MSYS-safe forward-slash paths in Python.
5. Verify Telegram response `ok: true`.