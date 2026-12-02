# Ruflo MCP Integration for Trading (2026-07-31)

## Enable Ruflo MCP
1. Add to config.yaml:
```yaml
mcp_servers:
  ruflo:
    command: npx
    args:
      - -y
      - '@claude-flow/cli'
      - mcp
      - start
    enabled: true
```
2. Reload: `hermes mcp list` → verify ruflo shows enabled
3. Test: `hermes mcp test ruflo` → expect 333 tools

## Initialize Embeddings
```python
mcp__ruflo__embeddings_init(model_dim=384)
# Returns: Xenova/all-MiniLM-L6-v2, 384-dim, hyperbolic enabled
```

## Store Trade Patterns in AgentDB
```python
mcp__ruflo__memory_store(
    namespace="trading_patterns",
    key="learned_patterns_YYYY-MM-DD",
    value="...pattern summary..."
)
# Each entry gets 384-dim HNSW embedding for semantic search
```

## Wire Pattern Filter into Scalper Script
Add `ruffus_filter()` function that reads `learned_patterns.jsonl`:
- Signal -1.0: SKIP (0% WR, avg PnL < -10%)
- Signal -0.5: SKIP (>10 enters, 0 exits — pipeline gap)
- Signal 0.0: Neutral (no pattern data)
- Signal +1.0: PASS (WR ≥ 50%, ≥1 exit)

Verify: `python -c "import py_compile; py_compile.compile('ruthless-momentum-scalper.py', doraise=True); print('OK')"`

## Query Patterns
```python
mcp__ruflo__memory_search(
    namespace="trading_patterns",
    query="momentum entry conditions high win rate"
)
# Returns HNSW similarity results in ~25ms
```

## Storage Verification
- `6 patterns stored in trading_patterns` namespace
- Each has 384-dim ONNX embedding
- Backend: sql.js + HNSW
- Search time: ~25ms