---
name: cloudflare-workers
description: "Cloudflare Workers development: Hono, Durable Objects, D1, KV, WebSocket proxying, migrations, and deployment."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [cloudflare, workers, hono, durable-objects, d1, kv, websocket]
    related_skills: [test-driven-development]
---

# Cloudflare Workers Development

## Overview

Patterns for building full-stack applications on Cloudflare Workers with Hono, Durable Objects, D1, and KV.

## Architecture

```
Frontend ←→ Hono API ←→ Durable Objects (persistent state/WebSocket)
                    ←→ D1 (SQL database)
                    ←→ KV (key-value cache)
```

## Durable Objects

### Migration Types

| Migration | Use When |
|-----------|----------|
| `new_classes` | Brand new DO class (paid plan) |
| `new_sqlite_classes` | Brand new DO class (free plan) |
| `renamed_classes` | Renaming existing DO class |
| `deleted_classes` | Removing DO class |

### Pitfalls

- **Free plan requires `new_sqlite_classes`** — `new_classes` fails with error 10097
- **Cannot convert existing non-sqlite DO to sqlite** — must rename to a new class name
- **Migration tag must be unique** — cannot reuse a tag from a previous deployment
- **Wrangler CLI crashes on Windows (2026-07-31)**: `wrangler migrate` and `wrangler migrate list` crash with `Assertion failed: !(handle->flags & UV_HANDLE_CLOSING)` on Windows. The deployment upload itself works (`wrangler deploy`), but migration commands hit a libuv bug. Workaround: create the DO class via the Cloudflare API directly, or skip migration and use cross-service DO bindings (see below).
- **Cross-service DO routing broken (2026-07-31)**: The `routeAgentRequest` function from the `agents` SDK cannot route WebSocket connections to Durable Objects bound from a different worker script. Even with a manual `env.SHARED_AGENT.idFromName()` fetch, the receiving DO class (e.g. `MoomooThinkAgent` from `moomoo-agent`) may not handle the calling agent's protocol. **Fix: use HTTP POST for cross-service telemetry instead of WebSocket.**

### Agents SDK vs Raw Durable Object

A worker `implements DurableObject` is NOT an Agent, no matter how agent-like its behavior (alarm scheduling, acceptWebSocket, broadcast, D1 logs). The Agents SDK `Agent` class adds state sync, WebSocket lifecycle/hibernation, scheduling with overlap prevention, sessions, and fibers on top of the same DO. Assess the actual source before claiming a gap or planning a conversion: `extends Agent` vs `implements DurableObject`, `@callable` presence, `state.storage.get/put` counts, `"agents"` in package.json.

- **Conversion requires `new_sqlite_classes`** — the Agent class needs SQL-backed DO storage; KV-backed DOs must rename to a fresh class first.
- **Verify the FULL migration chain before flagging a class-name mismatch** — a create → delete → recreate sequence is legitimate history; the last migration + `durable_objects.bindings[].class_name` + the exported class are what counts.
- **TC39 decorators only** for `@callable()` — extend `agents/tsconfig` or set `target: ES2021`; never `experimentalDecorators` (silently breaks `@callable()` at runtime).

See `references/cf-agents-sdk-vs-raw-do.md` for the full assessment inventory, conversion map, and the Agent Memory hookup pattern (recall in ANALYZE/DECIDE, ingest at DAILY_LOG_UPDATE, per-desk namespaces).

### Example: Renaming a DO

```toml
# wrangler.toml
[durable_objects]
bindings = [
  { name = "MARKET_DATA_DO", class_name = "HermesMarketAgent" }
]

[[migrations]]
tag = "v6"
renamed_classes = [
  { from = "MarketDataDO", to = "HermesMarketAgent" }
]
```

### WebSocket Pattern

```typescript
// In Hono route
app.get('/ws/live', async (c) => {
  const upgrade = c.req.header('Upgrade');
  if (upgrade !== 'websocket') return c.text('Expected websocket', 426);

  const doId = env.MARKET_DATA_DO.idFromName(accountId);
  const stub = env.MARKET_DATA_DO.get(doId);
  return stub.fetch(c.req.raw);
});

// In Durable Object
export class HermesMarketAgent {
  async fetch(request: Request): Promise<Response> {
    const pair = new WebSocketPair();
    const [client, server] = [pair[0], pair[1]];
    this.clients.add(server);
    return new Response(null, { status: 101, webSocket: client });
  }
}
```

## D1 Database

