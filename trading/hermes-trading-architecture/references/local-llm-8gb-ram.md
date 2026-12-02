# Local LLM for News Triage on 8GB RAM (CPU, no GPU)

Choosing a local model for news classification/summarization on a machine with 8GB total RAM, Windows 10, Intel HD 630 (no NVIDIA GPU), running via llama.cpp.

## Constraints

- **Total RAM:** 8GB — Windows uses ~2-3GB, leaving 5-6GB for model + context
- **GPU:** Intel HD 630 only — no CUDA. CPU-only inference.
- **Framework:** llama.cpp via Docker or direct binary (Windows ZIP from GitHub releases)
- **Task:** News triage — classify headlines as relevant/irrelevant per agent, route to correct agent
- **Speed target:** ~5+ tok/s for usable real-time filtering

## Model Options (Q4_K_M quant unless noted)

| Model | Quant | RAM Used | tok/s (CPU) | Verdict |
|-------|-------|----------|-------------|---------|
| **Qwen2.5-7B-Instruct** | Q4_K_M | ~4.5GB | 8-12 | ✅ **Best balance** — fits with room for 8K context, fast, excellent instruction following |
| **Llama-3.2-3B-Instruct** | Q4_K_M | ~2GB | 20+ | ⚡ Very fast, great for simple classification, lots of headroom |
| **Phi-3.5-mini-instruct** | Q4_K_M | ~2.5GB | 18+ | ⚡ Microsoft's small model, punchy for its size |
| **Mistral-7B-v0.3** | Q4_K_M | ~4.5GB | 8-10 | ✅ Solid all-rounder, slightly less instruction-following than Qwen |
| **Granite-3.0-8B-Instruct** | Q4_K_M | ~5GB | 5-8 | Good for structured JSON outputs (enterprise trained) |
| **Gemma-4-12B** | Q3_K_M | ~6.5GB | 3-5 | ❌ **Too tight** — will swap to disk, unusably slow |
| **Qwen2.5-14B** | Q2_K | ~5.5GB | 3-5 | ❌ Q2 quality loss defeats the purpose |

## Recommendation: Qwen2.5-7B-Instruct Q4_K_M

**Why:** 4.5GB leaves ~1.5GB for prompt context. 8-12 tok/s on modern CPU is fast enough for real-time news triage (classify 10 headlines in < 2 seconds). Best instruction-following of the 7B class. Widely available in GGUF format.

## Alternative: Ornith-1.0-9B Q4_K_M

The user has this model (`ornith-1.0-9b-Q4_K_M.gguf`, 5.3GB). It's a **coding agent** model (post-trained on Qwen 3.5, SWE-Bench, Terminal-Bench) but works for general classification.

- **Size:** 5.3GB Q4_K_M — fits 8GB RAM but leaves < 1GB for context (tight)
- **Speed:** 3-8 tok/s on CPU (slower than 7B models)
- **Availability on HuggingFace:** `deepreinforce-ai/Ornith-1.0-9B-GGUF` (5 GGUF files: Q4_K_M through bf16)
- **Best for:** Agents/coding tasks; acceptable for news triage if that's what you have on disk
- **Caveat:** Tight fit means frequent disk swapping; close other apps when running

## How to Install

### Via Docker (preferred if Docker is running)
```powershell
# Pull llama.cpp with the model
docker run -d --name llama-triage -p 8080:8080 \
  -v C:/Users/germi/llama-models:/models \
  ghcr.io/ggerganov/llama.cpp:server \
  -m /models/qwen2.5-7b-instruct-q4_k_m.gguf \
  -c 8192 --host 0.0.0.0 --port 8080
```

### Via Direct Binary (no Docker)
```powershell
# Download llama.cpp Windows binary
mkdir $HOME\llama.cpp
cd $HOME\llama.cpp
# Get latest from https://github.com/ggerganov/llama.cpp/releases
# Then download the GGUF
pip install huggingface-hub
huggingface-cli download Qwen/Qwen2.5-7B-Instruct-GGUF qwen2.5-7b-instruct-q4_k_m.gguf --local-dir models
# Start server
llama-server.exe -m models/qwen2.5-7b-instruct-q4_k_m.gguf -c 8192 --port 8080 --host 127.0.0.1
```

## Usage in News Triage

```python
import requests

def classify_news(headline: str, summary: str) -> dict:
    """Classify news item for agent routing using local LLM"""
    resp = requests.post("http://127.0.0.1:8080/v1/chat/completions", json={
        "model": "qwen2.5-7b",
        "messages": [{
            "role": "system",
            "content": "Classify this trading news. Output JSON only: {relevance: 'high'|'medium'|'low', agent: 'alpaca-stocks'|'alpaca-crypto'|'moomoo-stocks'|'hermes-orch'|'none', urgency: 'immediate'|'watchlist'|'info', summary: '1-sentence takeaway'}"
        }, {
            "role": "user",
            "content": f"{headline}\n{summary}"
        }],
        "temperature": 0.1,
        "max_tokens": 200,
    })
    return resp.json()["choices"][0]["message"]["content"]
```

## Pitfalls

- **Q3_K_M of 12B+ models is too big for 8GB RAM.** Despite "fitting" on paper, Windows overhead + context memory means the OS starts swapping to disk, dropping speed to 1-3 tok/s.
- **CPU inference is single-threaded for prompt processing.** llama.cpp uses multiple threads for token generation but prompt ingestion is sequential. Long prompts (news articles) take 5-10 seconds to process before generation starts.
- **Context size matters for RAM.** 8K context adds ~500MB. 32K context adds ~2GB. Keep context at 4K-8K for 8GB machines.
- **Don't route all LLM traffic through the local model.** Keep the local model ONLY for the news triage task. Main trading LLM calls should still go through OpenRouter via Headroom.