---
Session: 2026-06-21 Sunday premarket bot execution
Skill: premarket-momentum-alerts
Result: 5 quality setups found (score ≥50)
---

# Sunday Premarket Scan — 2026-06-21 Results

## Scan Execution
- Ran `sunday-premarket-scan.py` successfully
- Alpaca REST endpoints (movers + overnight snapshots) returned live data
- yfinance provided float shares for all candidates

## Quality Setups (Score ≥50)

| Rank | Symbol | Price | Gap | Float | Rel Vol | Spread | Score |
|------|--------|-------|-----|-------|---------|--------|-------|
| 1 | CDT | $1.28 | +80.1% | 2.26M | 1984x | 0.78% | 87 |
| 2 | APWC | $2.10 | +53.3% | 4.32M | 507x | 0.48% | 87 |
| 3 | BFLY | $8.99 | +53.7% | 192.58M | 10.6x | 0.67% | 65 |
| 4 | CAST | $8.58 | +54.6% | 16.28M | 2.9x | 0.82% | 60 |
| 5 | BESS | $5.82 | +80.7% | 3.70M | 0.2x | 18.73% | 50 |

## Delivery Method (Successful)

Used `sendVoice` directly via Telegram Bot API:

```python
import json, urllib.request, ssl

TOKEN = "8667536201:..."  # from .env
CHAT_ID = "8219703246"

boundary = "----FormBoundary7MA4YWxkTrZu0gW"
body = b"--" + boundary.encode() + b"\r\n"
body += f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{CHAT_ID}\r\n'.encode()
body += f'--{boundary}\r\n'.encode()
body += f'Content-Disposition: form-data; name="caption"\r\n\r\nSunday premarket alert! CDT gapping 80 percent, float 2.26 million, volume 1984x. Early mover detected.\r\n'.encode()
body += f'--{boundary}\r\n'.encode()
body += f'Content-Disposition: form-data; name="voice"; filename="sunday_alert.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()
with open(AUDIO_PATH, "rb") as f:
    body += f.read()
body += f"\r\n--{boundary}--\r\n".encode()

req = urllib.request.Request(
    f"https://api.telegram.org/bot{TOKEN}/sendVoice",
    data=body,
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
# Result: msg_id 20447
```

**Note:** `sendVoice` succeeded on 2026-06-21 without `message_thread_id` issues. The skill's recommendation to use `sendAudio` remains the safer default, but `sendVoice` is valid when thread ID is omitted.

## Top Setup Analysis: CDT

- **Float:** 2.26M (low-float bonus: +20 points)
- **Gap:** +80% (momentum bonus: +25 points)
- **Volume:** 1984x (extreme volume surge)
- **Spread:** 0.78% (tight, liquid)
- **Catalyst:** Unverified (no news returned)

CDT is a classic Sunday overnight low-float momentum rocket for Monday premarket.