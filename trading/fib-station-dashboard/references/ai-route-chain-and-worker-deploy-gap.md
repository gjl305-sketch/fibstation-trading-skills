# Fib Station AI route chain + what is actually deployed (verified 2026-09-10)

## AI route chain (Fibo / server chat)

`scripts/windows_fib_station_server.py` `_ai_routes()` is the single generator chain used by
`_openrouter_generate()` (5 call sites: chat, sentiment, backtest, market reasoning) and
`_agui_llm_reply()`:

1. **mimo** — MiMo token plan, `https://api.xiaomimimo.com/v1/chat/completions`, model
   `mimo-v2.5-pro` (`XIAOMI_BASE_URL` may end in `/responses`; strip it — chat hangs off `/v1`).
   Plain `mimo-v2.5` is a reasoning model and returns EMPTY content when the think budget
   truncates → counts as a failed route. Available ids come from `GET /v1/models`.
2. **omniroute** — local gateway `http://127.0.0.1:20128/v1` (only when the port is open).
   Accepts both `deepseek/deepseek-v4-flash` and `openrouter/deepseek/deepseek-v4-flash`.
3. **openrouter** — metered last. Returned **402 Payment Required** with credits exhausted
   (live 2026-09-10), which is exactly why it must never be first or alone.

Rules that matter:

- Any route failure falls through: transport error, HTTP 402/429/5xx, or empty completion.
- A total outage returns a PLAIN SENTENCE. It must never return an
  `{"action": "error"}` payload: `_chat_reply()` does `json.loads(reply)` and re-raises
  `ChatUnavailable` on `action == "error"`, which is how an OpenRouter 402 reached the dashboard chat.
- Route decisions append to `logs/fibo-chat-provider.log` (`served by <route> (<model>)`,
  `<route> failed: …`, `all routes exhausted`) — check it before assuming a provider works.
- Knobs: `FIBO_CHAT_MODEL_MIMO`, `FIBO_CHAT_MODEL_OMNIROUTE`, `FIBO_CHAT_MAX_TOKENS`,
  `FIBO_CHAT_CONTEXT_CHARS`, `XIAOMI_BASE_URL`. Health/429/circuit state records through
  `scripts/provider_fallback.py`.
- A code change here needs a SERVER RESTART to take effect (kill the uv `pythonw` child on
  port 5000, relaunch `scripts/start-fib-station.ps1` in the background — a foreground launch hangs).

## Deployed workers vs the repo (the packet-push gap)

The desk Workers in production do NOT match the local `desks/*/cloudflare` source. Fetch the
live bundle and grep it before claiming a Worker change is live:

```bash
T=$(grep -oE 'oauth_token = "[^"]+"' ~/.wrangler/config/default.toml | sed -E 's/.*"([^"]+)"/\1/')
curl -s -H "Authorization: Bearer $T" \
  "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/workers/services/fib-alpaca-1-agent/environments/production/content" \
  | grep -c 'packet\.push'
```

(`env -u CLOUDFLARE_API_TOKEN npx wrangler deployments list --name fib-alpaca-N-agent` gives
deploy timestamps; the `CLOUDFLARE_API_TOKEN` in `.env` is stale for this API and returns
`Authentication error 10000`, wrangler's stored OAuth token works.)

Measured 2026-09-10: last deploy of all three workers `2026-09-10 05:28 UTC`; deployed bundles
(7.66 MB) contain `packet.push` = 0, `SERVER_PACKET_PUSH` = 0, `strategySkillContext` = 0 while
`packet.response` / `Alpaca1Desk` / `CASCADE_OFFSET_MS` are present (so the fetch is real).
Consequence: the server's `_dispatch_preflight_packet_pushes()` → `link.send_protocol("packet.push", …)`
is a NO-OP against production, and the desks keep self-cycling on their own `alarm()`/`scheduled()`.

Deploy hazard: once that code IS deployed, `alarm()` and `scheduled()` return early whenever
`SERVER_PACKET_PUSH !== "false"` — the desks stop self-cycling and depend entirely on server
pushes landing. So: verify push delivery on ONE desk (alpaca-1) before the other two, and use
the `SERVER_PACKET_PUSH=false` worker var to revert without a redeploy.
