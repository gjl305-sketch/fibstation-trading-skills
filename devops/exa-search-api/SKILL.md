---
name: exa-search-api
description: Exa AI search + contents API for coding agents — install, auth, search types, token-efficient contents modes, and Hermes web backend wiring. Use when researching libraries, docs, CVEs, or multi-repo dev work.
---

# Exa Search API (coding agents)

**Canonical reference (refresh if stale):** https://exa.ai/docs/reference/search-api-guide-for-coding-agents.md  
**Index:** https://exa.ai/docs/llms.txt

## Quick auth

- Key: https://dashboard.exa.ai/api-keys → env `EXA_API_KEY`
- Hermes: uncomment/set in `~/.hermes/.env` (not only shell export); restart gateway/CLI after change.

```bash
python -m pip install 'exa-py>=2.14.0'
```

```python
from exa_py import Exa
exa = Exa()  # reads EXA_API_KEY
r = exa.search("query", contents={"highlights": True})
```

## Search types (latency vs depth)

| type | ~latency | Use |
|------|----------|-----|
| instant | ~250ms | chat/voice |
| fast | ~450ms | low-latency lookup |
| auto | ~1s | default |
| deep-lite | ~4s | light synthesis |
| deep | 4–15s | multi-step research |
| deep-reasoning | 12–40s | hardest reasoning |

Legacy name `neural` → use `auto` for new code.

## Token efficiency (agent loops)

- **highlights: true** — default for multi-step agents (factual Q&A, CVE/version checks).
- **text** + `maxCharacters` — deep reading one source.
- Fresh pages: `contents.maxAgeHours: 0` (more latency).

```json
{"query": "...", "type": "fast", "numResults": 8, "contents": {"highlights": true, "maxAgeHours": 0}}
```

## Hermes integration

Split backends (recommended when main model is xAI):

```yaml
web:
  backend: xai              # fallback
  search_backend: ''        # inherits backend → xAI web_search
  extract_backend: exa      # web_extract via Exa get_contents
```

Full Exa for both:

```yaml
web:
  backend: exa
  search_backend: exa
  extract_backend: exa
```

Plugin: `plugins/web/exa/` — requires `EXA_API_KEY` + `exa-py` in **hermes-agent venv**:

`~/.hermes/hermes-agent/venv/Scripts/python.exe -m pip install exa-py`

**Symptom:** `web_extract` error that xAI/Grok cannot extract URLs → set `extract_backend: exa` (or firecrawl/tavily/parallel).

Hermes `web_search` via Exa uses `contents.highlights` only (not full API surface); for advanced `type`/`outputSchema` use `execute_code` + `exa_py` directly.

## Pitfalls

- Empty `extract_backend` + `backend: xai` → extract fails; search still works.
- `EXA_API_KEY` only in interactive shell → Hermes child processes miss it; persist in `.env`.
- `category: people` — `includeDomains` only LinkedIn; no `excludeDomains`/date filters.
- Do not put citation fields in `outputSchema`; use `output.grounding`.

## Verify

```bash
HERMES_VENV=~/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe
"$HERMES_VENV" -c "import os; from exa_py import Exa; Exa().search('test', num_results=1, contents={'highlights': True}); print('ok')"
```

Then new Hermes session: `web_extract` on a docs URL should not mention Grok-only backend.