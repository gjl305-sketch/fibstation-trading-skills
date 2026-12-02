# Session pointers (2026-07-31)

Primary write-up: **`references/av-time-premarket-dynamic-streams-2026-07-31.md`**

SKILL.md body patch may be deferred (curator read-before-write gate). Lessons captured there:

- Host AV/time/premarket-rank **in Fib Station**, not MCP
- Top-level `/api/time` (not nested only under hermes)
- Dynamic stream sync Alpaca+Moomoo from rank
- Verify-before-claim curls

Also see trading-pitfalls `references/implemented-means-curl-2026-07-31.md`.