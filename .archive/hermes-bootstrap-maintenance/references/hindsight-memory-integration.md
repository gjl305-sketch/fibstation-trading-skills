# Hindsight Memory Integration with Fib Station

## Pattern (Discovered 2026-08-11)

The Fib Station (port 5000) is the central API gateway for the Hermes trading stack. It currently serves:
- `/api/health` — service status
- `/api/hermes/account` — Alpaca account data
- `/api/hermes/positions` — current positions
- `/api/hermes/agents` — agent status
- `/api/agent/chat` — routes to hermes-trading profile
- `/api/copilot/execute` — CopilotRuntime in-process
- `/api/ag-ui` — AG-UI SSE streaming
- `/api/hermes/alphavantage/verify` — Alpha Vantage status

**MISSING**: `/api/hermes/hindsight` and `/api/hermes/hindsight/status` — Hindsight memory endpoints

## Required Implementation

The Hindsight memory layer (Honcho + Ruflo) needs HTTP endpoints in Fib Station to:
1. Store/retrieve trade outcomes with full context
2. Query learned patterns by strategy/symbol/timeframe
3. Surface causal edges (strategy inheritance, parameter drift)
4. Provide pattern confidence scores for scanner auto-tuning

## Endpoint Spec

```
GET  /api/hermes/hindsight/status          — health + stats (patterns stored, last sync)
GET  /api/hermes/hindsight/patterns        — list learned patterns (filter: strategy, symbol, min_confidence)
GET  /api/hermes/hindsight/patterns/:id    — single pattern detail
GET  /api/hermes/hindsight/trades          — trade outcomes (filter: date_range, strategy, symbol)
GET  /api/hermes/hindsight/causal-edges    — strategy inheritance graph
POST /api/hermes/hindsight/ingest          — ingest trade outcome + context
POST /api/hermes/hindsight/learn           — trigger pattern extraction from recent outcomes
```

## Integration Points

- **Ruflo AgentDB** (HNSW 384-dim, RaBitQ 32x) — semantic pattern store
- **Honcho conclusions** — cross-session user/agent modeling
- **Self-improvement loop** — reads patterns, suggests scanner threshold adjustments
- **Scanner auto-optimizer** — tightens/loosens thresholds based on win-rate feedback

## Verification

```bash
# Check endpoint exists
curl http://localhost:5000/api/hermes/hindsight/status
# Should return: {"status":"ok","patterns_stored":N,"last_sync":"ISO8601"}

# Ingest test pattern
curl -X POST http://localhost:5000/api/hermes/hindsight/ingest \
  -H "Content-Type: application/json" \
  -d '{"symbol":"TEST","strategy":"momentum-scalping","outcome":"win","context":{"gap_pct":15,"rel_vol":8}}'
```