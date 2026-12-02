---
name: gbrain-hindsight
description: Brain-first indexed memory lookup; never scan raw files.
---

# GBrain / Hindsight — Indexed External Memory

Manages external memory so Hermes queries **indexed** context instantly instead
of spending tokens scanning raw files. Two complementary models:

- **GBrain** (markdown-first personal brain, git-versioned): `search`/`query`
  over pages (people, companies, deals, concepts) with citations + back-links.
  You author the patterns and own the brain as plain text.
- **Hindsight** (platform): `retain` / `recall` / `reflect`. The platform
  synthesizes structure from raw facts so you don't author schema or skills.

Hermes ships `hermes memory setup` with `hindsight` as a native provider; GBrain
posts an MCP server (`gbrain serve` / `gbrain serve --http`) with 30+ ops.

## Brain-first lookup (the highest-value habit)

Before reaching for what can be retrieved, look it up first. Never ask the user
a question the index can answer.

```
on information_needed(topic):
    result = brain.search(topic)      # indexed context FIRST
    if result: use brain data         # citations + back-links
    else:                              # brain has nothing -> now use external APIs
        web_search(topic)
```

External APIs FILL GAPS, they never replace the brain.

## Read → Enrich → Write loop

Every brain interaction: lookup first, attach source attribution, back-link
entities, and record timeline entries. After any write run **sync** so search
results are not stale.

## Triggers

- "what do we know about X", "who is", "what happened", "search for", "look up",
  "background on", "have I dealt with", "remind me what" → **recall first**
- meeting/idea/email/voice ingest → **retain** (capture + index)
- reflection/pattern/opinion → **reflect**
- entity mentions in any inbound message → capture (ambient, non-blocking)

## Guardrails

- **Always sync after a write** — skipped sync means search misses the newest
  data.
- **Citation integrity over truth**: verify the source EXISTS and the quote is
  faithful; that is verification, not confirmation the source is right.
- Do not auto-run brain mutations without scope confirmation.

## Works with

- `honcho` (conversational memory, peer cards) and `ruflo` (AgentDB neural
  learning). GBrain/Hindsight indexes durable knowledge; they are complementary,
  not redundant.
