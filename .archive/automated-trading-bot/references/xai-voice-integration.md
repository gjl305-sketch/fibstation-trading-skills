# xAI Voice Agent Integration with Automated Trading Bot

## Overview
This document describes how the xAI Realtime Voice Agent integrates with the automated trading bot system to deliver market updates across all trading profiles.

## Voice Agent Skill
- **Skill Name**: `xai-voice-market-agent`
- **Purpose**: Full voice pipeline (chat completion + edge-tts) for market updates
- **Schedules**: Every 5 min (equity, 4AM-8PM ET Mon-Fri), 15 min weekends (crypto)

## Scripts Created
| Script | Purpose | Dependencies |
|--------|---------|--------------|
| `scripts/xai_simple_voice_agent.py` | Lightweight standalone cron agent | `edge-tts`, `ffmpeg`, `websockets` |
| `scripts/xai_voice_agent.py` | Full-featured with multi-broker stream | `alpaca-py`, `websockets`, `tradier` |
| `scripts/pipecat_market_voice_agent.py` | Pipecat-ai framework integration | `pipecat-ai[all]`, `deepgram`, `elevenlabs` |
| `scripts/XAI_VOICE_SYSTEM_PROMPT.md` | Complete system prompt for xAI | — |

## Data Sources (Reused from Trading Bot)
1. **Ross Scanner** (`live-ross-scan.py`) — Pre-market gappers (gap≥30%, relvol≥5x, vol≥100K, $0.50-$200)
2. **Multi-Broker Stream** (`multi_broker_stream.py`) — Alpaca DataStream (IEX/SIP), Tradier SSE, Moomoo OpenD L2
3. **Position Monitor** — Alpaca REST (paper + live), Moomoo SIM/Live, crypto positions
4. **FiboStation API** (port 5000) — `/api/hermes/positions`, `/stats`, `/trades`

## Voice Message Format (Voice-Optimized)

### Templates by Session
| Session | Template |
|---------|----------|
| Pre-market | `Pre-market at [TIME] ET. Ross gappers: [SYM1 +XX%, SYM2 +YY%]. [CONTEXT].` |
| Regular | `[TIME] ET. [POSITION ALERT OR SCANNER SIGNAL]. [RISK NOTE].` |
| Extended | `Extended hours at [TIME] ET. [EOD SUMMARY]. [NEXT SESSION PREP].` |
| Weekend/Crypto | `Weekend crypto at [TIME] ET. [CRYPTO POSITIONS]. [SCANNER STATUS].` |
| Alert | `ALERT: [EVENT]. [SYMBOL] [PRICE] [CHANGE]. [ACTION CONTEXT].` |

### Voice Optimization Rules
- **Numbers**: "eighty-three fifty-eight" not "83.58"
- **Percentages**: "point one one percent" not "0.11%"
- **Symbols**: "C-R-N-X" not "crnx"
- **Times**: "five forty-seven AM Eastern" not "5:47 ET"
- **Address**: Always "Sir"
- **Max**: 3 sentences, under 15 seconds spoken

## Profile Schedules
| Profile | Cron Schedule | Session |
|---------|---------------|---------|
| `default` | `*/5 4-20 * * 1-5` | Equity: 4AM-8PM ET Mon-Fri |
| `hermes-trading` | `*/5 4-20 * * 1-5` | Equity: 4AM-8PM ET Mon-Fri |
| `moomoo` | `*/5 4-20 * * 1-5` | Equity: 4AM-8PM ET Mon-Fri |
| `cloudforge` | `*/5 4-20 * * 1-5` | Equity: 4AM-8PM ET Mon-Fri |
| `alpaca-crypto` | `*/15 * * * 6,0` | Crypto: 24/7 weekends |

Saved to `scripts/xai_cron_jobs.json`

## Configuration (per profile `.env`)
```bash
XAI_API_KEY=REPLACE_WITH_XAI_API_KEY
XAI_AGENT_ID=agent_M3cMZQUvsmvs5nm8
PHONE_NUMBER=+16509552539
TG_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
TG_CHAT_ID=8219703246
```

## xAI API Patterns

### Chat Completions (WORKING - Use This)
```python
import urllib.request, json

headers = {"Authorization": f"Bearer {XAI_API_KEY}", "Content-Type": "application/json"}
data = json.dumps({"model": "grok-4.3", "messages": [...], "max_tokens": 10}).encode()
req = urllib.request.Request("https://api.x.ai/v1/chat/completions", data=data, headers=headers)
```
**Models**: grok-4.3, grok-4.2, grok-3, grok-2

