---
name: xai-voice-agent
description: xAI Realtime API and chat completions integration for market voice alerts. Covers WebSocket connection patterns, system prompt engineering for trading, edge-tts voice synthesis, Telegram voice delivery, and cron job deployment across all trading profiles.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [xai, voice, realtime-api, trading-alerts, telegram, edge-tts, cron]
---

# xAI Voice Agent Integration

Integrates xAI models (Grok) with voice synthesis for market alerts across all Hermes trading profiles. Uses xAI chat completions for text generation + edge-tts for voice synthesis (since xAI Realtime WebSocket requires different authentication).

## Architecture Overview

```
Cron Trigger (every 5 min market hours)
    │
    ▼
xai_simple_voice_agent.py (stdlib only, no execute_code)
    │
    ├── live-ross-scan.py → Ross gappers (gap≥30%, relvol≥5x)
    ├── Multi-broker position check (Alpaca/Tradier/Moomoo)
    └── Format voice message (voice-optimized)
            │
            ▼
    xAI Chat Completions (grok-4.3) → Polish/expand message
            │
            ▼
    edge-tts (en-US-AriaNeural) → OGG Opus audio
            │
            ▼
    Save to audio_cache/ + Telegram sendVoice (multipart)
            │
            ▼
    Optional: SMS to +16509552539
```

## Key Components

### 1. xAI System Prompt (`scripts/XAI_VOICE_SYSTEM_PROMPT.md`)

Comprehensive system prompt covering:
- **Identity**: HERMES-VOICE, market intelligence for Germi
- **Trading Rules**: Ross Cameron scalping (gap≥30%, relvol≥5x, hard stop -3.5%, trail 3%)
- **Current Positions**: Embedded (CRNX, TRAX, FBRX shorts; SOL/AAVE crypto longs)
- **Voice Optimization**: Spoken numbers ("eighty-three fifty-eight"), spelled tickers ("C-R-N-X"), "Sir" address
- **Session Templates**: Pre-market, Regular, Extended, Weekend, Alert
- **Error Handling**: Moomoo L2 down, Alpaca lag, Scanner timeout, No Ross plays

### 2. Voice Message Format

**Pre-market**: `"Pre-market at [TIME] ET. Ross gappers: [SYM1 +XX%, SYM2 +YY%]. [CONTEXT]."`
**Regular**: `"[TIME] ET. [POSITION ALERT]. [RISK NOTE]."`
**Extended**: `"Extended hours at [TIME] ET. [EOD SUMMARY]. [NEXT SESSION PREP]."`
**Alert**: `"ALERT: [EVENT]. [SYMBOL] [PRICE] [CHANGE]. [ACTION CONTEXT]."`

**Voice Optimization Rules**:
- Numbers: "eighty-three fifty-eight" not "83.58"
- Percentages: "point one one percent" not "0.11%"
- Symbols: "C-R-N-X" not "crnx"
- Times: "five forty-seven AM Eastern" not "5:47 ET"

### 3. Scripts Created

| Script | Purpose | Dependencies |
|--------|---------|--------------|
| `xai_simple_voice_agent.py` | Standalone cron job (stdlib + websockets + edge-tts) | `edge-tts`, `ffmpeg` |
| `xai_voice_agent.py` | Full-featured with multi-broker stream | `websockets`, `alpaca-py`, `tradier` |
| `pipecat_market_voice_agent.py` | Pipecat framework integration | `pipecat-ai[all]`, `deepgram`, `elevenlabs` |
| `XAI_VOICE_SYSTEM_PROMPT.md` | Complete system prompt for xAI | — |

### 4. Cron Job Configuration (All 4 Profiles)

```json
{
  "default": "*/5 4-20 * * 1-5",      // Equity: 4AM-8PM ET Mon-Fri
  "hermes-trading": "*/5 4-20 * * 1-5",  // Alpaca equity + crypto
  "moomoo": "*/5 4-20 * * 1-5",         // Moomoo L2 + Alpaca exec
  "tradier": "*/5 4-20 * * 1-5"         // Tradier brokerage
}
```

**Crypto weekends**: `*/15 * * * 6,0` (every 15 min Sat-Sun) on `default` profile only

Saved to `scripts/xai_cron_jobs.json`

## xAI API Patterns

### Chat Completions (WORKING)
```python
import urllib.request, json

headers = {"Authorization": f"Bearer {XAI_API_KEY}", "Content-Type": "application/json"}
data = json.dumps({"model": "grok-4.3", "messages": [...], "max_tokens": 10}).encode()
req = urllib.request.Request("https://api.x.ai/v1/chat/completions", data=data, headers=headers)
```

**Models Available**: grok-4.3, grok-4.2, grok-3, grok-2, etc.

### Realtime WebSocket (BLOCKED)
```python
# THIS DOES NOT WORK with current API key format
url = f"wss://api.x.ai/v1/realtime?agent_id={AGENT_ID}"
headers = {"Authorization": f"Bearer {XAI_API_KEY}"}
async with websockets.connect(url, additional_headers=headers, ssl=ssl_context) as ws:
    # Returns HTTP 400 "Incorrect API key provided"
```

