# Honcho v3 Conclusions Write API — Failure Modes & Workaround

Captured 2026-07-21. Last successful `honcho_conclude` write in this workspace:
**2026-07-15**. All writes since then have failed.

## TL;DR

`honcho_conclude` failures are most likely a **server-side HTTP 500 bug** in the
Honcho v3 API, not a schema or config problem. Until fixed upstream, **treat
`honcho_conclude` as best-effort and use file-based memory (SOUL.md,
context-notes.md, shared-notes.md, personal.md, MEMORY.md) as the authoritative
write path.**

## Two failure modes that look identical from the tool

The `honcho_conclude` tool surfaces both as `"Failed to save conclusion"`. You
have to look at the HTTP status to tell them apart.

### Failure mode A — schema mismatch (your fault, fixable)

The v3 API requires:
```json
{
  "conclusions": [
    {
      "observer_id": "<peer id>",
      "observed_id": "<peer id>",
      "content": "<text>"
    }
  ]
}
```

If either `observer_id` or `observed_id` is missing OR points to a peer that
doesn't exist in the workspace, you get:
```
HTTP 422 Unprocessable Entity
{"detail":[{"type":"missing","loc":["body","conclusions",0,"observer_id"], ...}]}
```

The `honcho_conclude` tool internally maps `peer="user"` to a real peer id, but
**the user/ai aliases do not exist as real peers in this workspace.** The
correct mapping is `user → germ` and `ai → hermes`.

### Failure mode B — server-side bug (NOT your fault)

Even with the correct schema and real peer IDs, the endpoint returns:
```
HTTP 500 Internal Server Error
{"detail":"An unexpected error occurred"}
```

Verified reproducible 2026-07-21 with:
```bash
POST /v3/workspaces/hermes/conclusions
Body: {"conclusions": [{"observer_id": "hermes", "observed_id": "germ", "content": "..."}]}
# → HTTP 500
```

This is independent of:
- The auth key (`hch-v3-...`)
- The schema
- The peer IDs (all 10 real peer IDs were tried)
- The workspace (`hermes` and `hermes_main-orchestrator` both fail)

The bug is in the Honcho v3 API's conclusions-write handler, likely in the
deriver/persistor that processes the write asynchronously.

## Workspace + peer layout (updated 2026-07-21 19:30 CT)

| Workspace | Created | Notes |
|-----------|---------|-------|
| `hermes` | 2026-05-18 | The original workspace. 3 active peers + 7 disabled. |
| `hermes_main-orchestrator` | 2026-07-15 | Created for the default profile. |

**Active peers in `hermes` workspace (3):**
- `germ` — the user
- `hermes` — the default profile agent
- `hermes-trading` — the trading profile agent

**Disabled peers in `hermes` workspace (7, kept in DB but excluded from active ops):**
- `8219703246` (was Telegram chat_id)
- `researcher`, `coder`, `cloudforge`, `jarvis`, `moomoo`, `tradier`

