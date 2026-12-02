# xAI Voice Agent Cron Deployment (Windows/MSYS)

## Schedule Design

| Profile | Cron | Session | Timezone |
|---------|------|---------|----------|
| `default`, `hermes-trading`, `moomoo`, `cloudforge` | `*/5 4-20 * * 1-5` | Equity: Pre-market (4AM) → Extended (8PM) | ET |
| `alpaca-crypto` | `*/15 * * * 6,0` | Crypto: 24/7 weekends | ET |

**Note**: Cron schedules are in **Eastern Time** (user is CT). Adjust if scheduler runs in local time.

## Deployment Methods

### Method 1: Hermes Cron Job (Preferred)
```bash
# Create in each profile
hermes cron create \
  --name "xai-voice-market-update" \
  --schedule "*/5 4-20 * * 1-5" \
  --prompt "Run xAI voice market update" \
  --script "xai_simple_voice_agent.py" \
  --workdir "C:/Users/germi/AppData/Local/hermes/scripts" \
  --no-agent \
  --deliver "origin"
```

### Method 2: Windows Task Scheduler (24/7 Persistence)
```powershell
Register-ScheduledTask -TaskName "Hermes_xAI_Voice_Default" `
  -Action (New-ScheduledTaskAction -Execute "python.exe" -Argument "C:\Users\germi\AppData\Local\hermes\scripts\xai_simple_voice_agent.py") `
  -Trigger (New-ScheduledTaskTrigger -AtLogOn -User "germi" -Delay "PT2M") `
  -Settings (New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 0) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1))
```

**Critical**: Use `-AtLogOn` (NOT `-AtStartup`) so process has user environment. `-AtStartup` runs in Session 0 (no display/env).

## Environment Variables (Per Profile `.env`)

```bash
# xAI
XAI_API_KEY=REPLACE_WITH_XAI_API_KEY
XAI_AGENT_ID=agent_M3cMZQUvsmvs5nm8

# Telegram
TG_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
TG_CHAT_ID=8219703246

# SMS (optional)
PHONE_NUMBER=+16509552539
TWILIO_ACCOUNT_SID=xxx
TWILIO_AUTH_TOKEN=xxx
TWILIO_FROM_NUMBER=xxx
```

## Script Requirements for Cron Mode

### Must Use Stdlib Only
Cron jobs with `no_agent: true` **cannot** use `execute_code` (blocked: `RuntimeBlocked`). Script must:
- Use only Python stdlib (`urllib`, `json`, `subprocess`, `asyncio`)
- No external pip dependencies at runtime
- Import local modules from same directory

### Example: `xai_simple_voice_agent.py`
```python
#!/usr/bin/env python3
import os, sys, json, asyncio, subprocess, urllib.request, base64, ssl
from datetime import datetime, timezone, timedelta
# ... only stdlib imports
```

### Path Resolution (MSYS vs Windows)
```python
# CORRECT: Use Windows paths in Python on MSYS
HERMES_HOME = r"C:\Users\germi\AppData\Local\hermes"
SCRIPT_DIR = os.path.join(HERMES_HOME, "scripts")

# WRONG: MSYS paths fail in Python
# HERMES_HOME = "/c/Users/germi/AppData/Local/hermes"  # FileNotFoundError
```

### Audio Output Path
```python
AUDIO_DIR = os.path.join(HERMES_HOME, "audio_cache")
os.makedirs(AUDIO_DIR, exist_ok=True)
output_path = os.path.join(AUDIO_DIR, f"xai_market_{datetime.now().strftime('%Y%m%d_%H%M%S')}.ogg")
```

## Voice Delivery Pattern

### Telegram sendVoice (Multipart)
```python
import http.client, os

boundary = '----WebKitFormBoundary' + os.urandom(16).hex()
body = (f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{CHAT_ID}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="voice"; filename="voice.ogg"\r\n'
        f'Content-Type: audio/ogg\r\n\r\n').encode() + voice_data + f'\r\n--{boundary}--\r\n'.encode()

conn = http.client.HTTPSConnection('api.telegram.org')
conn.request('POST', f'/bot{TG_TOKEN}/sendVoice', body=body,
             headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
```

**Critical**: Use `audio/ogg` with OGG Opus 16kHz mono. MP3 = document attachment.

### SMS (Email-to-SMS Gateway)
```python
# Free: carrier gateways
carriers = {
    "att": "@txt.att.net",
    "tmobile": "@tmomail.net",
    "verizon": "@vtext.com",
    "sprint": "@messaging.sprintpcs.com",
}
# sendmail via local MTA or SMTP
```

## Common Pitfalls

| Pitfall | Fix |
|---------|-----|
| Cron runs but no output | Script crashed silently — add `try/except` with logging to file |
| `execute_code` blocked | Use `terminal(background=true)` or standalone script |
| Python path not found | Use full path: `C:\Users\germi\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe` |
| MSYS paths in Python | Use raw Windows paths: `r"C:\path\to\file"` |
| Telegram MP3 = document | Convert to OGG Opus 16kHz mono via ffmpeg |
| Cron runs in wrong TZ | Scheduler uses ET; adjust schedule if local is CT |

## Verification Checklist

- [ ] Script runs standalone: `python scripts/xai_simple_voice_agent.py`
- [ ] Audio file created in `audio_cache/`
- [ ] Telegram voice bubble received (not document)
- [ ] Cron job `last_status: "ok"` in `cronjob list`
- [ ] Delivery appears in Telegram chat
- [ ] All 5 profiles have cron job with correct schedule
- [ ] Environment variables set in each profile's `.env`

## Related References
- `references/telegram-voice-delivery-pattern.md` — Multipart delivery details
- `references/windows-python-msys-paths.md` — Path resolution
- `references/windows-boot-persistence.md` — Task Scheduler setup
- `references/no-agent-credentials.md` — Cron credential handling