**Root Cause**: The API key format `xai-xxx` works for REST endpoints but realtime WebSocket requires different authentication (likely a dedicated realtime key from xAI console).

**Workaround**: Use chat completions + edge-tts for voice. Full duplex realtime not available yet.

## Voice Synthesis Pipeline

### edge-tts (Primary)
```bash
edge-tts --voice en-US-AriaNeural --text "Market update..." --write-media output.mp3
ffmpeg -y -i output.mp3 -c:a libopus -b:a 24k -ar 16000 -ac 1 -application voip output.ogg
```
- Voices: `en-US-AriaNeural`, `en-US-GuyNeural`, `en-GB-SoniaNeural`
- Output: OGG Opus 16kHz mono (Telegram voice compatible)

### Telegram Voice Delivery (Multipart)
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

### Market Data Sources (Priority Order)
1. **Ross Scanner** (`live-ross-scan.py`) — TradingView premarket_change, gap≥30%, relvol≥5x
2. **Multi-Broker Stream** (`multi_broker_stream.py`) — Alpaca SIP/IEX, Tradier SSE, Moomoo L2
3. **Position Monitor** — Alpaca paper/live, Moomoo SIM/Live, crypto positions
4. **FiboStation API** (port 5000) — `/api/hermes/positions`, `/stats`, `/trades`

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

### Environment Variables (per profile `.env`)
```bash
XAI_API_KEY=REPLACE_WITH_XAI_API_KEY
XAI_AGENT_ID=agent_M3cMZQUvsmvs5nm8
PHONE_NUMBER=+16509552539
TG_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
TG_CHAT_ID=8219703246
```

## Pitfalls & Fixes

### Pitfall: xAI Realtime WebSocket 400 Error
**Symptom**: `server rejected WebSocket connection: HTTP 400` with valid chat-completions key
**Cause**: Realtime endpoint requires separate authentication (realtime-specific key or OAuth)
**Fix**: Use chat completions + edge-tts instead

### Pitfall: Cron Scripts Blocked from `execute_code`
**Symptom**: `RuntimeBlocked` when cron tries to use `execute_code`
**Fix**: Write standalone `.py` scripts, run via `terminal` with `python3 script.py`

### Pitfall: Hardcoded Symbols in Trading Scripts
**Fixed in this session**: Removed `DEFAULT_SYMBOLS = ["QQQ", "SPY", "AAPL"...]` from:
- `multi_broker_stream.py` — Tradier fallback `"SPY,AAPL,QQQ"` → `""`
- `live-data-feed.py` — `DEFAULT_SYMBOLS = []` (dynamic only)
- `insider_pulse_engine.py` — 12-symbol hardcoded list → `get_dynamic_universe()`

### Pitfall: Telegram Voice Format
**Symptom**: MP3 sent as document, not voice bubble
**Fix**: Convert to OGG Opus 16kHz mono, use `audio/ogg` Content-Type

### Pitfall: Missing `end` Parameter in Alpaca Crypto Bars
**Symptom**: Scanner analyzes 3-day-old weekend data on Monday
**Fix**: Always pass `end=datetime.now(timezone.utc)` with `start` parameter

## Verification Commands

```bash
# Test xAI chat completions
XAI_API_KEY=xxx python -c "
import urllib.request, json
req = urllib.request.Request('https://api.x.ai/v1/chat/completions',
    data=json.dumps({'model':'grok-4.3','messages':[{'role':'user','content':'test'}],'max_tokens':5}).encode(),
    headers={'Authorization':'Bearer xxx','Content-Type':'application/json'})
print(urllib.request.urlopen(req).read())
"

# Test edge-tts
edge-tts --voice en-US-AriaNeural --text "Test" --write-media test.mp3 && ffmpeg -y -i test.mp3 -c:a libopus -b:a 24k -ar 16000 -ac 1 test.ogg

# Test Telegram voice delivery
python scripts/telegram_send.py --voice test.ogg --chat-id 8219703246

# Run voice agent standalone
XAI_API_KEY=xxx python scripts/xai_simple_voice_agent.py
```

## References

- `references/xai-realtime-api-quirk.md` — WebSocket 400 error analysis
- `references/edge-tts-telegram-voice.md` — OGG Opus conversion + multipart delivery
- `references/voice-prompt-engineering.md` — System prompt design for trading voice
- `references/cron-deployment-windows.md` — Task Scheduler persistence
- `references/xai-chat-vs-realtime.md` — When to use each endpoint

## Related Skills

- `automated-trading-bot` — Equity bot architecture (Ross scanner, cron patterns)
- `crypto-trading-bot` — Crypto bot (CoinGecko, Alpaca crypto, stop monitor)
- `momentum-scalping-strategy` — Ross Cameron rules (gap, relvol, stops, scaling)
- `self-improving-agent` — Proactive verification, pitfall capture
- `honcho` / `ruflo` — Cross-session memory, AgentDB, neural patterns