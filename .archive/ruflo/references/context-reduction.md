# Ruflo Embedding-Based Context Reduction

Use this when a session needs the current system state but loading full bootstrap, context notes, cron lists, or session transcripts would waste tokens. The pattern is: store compact, structured facts in Ruflo memory, then retrieve by semantic query.

## Verified workflow

1. Confirm embeddings:
   ```text
   mcp_ruflo_embeddings_status()
   ```
   Expected: `initialized: true`, model `Xenova/all-MiniLM-L6-v2`, `dimension: 384`.

2. Store a compressed snapshot:
   ```text
   mcp_ruflo_memory_store(
     namespace="context_reduction",
     key="hermes-current-system-v2026-06-16",
     tags=["bootstrap", "ruflo", "embedding", "context-compression"],
     upsert=true,
     value={
       "purpose": "Compressed semantic context snapshot to reduce token use by recalling only relevant facts.",
       "user_profile": "Germinger J. Lagos (germi), CT timezone, concise actionable style, verification-first. Trading focus: pure momentum scalping; price movement is primary; float/volume/catalyst confirm. No swing holds. Avoid hardcoded symbols; use dynamic/live symbol sourcing.",
       "trading_rules": "Low-float catalyst momentum. Preferred float under 10M, volume 5x+, clear catalyst. Entry: first/second green candle after volume spike or 2% above low after bounce. Target 8-15%, hard stop -3.5%, scale 50% at +8-10% then trail. MACD only useful on 1-5 minute scalps, not daily/24h.",
       "system_state": "Windows C:\\Users\\germi. HERMES_HOME C:\\Users\\germi\\AppData\\Local\\hermes. Default and hermes-trading profiles are separate but share bootstrap, shared-notes.md, and agent personal.md. Honcho local Docker healthy on localhost:8000. Pieces OS alive on 39300. Hermes gateway running PID 7368. Backtest dashboard running on 8770; legacy dashboard 8767 unreachable.",
       "ruflo_state": "Ruflo MCP registered and usable. Embeddings initialized with Xenova/all-MiniLM-L6-v2, 384-dim, hyperbolic enabled. Memory DB backend sql.js + HNSW. ReasoningBank and vectorBackend controllers disabled, so agentdb_pattern_store/search may fall back to memory_store/search. Ruflo daemon stopped/stale PID; live process check is authoritative.",
       "cron_state": "cloudforge is active scheduler: 31/31 enabled, 26 ok, 4 error, 1 never_run. Default profile has only script-loop-runner and scanner-auto-optimizer-daily enabled. hermes-trading has 31/31 enabled and many Telegram errors, creating duplicate execution risk if Telegram starts delivering.",
       "known_issues": "1) Ruflo daemon stopped despite MCP working. 2) cloudforge errors: options-speculative-scan, trading-bot-monitor, trading-bot-eod-cleanup, daily-heatmap-visual-report. 3) hermes-trading duplicate scheduler risk. 4) legacy dashboard 8767 down. 5) TRADIER_TOKEN placeholder disables MACD filter."
     }
   )
   ```

3. Verify exact retrieval:
   ```text
   mcp_ruflo_memory_retrieve(namespace="context_reduction", key="hermes-current-system-v2026-06-16")
   ```

4. Verify semantic retrieval:
   ```text
   mcp_ruflo_memory_search(
     namespace="context_reduction",
     query="Use Ruflo embeddings to reduce token use by recalling current Hermes system state, cron, and trading rules",
     limit=3,
     smart=true,
     threshold=0.2
   )
   ```

5. Verify index stats:
   ```text
   mcp_ruflo_memory_stats()
   ```
   Expected after the 2026-06-16 snapshot: `totalEntries: 1`, `entriesWithEmbeddings: 1`, `embeddingCoverage: 100.0%`, namespace `context_reduction`.

## Operational notes

- This reduces token use by recalling only relevant compressed facts instead of loading full `prefill_boot.md`, `context-notes.md`, `shared-notes.md`, and profile notes.
- ReasoningBank and vectorBackend were disabled during the verified run. `memory_store` + `memory_search` remained reliable because the memory backend still creates ONNX embeddings and an HNSW index.
- Do not treat a low similarity score as failure if the correct key is returned and exact retrieval works. The important check is that semantic recall finds the right entry.
- Keep the stored value compact, structured, and redacted. Do not store secrets.
- Update the snapshot after major state changes: cron ownership changes, gateway status changes, new active scheduler profile, new background service, or major trading rule changes.