### Schema Pitfalls

- **Don't use UNIQUE(category, key)** when you need multiple rows per category — it forces upserts instead of inserts
- **Use composite keys** like `provider:model` for multiple entries per provider
- **SQLite functions** use `json_set()` not `json_insert()` for updates

### Runtime Pitfalls

- **`db.exec()` multi-statement failure**: Calling `db.exec()` with multiple semicolon-separated SQL statements causes Internal Server Error in CF Workers runtime. Split into separate calls, each wrapped in try/catch (the tables likely already exist):

```typescript
// WRONG — causes 500:
await db.exec(`
  CREATE TABLE IF NOT EXISTS chat_sessions (...);
  CREATE TABLE IF NOT EXISTS chat_messages (...);
`);

// RIGHT — separate calls, each safe:
try {
  await db.exec(`CREATE TABLE IF NOT EXISTS chat_sessions (...)`);
} catch (_e) { /* table exists */ }
try {
  await db.exec(`CREATE TABLE IF NOT EXISTS chat_messages (...)`);
} catch (_e) { /* table exists */ }
```

- **Lazy table init pattern**: When tables are created on first request (not via wrangler migration), always use CREATE TABLE IF NOT EXISTS with try/catch. Tables can also be pre-created via `wrangler d1 execute db-name --remote --file=schema.sql` — this is more reliable for production.

### Example Schema

```sql
CREATE TABLE settings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  category TEXT NOT NULL,
  key TEXT NOT NULL,
  value TEXT,
  metadata TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_settings_category ON settings(category);
```

### Query Pattern

```typescript
// Insert with metadata
await db.prepare(`
  INSERT INTO settings (category, key, value, metadata, updated_at)
  VALUES (?, ?, ?, ?, datetime('now'))
`).bind(category, key, value, JSON.stringify(metadata)).run();

// Query with JSON parsing
const result = await db.prepare(`
  SELECT * FROM settings WHERE category = ?
`).bind(category).all();

const items = result.results.map((r) => ({
  key: r.key,
  ...JSON.parse(r.metadata || '{}'),
}));
```

## KV Cache

### When to Use KV vs D1

| Use KV for | Use D1 for |
|------------|------------|
| Hot-path caching with short TTL (seconds/minutes) | Persistent data (source of truth) |
| Cross-DO shared reads | Any data that must survive restarts |
| Rate-limit counters | Anything queried with SQL |

### Eliminate Redundant KV

**Pattern**: If D1 is the source of truth and KV just duplicates the same write, delete the KV write. KV adds latency, costs operations, and the D1 read is fast enough for infrequent config changes.

```typescript
// BEFORE — redundant KV after D1 write (BAD):
await db.prepare(`INSERT INTO settings ...`).run();
await env.TRADING_CACHE.put(`provider:${name}`, data, { expirationTtl: 3600 });

// AFTER — D1 only (GOOD):
await db.prepare(`INSERT INTO settings ...`).run();
// KV removed — D1 is source of truth
```

**Audit checklist**: grep for `TRADING_CACHE` across all source files. Any KV method that is defined but never called is dead code. Any KV write that duplicates a D1 write is redundant.

### KV Cache Pattern (when needed)

```typescript
// Store with TTL
await env.TRADING_CACHE.put(`account:${id}`, JSON.stringify(data), {
  expirationTtl: 300,  // 5 minutes
});

// Retrieve
const cached = await env.TRADING_CACHE.get(`account:${id}`);
const data = cached ? JSON.parse(cached) : null;
```

## Alpaca WebSocket Endpoints

| Stream | URL | Use |
|--------|-----|-----|
| Trade updates | `wss://paper-api.alpaca.markets/stream` | Order fills, cancels |
| Stocks | `wss://stream.data.alpaca.markets/v2/iex` | Real-time quotes |
| Crypto | `wss://stream.data.alpaca.markets/v1beta3/crypto/us` | Crypto 24/7 |
| News | `wss://stream.data.alpaca.markets/v1beta1/news` | Market news |

**Key difference**: Trade updates use `listen` action, market data uses `subscribe` action.

## Deterministic Mock Data for Trading APIs

When building a trading dashboard before real data sources are connected, generate symbol-specific mock data that is consistent across requests but changes slowly over time. Avoid returning zeros or empty arrays — widgets that receive empty data show broken states.

**Pattern:** `hashCode(symbol)` seed + time-bucketed random so the same symbol returns the same price within a 30-second window, but drifts naturally.

