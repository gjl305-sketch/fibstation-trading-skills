# Fib Station + Docker + OpenRouter (2026-07-04)

Session-verified pattern for wiring **fib-station** (Vite + Express) to Hermes without Gemini lock-in.

## LLM: OpenRouter (align with Hermes)

Google AI Studio / `GEMINI_API_KEY`-only apps fail when the stack uses OpenRouter via Headroom.

**Env (Fib `.env` or compose):**

```env
LLM_PROVIDER=openrouter
OPENROUTER_API_KEY=<same sk-or-v1 as Hermes config.yaml / Honcho compose>
LLM_MODEL=xiaomi/mimo-v2-flash
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
APP_URL=http://localhost:3001
```

**Required HTTP headers** on `POST https://openrouter.ai/api/v1/chat/completions`:

- `Authorization: Bearer <OPENROUTER_API_KEY>`
- `Content-Type: application/json`
- `HTTP-Referer: <APP_URL>` (optional but recommended)

Missing `Authorization` → OpenRouter **401** (not a Gemini key problem).

**Optional Gemini:** `LLM_PROVIDER=gemini` + `GEMINI_API_KEY` only when explicitly chosen.

## Docker: bridge URL inside containers

`127.0.0.1:8081` from inside the **fib-station** container points at the container itself, not the host.

```yaml
services:
  fib-station:
    environment:
      - HERMES_BRIDGE_URL=http://hermes-bridge:8081
    depends_on:
      - hermes-bridge

  hermes-bridge:
    environment:
      - HERMES_ROOT=/hermes-data
    volumes:
      - C:/Users/<user>/AppData/Local/hermes:/hermes-data:ro
```

Bare-metal dev: `HERMES_BRIDGE_URL=http://127.0.0.1:8081`.

## Express proxy pattern

- Use `hermesBridgeBaseUrl(process.env)` — never hardcode localhost in shared server code.
- Proxy `GET/POST /api/hermes/*` to bridge; return 503 with `bridge_url` when unreachable.
- Settings UI: persist keys via bridge `POST /api/hermes/settings` → `HERMES_ROOT/settings.json`.

## TDD invariants (fib-station `npm test`)

Lock these in tests so regressions fail CI:

1. `buildOpenRouterHeaders()` includes `Bearer` token.
2. `docker-compose.yml` contains `hermes-bridge:8081` and `OPENROUTER_API_KEY`.
3. Honcho compose: `EMBEDDING_MODEL_CONFIG__OVERRIDES__API_KEY` on **both** `api` and `deriver` blocks.

**Compose test pitfall:** Do not `split('deriver:')` on YAML — matches `honcho-deriver:latest`. Use `indexOf('\n  deriver:\n')` instead.

## Restart checklist

```powershell
docker compose -f C:\Users\germi\docker-compose-honcho.yml up -d api deriver
cd C:\Users\germi\OneDrive\Desktop\fib-station-main
docker compose down && docker compose up -d --build
curl http://127.0.0.1:8081/api/hermes/health
curl http://127.0.0.1:3001/api/health
```

After Fib rebuild, `/api/health` should report `llm_provider` and `hermes_bridge`.

## Bridge bug (scanner route)

`hermes-bridge.py` `/api/hermes/scanner` must not trailing-comma the handler body (`self._send_json({...})` not `(...),`).