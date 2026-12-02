# Fib Station — OpenRouter wired from Hermes

Use when integrating **fib-station-main** (Express + Vite dashboard on port 3001) with the Hermes trading stack so `/api/agent/chat` and copilot routes use the **same OpenRouter key** as Hermes CLI, with correct provider, endpoint, and headers.

## Source of truth for API key

| Location | Field |
|----------|--------|
| `%LOCALAPPDATA%\hermes\.env` | `OPENROUTER_API_KEY` |
| Hermes `auth.json` | `env:OPENROUTER_API_KEY` (resolves to same `.env`) |

Do **not** log or print key values. Use masked diagnostics only.

## Runtime merge (TypeScript)

`src/server/hermesEnv.ts`:

- `mergeEnvWithHermes(env)` — reads Hermes `.env` when `OPENROUTER_API_KEY` missing or `MY_OPENROUTER_API_KEY`
- `HERMES_ROOT` — default `%LOCALAPPDATA%\hermes`; Docker: `/hermes-data` with read-only mount
- `HERMES_LLM_PROFILE` — optional; if profile `config.yaml` has `model.provider: openrouter`, uses profile `model.default` and `model.base_url`

`resolveLlmConfig()` in `llmProvider.ts` calls `mergeEnvWithHermes()` before building config.

## OpenRouter agent headers (required for 401 fix)

```http
Authorization: Bearer <OPENROUTER_API_KEY>
Content-Type: application/json
HTTP-Referer: <APP_URL>
X-OpenRouter-Title: Hermes Agent (Fib Station)
```

Endpoint: `https://openrouter.ai/api/v1/chat/completions` (base URL without trailing slash).

Default model when unset: `xiaomi/mimo-v2.5`. Explicit `LLM_PROVIDER=openrouter` for Fib even if `hermes-trading` profile uses `provider: gemini` for CLI gateway.

## Host sync script

```bash
cd fib-station-main
python scripts/sync_openrouter_from_hermes.py
# or
npm run sync:openrouter
```

Writes `OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL`, `LLM_PROVIDER`, `LLM_MODEL` into `fib-station/.env` without printing secrets.

## Docker Compose

`fib-station` service:

```yaml
environment:
  - HERMES_ROOT=/hermes-data
volumes:
  - C:/Users/germi/AppData/Local/hermes:/hermes-data:ro
```

Hermes bridge: `HERMES_BRIDGE_URL=http://hermes-bridge:8081` (not `127.0.0.1` inside container).

**Pitfall:** Duplicate `depends_on` blocks or volume lines accidentally nested under `depends_on` — validate with `docker compose config`.

## Verification

```bash
npm test   # includes hermesEnv + llmProvider tests
curl -s http://localhost:3001/api/health | jq '.openrouter'
```

Expect: `provider: "openrouter"`, `endpoint: "https://openrouter.ai/api/v1"`, masked `api_key`, `header_auth: "Authorization: Bearer <key>"`.

## Honcho embeddings (separate stack)

Honcho `docker-compose-honcho.yml` needs `EMBEDDING_MODEL_CONFIG__OVERRIDES__API_KEY` and `BASE_URL` on **api** and **deriver** — same OpenRouter key pattern, different env var names. See `docker-troubleshooting` → `references/honcho-docker-recovery.md`.

## vs Hermes CLI Headroom

CLI Hermes may route via Headroom (`model.base_url: http://localhost:8787/v1`). Fib Station agent chat uses **direct OpenRouter** unless you explicitly set `OPENROUTER_BASE_URL` to the proxy. Do not assume one routing path applies to both.