# News Triage Pipeline — Local LLM Classification + Agent Routing

Routes raw scanner output through a local LLM for classification per trading agent, reducing noise in agent prompt contexts.

## Architecture

```
TradingView Scanner (every 3-15 min)
    ↓ decision_log.jsonl (raw scan results)
Hermes Bridge (Python, port 8081) — reads log → formats as news items
    ↓ news-feed or decision endpoint
Local LLM (llama.cpp, port 8082) — classifies each item
    ↓ {relevance, agent, urgency, summary}
Per-agent delivery:
  → alpaca-stocks (equity momentum news)
  → alpaca-crypto (crypto news)
  → hermes-orch (orchestrator summary)
```

## Components

### 1. Scanner Output → News Items

The existing scanner scripts (gap-scanner, market-movers-scanner, fast-peak-scanner, etc.) write their results to `logs/decision_log.jsonl`. The Hermes Bridge (`hermes-bridge.py`) reads this file and transforms it into news items via the `/api/hermes/news-feed` endpoint.

Each news item contains: symbol, gap%, relvol, catalyst, price, volume.

### 2. Local LLM Classification

Run a local llama.cpp server on a dedicated port (8082 recommended to avoid conflict with Headroom on 8080) and call it for classification:

```python
import requests, json

LLM_URL = "http://127.0.0.1:8082/v1/chat/completions"

def triage_news(items: list[dict]) -> list[dict]:
    """Classify news items per agent"""
    classified = []
    for item in items:
        resp = requests.post(LLM_URL, json={
            "model": "ornith-1.0-9b",
            "messages": [{
                "role": "system",
                "content": "Classify this trading alert. Output JSON only. "
                           "Keys: relevance (high|medium|low), "
                           "agent (alpaca-stocks|alpaca-crypto|moomoo-stocks|hermes-orch|none), "
                           "urgency (immediate|watchlist|info), "
                           "summary (1 sentence)"
            }, {
                "role": "user",
                "content": f"{item.get('title','')} - {item.get('summary','')}"
            }],
            "temperature": 0.1,
            "max_tokens": 200,
        })
        try:
            result = json.loads(resp.json()["choices"][0]["message"]["content"])
            classified.append({**item, **result})
        except Exception:
            classified.append({**item, "relevance": "low", "agent": "none", "urgency": "info"})
    return classified
```

### 3. Agent-Specific Delivery

After classification, route each news item to the agent that handles that asset class:

| Agent | Route when |
|-------|-----------|
| alpaca-stocks | agent=alpaca-stocks, urgency=immediate |
| alpaca-crypto | agent=alpaca-crypto, urgency=immediate |
| hermes-orch | always (gets summary of all medium+ items) |

Delivery can be via:
- **Telegram**: `hermes send -t telegram "classified item"`
- **Agent prompt injection**: Add to the next cron job run's context
- **Decision log**: Write to `logs/decision_log.jsonl` with triage tags

### 4. Starting the Pipeline

```bash
# 1. Start Hermes bridge (already running on 8081)
python hermes-bridge.py --port 8081 &

# 2. Start local LLM (e.g. Ornith-1.0-9B)
cd C:\Users\germi\llama.cpp
llama-server.exe -m "C:\Users\germi\OneDrive\Desktop\ornith-1.0-9b-Q4_K_M.gguf" -c 2048 --port 8082 --temp 0.1

# 3. Run triage on latest scanner output
python scripts/news-triage.py
```

## Pitfalls

- **OneDrive GGUF files hang llama-server**: If the model file is in a OneDrive-synced folder, llama.cpp hangs indefinitely on `load_model: loading model`. Fix: right-click → "Always keep on this device" to fully sync, or move the file to a local non-OneDrive path.
- **--mlock flag fails on 8GB RAM**: The `--mlock` flag tries to VirtualLock the entire model. On 8GB machines with 5+GB models, this fails with "Invalid access to memory location". Simply omit the flag.
- **Context size eats RAM**: Each 1K context tokens adds ~500KB of RAM. For 8GB machines, keep context ≤ 2048-4096 for 5GB+ models.
- **Don't route all LLM calls through local model**: Use it ONLY for triage. Main trading logic stays on OpenRouter via Headroom.

## Related Tools

- `hermes-bridge.py` — Python sidecar on port 8081, reads trade_outcomes.json + decision_log.jsonl
- Decision log at `scripts/logs/decision_log.jsonl`
- Scanner results transformed into news format via `/api/hermes/news-feed`
