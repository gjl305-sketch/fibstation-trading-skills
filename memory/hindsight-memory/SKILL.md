---
name: hindsight-memory
description: Hindsight agent memory layer via Fib Station.
---

# Hindsight — Agent Memory Layer

Hindsight (vectorize-io) is an agent memory system focused on **learning, not just
recalling**: world facts + experiences + mental models, with biomimetic storage
(entities/relationships/time-series + sparse/dense vectors) and RRF +
cross-encoder reranking recall. It's the semantic companion to Honcho
(conversational memory) and Ruflo/AgentDB (neural patterns).

## Stack wiring (this machine)
- **Server:** Docker `hindsight` container — API `http://127.0.0.1:8888`, Control
  Plane UI `http://127.0.0.1:9999` — LLM `openrouter` + `deepseek/deepseek-v4-flash`.
- **Client:** `hindsight-client` (pip) installed in the Hermes venv.
- **Recall/reflect verified** 2026-08-05: retain → recall (semantic, typed) →
  reflect (synthesized structured answer) all working.

## Operations
```python
from hindsight_client import Hindsight
c = Hindsight(base_url="http://127.0.0.1:8888")
c.create_bank(bank_id="hermes-default", name="Hermes default", mission="...",
              disposition={"skepticism":3,"literalism":3,"empathy":3})
c.retain(bank_id="hermes-default", content="...", context="...", timestamp="...")
r = c.recall(bank_id="hermes-default", query="...")   # r.results[].text/.type/.score
ans = c.reflect(bank_id="hermes-default", query="...") # deep synthesized answer
```

## Fib Station integration (no side-channel)
Added `HindsightSearchAdapter` (`bridge/memory_learning.py`) with the same
`__call__(profile_id, query, limit)` interface as `AgentDbSearchAdapter`. Injected
into `MemoryModule.semantic_search` via `_combined_semantic()` in
`scripts/windows_fib_station_server.py`, gated by env:
- `HINDSIGHT_ENABLED=1` (default) → Hindsight recall
- `FIB_STATION_AGENTDB_SEARCH=1` → also fuse Ruflo/AgentDB
- `HINDSIGHT_API_URL` → override (default `http://127.0.0.1:8888`)

Served via `GET /api/hermes/memory?profileId=default&q=...` → `facts[]` +
`provider`. Hindsight results come back typed (`world`/`observation`/`experience`).

## Bank naming
`hermes-<profileId>` (e.g. `hermes-default`). Banks auto-created idempotently.

## Routing (free-first, verified 2026-09-06)
- Chain (env on the `hindsight` container): minimax/minimax-m3:free -> poolside/laguna-s-2.1:free -> nvidia/nemotron-3.5-lightning:free -> dots-studio/dots-3-note-preview:free -> thinkingmachines/inkling-small:free -> deepseek/deepseek-v4-flash-0731 -> deepseek/deepseek-v4-flash. `HINDSIGHT_API_LLM_STRATEGY={"mode":"failover"}`, STRICT_SCHEMA=true, TIMEOUT=180, MAX_CONCURRENT=8, EXTRA_BODY max_tokens 2000.
- ALWAYS verify model IDs against the live OpenRouter catalog (GET /api/v1/models) before wiring: free IDs go stale; solar-pro4 NOT free; embeddings nemotron-3-embed-1b / llama-nemotron-embed-vl / lfm-2.5 NOT on OpenRouter — keep local HF embeddings, never migrate vectors.
- Never leave a model as primary that returns empty content with finish_reason=length on retain_extract_facts (qwen/qwen3.7-flash did this; every op burned 2 attempts + slow failover). Proven primary: minimax-m3:free extracts fine (~9s); strict-schema consolidation may reject it (pydantic errors) — cascades to the deepseek tail, that's by design.

## Pitfalls
- `reflect` is a multi-step LLM op — can take >120s; run in background.
- `MentalModelsApi` method isn't `.list` on all server versions; use the SDK's
  actual method name or the HTTP API.
- If Hindsight is down, `MemoryModule` falls back to exact-fact JSONL (local
  `memory/fib_station_facts.jsonl`) — no crash.
- Mirror in Fib Station = port 5000; the bridge (8081) is Hermes↔Fib's only link.
