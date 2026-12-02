# xAI Realtime WebSocket vs Chat Completions — Authentication Split

## Pitfall: API Key Works for REST But Not WebSocket

**Symptom**: 
- REST endpoints work: `GET /v1/models` ✅, `POST /v1/chat/completions` ✅
- WebSocket fails: `wss://api.x.ai/v1/realtime?agent_id=...` ❌ HTTP 400 "Incorrect API key provided"

**Root Cause**: xAI uses **different authentication** for Realtime API vs REST API.

| API Type | Auth Method | Key Format |
|----------|-------------|------------|
| REST (chat, models) | `Bearer xai-xxx` | Chat completions key |
| Realtime WebSocket | **Separate mechanism** | Realtime-specific key/token |

The `xai-xxx` key format works for chat completions but **is rejected** by the realtime WebSocket endpoint.

## Current Workaround (Production)

Use **Chat Completions + edge-tts** instead of Realtime WebSocket:

```python
# 1. xAI Chat Completion (works with xai-xxx key)
chat_resp = post("https://api.x.ai/v1/chat/completions",
    headers={"Authorization": f"Bearer {XAI_API_KEY}"},
    json={"model": "grok-4.3", "messages": [...], "max_tokens": 300}
)

# 2. edge-tts for voice synthesis
edge-tts --voice en-US-AriaNeural --text "{chat_resp}" --write-media output.mp3
ffmpeg -i output.mp3 -c:a libopus -b:a 24k -ar 16000 -ac 1 -application voip output.ogg
```

## When Realtime Becomes Available

1. Obtain **realtime-specific credentials** from xAI console (different from chat key)
2. Update `xai_voice_agent.py` to use WebSocket pathway
3. Retire edge-tts fallback for lower latency

## Lesson

**Never assume one API key works across all endpoints**. Always verify each endpoint independently, especially when moving from REST to WebSocket or from sync to realtime APIs.

## Related Files
- `scripts/xai_simple_voice_agent.py` — Working chat+TTS implementation
- `scripts/xai_voice_agent.py` — Has realtime code path (currently disabled)
- `references/xai-realtime-api-quirk.md` — Detailed error analysis