```typescript
function hashCode(s: string): number {
  let h = 0;
  for (let i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0;
  return h;
}

function seededRandom(seed: number): () => number {
  let s = Math.abs(seed) || 1;
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
}

function currentPrice(profile: SymbolProfile, symbol: string): number {
  const rand = seededRandom(hashCode(symbol) + Math.floor(Date.now() / 30_000));
  const [low, high] = profile.dayRange;
  return Math.round((low + (high - low) * rand()) * 100) / 100;
}
```

**Why this matters:**
- `$0.00 / Awaiting feed` looks broken to users even if data isn't wired yet
- Deterministic seeds mean Fibonacci/Prediction panels produce consistent levels (not random each request)
- Time bucketing (30s for price, 2min for screener) gives a "live" feel without WebSocket overhead

**See** `references/deterministic-mock-data.md` for the full symbol catalog + candle generation template.

## Widget Resilience Pattern

Frontend dashboard widgets should never show raw error states when the backend is unreachable. Use a two-tier approach:

1. **Try API first** — fetch from `/api/...`
2. **Fall back to local computation** — compute the same analysis client-side from known base prices

```typescript
useEffect(() => {
  let cancelled = false;
  setLoading(true);
  fetch(`/api/analytics/fibonacci/${symbol}`)
    .then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
    .then(data => { if (!cancelled) { setData(data); setLoading(false); } })
    .catch(() => {
      // Local fallback — compute from known symbol prices
      if (!cancelled) { setData(computeLocalFibonacci(symbol)); setLoading(false); } 
    });
  return () => { cancelled = true; };
}, [symbol]);
```

**Why:** On Cloudflare Workers, the API may be temporarily unreachable after deploy, during cold starts, or when DO bindings fail. A widget that falls back to local computation stays useful instead of showing "Error: Network error".

## Fresh Resource Creation for Separate Deployments

When deploying a separate Worker that needs its own D1/KV/DO (to avoid sharing bindings with another Worker):

```bash
wrangler d1 create my-worker-db        # fresh D1
wrangler kv namespace create MY_CACHE  # fresh KV (if needed)
```

**Migration tags must be unique per Worker.** Free plan requires `new_sqlite_classes`. If existing DOs are already deployed, you cannot change their class type — keep the binding or rename to a new class name.

**Pattern: dedicated resources per Worker**
```
Worker A (old):  D1: shared-db,    DO: OldAgent
Worker B (new):  D1: my-worker-db, DO: NewAgent (fresh)
```

**Available models vary by account.** Check Cloudflare Dashboard → Workers AI → Models for your account's exact model IDs. Common account-specific models include `minimax/m3`, `xai/grok-4.3`, `google/gemini-3-flash`, `@cf/moonshotai/kimi-k2.6`.

## Workers AI TTS (Text-to-Speech)

Cloudflare Workers AI provides speech/audio models via the same `/ai/run` endpoint as LLMs, but with a **nested `input` object** format. See also `references/cf-tts.md` for voice IDs, API examples, and FFmpeg audio-mixing patterns.

### API Format (Critical — Different from LLMs)

```bash
# CORRECT — nested input object:
curl -X POST "https://api.cloudflare.com/client/v4/accounts/$CF_ACCT/ai/run" \
  -H "Authorization: Bearer $CF_TOKEN" \
  -d '{
    "model": "inworld/tts-2",
    "input": {
      "output_format": "mp3",
      "temperature": 1,
      "text": "Text to speak",
      "timestamp_type": "none",
      "voice_id": "Dennis"
    }
  }'

# WRONG — flat format (LLM style, fails on TTS models):
curl ... -d '{
  "model": "...",
  "text": "..."    # <-- ignored, must be inside "input"
}'
```

### Audio URL Response

TTS models return a JSON object with an R2 audio download URL — NOT inline audio:

```python
# Python pattern:
def cf_tts(text, voice_id="Dennis", path="out.mp3"):
    resp = urllib.request.urlopen(urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCT}/ai/run",
        data=json.dumps({"model": "inworld/tts-2", "input": {
            "output_format": "mp3", "text": text, "voice_id": voice_id
        }}).encode(), headers=HEADERS, method="POST"))
    audio_url = json.loads(resp.read())["result"]["result"]["audio"]
    urllib.request.urlretrieve(audio_url, path)
```

### Available TTS/Music Models