**Peer alias mapping** (the `honcho_conclude` tool passes these names but they don't exist as real peers):
- `user → germ`
- `ai → hermes`

For multi-agent writes from a single agent, use `observer_id: hermes` and
`observed_id: <target_agent_peer_id>`. There is no peer named `ai` — don't
use it.

The `honcho.json` host blocks now match the 3 active peers (down from 12).
The original 12-entry version is preserved at:
```
C:\Users\germi\AppData\Local\hermes\honcho.json.before-2026-07-21-cleanup
```

## Fix (Discovered 2026-07-26): Two Distinct Failure Modes

The conclusions write bug turned out to be a **missing env var on the api container**, not a server-side code bug. Both error signatures trace to the api container's missing `LLM_OPENAI_API_KEY` and `EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL` env vars.

| HTTP Status | Error Body | Root Cause | Fix |
|---|---|---|---|
| **422** | `"OpenAI API key is required"` | `LLM_OPENAI_API_KEY` missing from the **api** container | Add `LLM_OPENAI_API_KEY=sk-or-...` to `germi-api-1` |
| **500** | `"An unexpected error occurred"` | `LLM_OPENAI_API_KEY` present BUT `EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL` missing — embedding client hits `api.openai.com` (default) instead of OpenRouter | Add `EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL=https://openrouter.ai/api/v1` |
| **500** | `openai.AuthenticationError: 401` in logs | Both key and base URL present but OpenRouter rejects the key (expired or wrong platform) | Verify key at `curl https://openrouter.ai/api/v1/models -H "Authorization: Bearer $KEY"` |

**Critical distinction**: The LLM client and embedding client have **separate config paths** inside Honcho:
- LLM reads `LLM_OPENAI_API_KEY` + `LLM_OPENAI_BASE_URL`
- Embedding reads `EMBEDDING_MODEL_CONFIG__OVERRIDES__API_KEY` + `EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL`

Setting the LLM vars alone does NOT fix the embedding client. **Both must be set on the api container** for conclusions writes to work.

**Reproducing the fix (full docker run command):**

```bash
docker run -d \
  --name germi-api-1 \
  --restart unless-stopped \
  -p 8000:8000 \
  -e LLM_OPENAI_API_KEY="sk-or-v1-..." \
  -e LLM_OPENAI_COMPATIBLE_API_KEY="sk-or-v1-..." \
  -e LLM_OPENAI_BASE_URL="https://openrouter.ai/api/v1" \
  -e LLM_EMBEDDING_BASE_URL="https://openrouter.ai/api/v1" \
  -e LLM_EMBEDDING_MODEL="openai/text-embedding-3-small" \
  -e EMBEDDING__VECTOR_DIMENSIONS=1536 \
  -e EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL="https://openrouter.ai/api/v1" \
  --network honcho_default \
  honcho-api:latest
```

**Deriver also needs updating (same root cause):** The deriver container had `openai/gpt-4o-mini` as its model, which may route poorly on OpenRouter. Use a free model:

```bash
docker run -d \
  --name germi-deriver-1 \
  --restart unless-stopped \
  -e LLM_OPENAI_API_KEY="sk-or-v1-..." \
  -e DERIVER_MODEL_CONFIG__OVERRIDES__API_KEY="sk-or-v1-..." \
  -e DERIVER_MODEL_CONFIG__OVERRIDES__BASE_URL="https://openrouter.ai/api/v1" \
  -e DERIVER_MODEL_CONFIG__OVERRIDES__MODEL="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free" \
  -e LLM_OPENAI_BASE_URL="https://openrouter.ai/api/v1" \
  -e EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL="https://openrouter.ai/api/v1" \
  ... (dialectic levels too) \
  --network honcho_default \
  honcho-deriver:latest
```

See `honcho` hub skill for the full list of `DIALECTIC_LEVELS_*` env vars that also need the `__OVERRIDES__API_KEY` and `__OVERRIDES__BASE_URL` for each level.

**Verified working free OpenRouter models (2026-07-26):**
- `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` — good for deriver LLM calls
- `nvidia/nemotron-3-ultra-550b-a55b:free` — larger variant for heavier reasoning

## Diagnostic sequence when `honcho_conclude` fails

1. **Check the actual error.** The `honcho_conclude` tool's error message is
   short. Get the real HTTP status from deriver/api logs:
   ```bash
   docker logs germi-deriver-1 --tail 50 | grep -E "conclusion|HTTP 4|HTTP 5"
   docker logs germi-api-1 --tail 30 | grep -E "conclusion|HTTP 4|HTTP 5"
   ```

2. **If HTTP 422 / missing field**: failure mode A (your fault). Check the
   peer list with:
   ```bash
   POST /v3/workspaces/hermes/peers/list
   ```
   Use the real peer IDs in your request body.

3. **If HTTP 500 / unexpected error**: failure mode B (server bug). Stop
   retrying. Switch to file-based memory.

4. **If deriver logs show `tenacity.RetryError: AuthenticationError`** on
   LLM calls: separate deriver LLM-key bug. The deriver processes writes
   asynchronously. Fix the deriver's `DERIVER_MODEL_CONFIG__OVERRIDES__API_KEY`
   env var before any writes will land.

## Bypass the tool and call the API directly (Python snippet)

If you must attempt a write despite the bug, this is the exact code that
reproduces the 500 (so you can verify the bug is still there before reporting):

```python
import json, urllib.request

with open(r'C:\Users\germi\AppData\Local\hermes\honcho.json') as f:
    cfg = json.load(f)

req = urllib.request.Request(
    'http://127.0.0.1:8000/v3/workspaces/hermes/conclusions',
    method='POST',
    headers={
        'Authorization': 'Bearer ' + cfg['apiKey'],
        'Content-Type': 'application/json',
    },
    data=json.dumps({
        'conclusions': [{
            'observer_id': 'hermes',
            'observed_id': 'germ',
            'content': '2026-07-21 19:25 CT: diagnose-first rule burned in.',
        }],
    }).encode(),
)
try:
    with urllib.request.urlopen(req, timeout=5) as r:
        print('HTTP %d' % r.status)
        print(r.read().decode())
except urllib.error.HTTPError as e:
    print('HTTP %d: %s' % (e.code, e.read().decode()[:500]))
```

Expected output: `HTTP 500: {"detail":"An unexpected error occurred"}` (bug
still present). If you see `HTTP 200`, the bug is fixed — retry the
`honcho_conclude` tool.

## Honcho Peer Cleanup — Disable, Don't Delete (captured 2026-07-21 19:30 CT)

The Honcho v3 API does **not** expose a DELETE peer endpoint. `DELETE
/v3/workspaces/{id}/peers/{peer_id}` returns HTTP 405. The only way to
deactivate a peer without direct DB access is:

```bash
PUT /v3/workspaces/hermes/peers/{peer_id}
Body: {"configuration": {"enabled": false}}
```

Verified works (returned HTTP 200, peer is excluded from active operations).
This is what was done to clean up the 7 stale peers listed above.

If real DELETE is needed later, it requires either:
- Direct postgres access on `germi-database-1` (the pgvector container)
- A Honcho admin tool with elevated privileges (not in current toolset)

Confirm with the user before attempting either. Neither is reversible from
the agent's normal toolset.

## Why this is in a process-diagnostics skill, not just a Honcho skill

The `honcho` skill is hub-installed and protected from agent curation. This
finding — that `honcho_conclude` writes are unreliable and file-based memory is
the canonical write path — is a **durable diagnostic finding** that affects
how the agent should behave. The Hermes memory policy in the default profile's
SOUL.md already says "file-based memory is authoritative" and this finding
confirms it. Process diagnostics owns the "what to do when tools lie to you"
territory, which is the broader pattern here.

## Related notes

- The deriver separately fails with `tenacity.RetryError: AuthenticationError`
  on its own LLM calls. This is a different bug (LLM key) from the
  conclusions-write HTTP 500. The deriver's LLM call happens during dream
  cycles, not during conclusion writes — so the two are not directly coupled,
  but a broken deriver will eventually break everything.
- The honcho `honcho_context`, `honcho_profile`, `honcho_search`,
  `honcho_reasoning` tools all still work. Only the WRITE path is broken.
- The file-based memory layer (SOUL.md, context-notes.md, shared-notes.md,
  personal.md, MEMORY.md, USER.md) is read on every boot and survives across
  sessions even if Honcho writes are silently failing. This is the canonical
  fallback.
