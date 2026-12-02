# xAI Realtime API WebSocket 400 Error Analysis

## Problem
The xAI Realtime WebSocket endpoint (`wss://api.x.ai/v1/realtime?agent_id=...`) returns HTTP 400 "Incorrect API key provided" even when using a valid chat completions API key.

## Root Cause
The xAI API key format `xai-xxx` works for REST endpoints (chat completions, models list) but **does not work for the Realtime WebSocket endpoint**. The realtime endpoint requires a different authentication mechanism — likely a dedicated realtime API key or OAuth token issued from the xAI console specifically for realtime access.

## Evidence
| Endpoint | Auth Format | Result |
|----------|-------------|--------|
| `GET /v1/models` | `Bearer xai-xxx` | ✅ 200 OK |
| `POST /v1/chat/completions` | `Bearer xai-xxx` | ✅ 200 OK |
| `wss://api.x.ai/v1/realtime?agent_id=...` | `Bearer xai-xxx` | ❌ HTTP 400 |
| `POST /v1/realtime/sessions` | `Bearer xai-xxx` | ❌ HTTP 400 |

## Current Workaround (Production)
Use **xAI Chat Completions + edge-tts** instead of Realtime WebSocket:

```python
# 1. Get polished text from xAI chat completion
chat_resp = requests.post(
    "https://api.x.ai/v1/chat/completions",
    headers={"Authorization": f"Bearer {XAI_API_KEY}"},
    json={"model": "grok-4.3", "messages": [...], "max_tokens": 300}
)

# 2. Convert to voice via edge-tts
edge_tts --voice en-US-AriaNeural --text "{chat_resp}" --write-media output.mp3
ffmpeg -i output.mp3 -c:a libopus -b:a 24k -ar 16000 -ac 1 -application voip output.ogg
```

## Status
- **Realtime WebSocket**: Blocked (requires separate realtime API access)
- **Chat Completions + TTS**: Fully working, production-deployed
- **Pipecat Integration**: Uses chat completions pathway, not realtime

## Next Steps
When xAI opens realtime API access:
1. Obtain realtime-specific credentials from xAI console
2. Update `xai_voice_agent.py` to use WebSocket pathway
3. Retire edge-tts fallback for lower latency

## Related Files
- `scripts/xai_simple_voice_agent.py` — Working chat+TTS implementation
- `scripts/xai_voice_agent.py` — Full-featured (has realtime code path, currently disabled)
- `scripts/pipecat_market_voice_agent.py` — Pipecat integration (uses chat pathway)