| Model | Type | Key Fields | Notes |
|-------|------|------------|-------|
| `inworld/tts-2` | Speech | `output_format, voice_id, temperature, speaking_rate, sample_rate, timestamp_type` | 65+ voices, natural-language steering `[whisper]`, `[say excitedly]`. Best for dialogue. |
| `minimax/speech-2.8-hd` | Speech | `format, voice_id, speed, volume, pitch, emotion` | Uses `format` NOT `output_format`. Error 2002 with wrong voice_ids. |
| `minimax/music-2.6` | Music | `prompt, is_instrumental, lyrics_optimizer, format` | Generates instrumental/vocal tracks. Can take 2+ min. |

For full voice IDs and character-type recommendations, see `references/cf-tts.md`.

## Workers AI (Free LLM Inference)

### Binding Setup

Add to `wrangler.json`:
```json
{ "ai": { "binding": "AI" } }
```

Add to Env type:
```typescript
AI: { run(model: string, options: Record<string, unknown>): Promise<Response> };
```

### Streaming Format (Critical)

CF AI `run()` with `stream: true` returns a **`ReadableStream` directly**, NOT a `Response` object. This is the #1 gotcha.

```typescript
// ai.run() returns ReadableStream when stream:true
const stream = await ai.run(model, { messages, stream: true });

// WRONG — stream has no .ok, .status, .body:
if (!stream.ok) { ... }  // TypeError: stream.ok is undefined

// RIGHT — check type first:
if (stream instanceof ReadableStream) {
  const reader = stream.getReader();
  // read chunks...
} else {
  // Response-like object fallback
}
```

**CF AI streaming JSON format** uses `{"response": "token"}`, NOT OpenAI's `{"choices": [{"delta": {"content": "..."}}]}`:

```typescript
// Parse both formats:
if (parsed.response) {
  // CF AI format: {"response": "Hello"}
  send({ type: 'content', text: parsed.response });
} else if (parsed.choices?.[0]?.delta?.content) {
  // OpenAI format (OpenRouter fallback)
  send({ type: 'content', text: parsed.choices[0].delta.content });
}
```

### No Function Calling

CF AI models **do not support the `tools` parameter**. Passing tools causes the model to output tool definitions as literal text content. Omit tools for CF AI calls; only pass them to OpenRouter.

### Available Free Models

| Alias | Full Model ID |
|-------|---------------|
| `llama-3.1-8b` | `@cf/meta/llama-3.1-8b-instruct` |
| `llama-3-8b` | `@cf/meta/llama-3-8b-instruct` |
| `mistral-7b` | `@cf/mistral/mistral-7b-instruct-v0.2` |
| `qwen-14b` | `@cf/qwen/qwen1.5-14b-chat-awq` |
| `gemma-2b` | `@cf/google/gemma-2b-it` |

### Model Naming Convention

