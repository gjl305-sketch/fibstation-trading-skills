# xAI Voice Agent Deployment (2026-07-11)

## Architecture

**Working stack**: xAI Chat Completions (grok-4.3) → Edge-TTS (Aria Neural) → FFmpeg (OGG Opus) → Telegram voice delivery

**Agent ID**: `agent_M3cMZQUvsmvs5nm8`
**Phone**: `+16509552539`

## Why Not Realtime WebSocket?

The xAI Realtime WebSocket endpoint (`wss://api.x.ai/v1/realtime`) requires a separate API key with realtime access. The provided key works for chat completions and models endpoints but returns HTTP 400 on WebSocket upgrade. Chat completions + TTS is the working workaround.

## Files Created

| Script | Purpose | Status |
|--------|---------|--------|
| `xai_simple_voice_agent.py` | Lightweight standalone (WORKING) | ✅ Tested |
| `xai_voice_agent.py` | Full-featured with multi-broker stream | 🟡 Ready |
| `pipecat_market_voice_agent.py` | Pipecat framework integration | 🟡 Ready |
| `XAI_VOICE_SYSTEM_PROMPT.md` | System prompt for xAI agent | ✅ Updated for 4-profile arch |
| `xai_cron_jobs.json` | Cron configs for all 4 profiles | ✅ |

## Voice Pipeline

```python
# 1. xAI Chat Completion
chat_url = "https://api.x.ai/v1/chat/completions"
payload = {
    "model": "grok-4.3",
    "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": market_update}],
    "max_tokens": 300, "temperature": 0.7
}
text_response = response["choices"][0]["message"]["content"]

# 2. Edge-TTS (Aria Neural)
subprocess.run(["edge-tts", "--voice", "en-US-AriaNeural", "--text", text_response, "--write-media", mp3_path])

# 3. FFmpeg → OGG Opus (Telegram voice compatible)
subprocess.run(["ffmpeg", "-y", "-i", mp3_path, "-c:a", "libopus", "-b:a", "32k", "-ac", "1", "-ar", "16000", "-application", "voip", ogg_path])

# 4. Telegram sendAudio or sendVoice
```

## Cron Schedule

| Profile | Schedule | Session |
|---------|----------|---------|
| `default`, `hermes-trading`, `moomoo`, `tradier` | `*/5 4-20 * * 1-5` | Equity: 4AM-8PM ET Mon-Fri |
| `default` (crypto) | `*/15 * * * 6,0` | Crypto: 24/7 weekends |

## System Prompt Key Points

- Voice-first: NO markdown, NO bullets, NO formatting
- Concise: Max 3 sentences, under 15 seconds spoken
- Address as "Sir" always
- Every sentence = decision-useful data (symbol, price, %, volume, signal)
- Numbers spoken: "eighty-three fifty-eight" not "83.58"
- Percentages: "point one one percent" not "0.11%"
- Symbols spelled: "C-R-N-X" not "crnx"
- Times: "five forty-seven AM Eastern" not "5:47 ET"

## Test Result

```bash
XAI_API_KEY=xxx python xai_simple_voice_agent.py
# → [xAI] Response: Sir, extended hours at five thirty-eight PM Eastern...
# → [TTS] Saved: ...xai_market_20260711_173806.ogg
# → [SMS] To +16509552539: HERMES-VOICE: Market update...
```

## Next Steps

1. Add `XAI_API_KEY`, `XAI_AGENT_ID`, `PHONE_NUMBER` to each profile's `.env`
2. Create cron jobs from `xai_cron_jobs.json` in each profile
3. Test Telegram voice delivery (sendAudio with OGG file)
4. Optional: Add Twilio credentials for real SMS delivery