### Realtime WebSocket (BLOCKED)
```python
# DOES NOT WORK with current API key format
url = f"wss://api.x.ai/v1/realtime?agent_id={AGENT_ID}"
headers = {"Authorization": f"Bearer {XAI_API_KEY}"}
# Returns HTTP 400 "Incorrect API key provided"
```
**Root Cause**: The API key format `xai-xxx` works for REST but realtime WebSocket requires separate authentication (likely dedicated realtime key from xAI console).

**Workaround**: Use chat completions + edge-tts for voice. Full duplex realtime not available yet.

## Voice Synthesis Pipeline

### edge-tts (Primary)
```bash
edge-tts --voice en-US-AriaNeural --text "Market update..." --write-media output.mp3
ffmpeg -y -i output.mp3 -c:a libopus -b:a 24k -ar 16000 -ac 1 -application voip output.ogg
```
- Voices: `en-US-AriaNeural`, `en-US-GuyNeural`, `en-GB-SoniaNeural`
- Output: OGG Opus 16kHz mono (Telegram voice compatible)

### Telegram Voice Delivery (Multipart Form-Data)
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
**Critical**: Use `audio/ogg` with OGG Opus, NOT `audio/mp3`. Telegram voice bubbles require OGG Opus.

## Trading Integration Patterns

### Position State Embedding
System prompt includes live positions (updated at session start):
```
- CRNX: SHORT 1K @ $83.49 → $83.58 (-0.11%, -$95)
- TRAX: SHORT 168 @ $36.70 → $36.24 (+1.26%, +$77)
- SOLUSD: LONG 27.99 @ $77.77 (+195%, +$4,468)
```

### Alert Escalation Logic
| Condition | Voice | Text |
|-----------|-------|------|
| Ross gappers found | ✅ | ✅ |
| Position -5%+, no stop | ✅ | ✅ |
| Position -2% to -5%, no stop | ✅ | ✅ |
| Hot crypto signal (score≥50) | ✅ | ✅ |
| Quiet market, all healthy | ❌ | ✅ |
| Profits evaporating, no trail | ❌ | ✅ |

## Cron Deployment

### Windows Task Scheduler (24/7 Persistence)
```powershell
Register-ScheduledTask -TaskName "Hermes_xAI_Voice" `
  -Action (New-ScheduledTaskAction -Execute "python.exe" -Argument "C:\Users\germi\AppData\Local\hermes\scripts\xai_simple_voice_agent.py") `
  -Trigger (New-ScheduledTaskTrigger -AtStartup -RandomDelay 00:02:00) `
  -Settings (New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable)
```

## Hardcoded Symbols Removal (This Session)
Fixed in 3 scripts:
| Script | Before | After |
|--------|--------|-------|
| `multi_broker_stream.py` | Tradier fallback `"SPY,AAPL,QQQ"` | `""` (dynamic only) |
| `live-data-feed.py` | `DEFAULT_SYMBOLS = ["QQQ","SPY",...]` | `DEFAULT_SYMBOLS = []` |
| `insider_pulse_engine.py` | 12-symbol hardcoded list | `get_dynamic_universe()` |

## Pitfalls & Fixes

| Pitfall | Fix |
|---------|-----|
| xAI Realtime WS 400 | Use chat completions + edge-tts |
| Cron `execute_code` blocked | Standalone `.py` via `terminal` |
| Telegram MP3 = document | Convert to OGG Opus 16kHz mono |
| Alpaca crypto bars missing `end` | Always pass `end=datetime.now(timezone.utc)` |
| Hardcoded symbols | All dynamic via scanners |

## Dependencies
- `websockets` (15.0.1+)
- `edge-tts` + `ffmpeg` (system)
- `pipecat-ai[all]` (1.5.0+) — native deps building
- `speech-to-speech` (0.2.10+) — `transformers`, `torch`, `torchaudio`

## References
- `XAI_VOICE_SYSTEM_PROMPT.md` — Full system prompt
- `scripts/xai_cron_jobs.json` — Cron configs
- `references/cron-scripting-patterns.md` — Cron deployment patterns
- `references/broker-sdk-install-and-verify.md` — SDK verification
- `references/crypto-stop-thresholds.md` — Crypto stop rules (-8% hard, -5% warning)