CF AI models use two naming patterns:
- **`@cf/vendor/model-name`** — Cloudflare-hosted native models (run on CF's GPU fleet)
- **`vendor/model-name`** — Third-party models available on CF's platform (e.g. `minimax/m3`, `xai/grok-4.3`)

Both work with `ai.run()`. Check your Cloudflare dashboard → Workers AI → Models for the exact model IDs available on your account. Don't assume the generic list above — accounts may have different models enabled.

### Provider Fallback Pattern

```typescript
// Primary: CF AI (free, no key needed)
// Fallback: OpenRouter (paid, supports function calling)
const useOpenRouter = provider === 'openrouter' || 
  (!provider && env.OPENROUTER_API_KEY && provider !== 'cf');

if (useOpenRouter && env.OPENROUTER_API_KEY) {
  await streamOpenRouter(...);  // has tool support
} else {
  await streamCloudflareAI(...);  // free, no tools
}
```

## Wrangler Secrets for API Keys

Store API keys and credentials as **wrangler secrets**, not in D1 or KV. Secrets are encrypted at rest and injected as env vars at runtime.

```bash
echo -n "your-api-key" | wrangler secret put ALPACA_API_KEY
echo -n "your-secret" | wrangler secret put ALPACA_SECRET_KEY
```

**Why not D1?** D1 stores data as plaintext in SQL. Secrets belong in the Worker's encrypted env. D1 is for application data (settings, sessions, trades), not credentials.

**Credential resolution pattern** — check D1 first (user-configurable), fall back to env (wrangler secrets):
```typescript
let apiKey = env.ALPACA_API_KEY;  // from wrangler secret
if (env.DB) {
  try {
    const r = await env.DB.prepare(`SELECT value, metadata FROM settings WHERE key='alpaca'`).first();
    if (r) { apiKey = r.value as string; }
  } catch {}
}
```

## Deployment

See `references/deployment-patterns.md` for the full deployment guide including dedicated resource strategy, AI binding pattern, wrangler.json discipline, manual deploy pipeline, and verification checklist.

### Quick Deploy

```bash
# Initialize D1
wrangler d1 execute db-name --remote --file=schema.sql

# Create KV namespace
wrangler kv namespace create CACHE

# Store secrets
echo -n "key" | wrangler secret put API_KEY

# Deploy
npm run deploy
```

### Dedicated Resource Strategy

**Always create dedicated bindings per project.** Never share D1/KV/Durable Objects across unrelated Workers.

```bash
wrangler d1 create <project>-db          # Fresh D1 per project
wrangler kv namespace create <PROJECT>_CACHE  # Dedicated KV
# DO classes: use new_sqlite_classes for free plan
```

### Manual Deploy Pipeline (when CI/CD is broken)

```bash
npm install                    # required — dist/ won't exist without node_modules
npm run build                  # creates dist/ with Vite frontend assets
npx wrangler deploy            # uploads worker + static assets
```

**Pitfall**: `wrangler deploy` fails with `The directory specified by the "assets.directory" field does not exist` if `dist/` is missing. Always `npm run build` first.

### Deployment Pitfall: Default Assets Include node_modules (2026-09-20 verified)
`wrangler deploy` creates a default `wrangler.jsonc` with `assets: { directory: "." }` when it doesn't find an explicit `[assets]` config. This scans the repo root, including `node_modules/workerd/bin/workerd` (~127 MiB) → "Asset too large" error (max 25 MiB). Fix at root cause: (1) `.wranglerignore` excluding `node_modules/`, `.git/`, `.worktrees/`, `Desktop/`; (2) `[assets] directory = "./dist"` in `wrangler.toml`; (3) empty `dist/` directory present; (4) delete the `node_modules/workerd/bin/workerd` binary (it isn't tracked by git). Never rely on `.wranglerignore` alone — the default assets config ignores it.

### Verification After Deploy

1. `curl /api/status` returns 200
2. D1 tables exist: `wrangler d1 execute <db> --remote --command "SELECT name FROM sqlite_master WHERE type='table'"`
3. AI binding works: `/api/agent/status` shows `cloudflareAI: true`
4. No console errors on any page

## Frontend–Backend Response Shape Contract

API responses that wrap data in an object must be unwrapped by the frontend service layer. A common crash is calling `.find()` on a non-array:

```typescript
// API returns: { sessions: [], limit: 50, offset: 0 }
// WRONG — data is the whole object:
export async function getSessions(): Promise<ChatSession[]> {
  const { data } = await api.get<ChatSession[]>('/api/sessions');
  return data;  // CRASH: data is {sessions:[], ...}, not an array
}

// RIGHT — extract the array:
export async function getSessions(): Promise<ChatSession[]> {
  const { data } = await api.get<{ sessions: ChatSession[] }>('/api/sessions');
  return data.sessions ?? [];
}
```

**Rule**: Always verify the API response shape with a live `curl` before writing the frontend service function. `curl -s /api/endpoint | python3 -m json.tool` reveals the actual shape.

## Batch File Editing Pitfall

**Never use `sed` on TypeScript files that were read via `read_file`** — the `read_file` tool prepends line numbers (`1|content`), and writing them back corrupts the file. The `patch` tool handles this correctly. If sed is used for batch replacements, verify files after:

```bash
# Check for corruption (line number prefixes):
head -1 file.ts  # should NOT start with "1|" or "N|"

# Fix if corrupted:
sed -i 's/^[0-9]*|//' file.ts
```

## Testing with Hono

```typescript
import { describe, test, expect } from 'vitest';
import app from '../src/index';

const mockEnv = {
  TRADING_DB: { prepare: () => ({ bind: () => ({ first: async () => null, all: async () => ({ results: [] }), run: async () => ({ success: true }) }) }) },
  TRADING_CACHE: { get: async () => null, put: async () => {} },
};

async function request(path: string, options?: RequestInit) {
  const req = new Request(`https://worker.workers.dev${path}`, options);
  return app.fetch(req, mockEnv);
}

test('returns settings', async () => {
  const res = await request('/api/settings');
  expect(res.status).toBe(200);
});
```
