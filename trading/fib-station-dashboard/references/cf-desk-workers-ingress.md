# CF Desk Workers: ingress, auth, cron, model routing, alerts

Class-level rules for the Cloudflare desk-worker stack feeding Fib Station. Fib
Station is the **display/UI layer only** — ALL trading/execution lives in the CF
workers (alpaca-1/2/3). Never build a local broker path; the server consumes
worker broadcasts for the UI and ledger.

## Worker ingress token wiring (root cause of "all panels UNAVAILABLE")

Station ↔ worker WS links are built at startup from `.env`:
`CF_ALPACA1_WORKER_TOKEN` / `CF_ALPACA2_WORKER_TOKEN` / `CF_ALPACA3_WORKER_TOKEN`.
Each must equal that worker's `BRIDGE_TOKEN` secret. When missing, links are
skipped silently and status reports `expected_workers: 3, connected: 0` while the
workers themselves are healthy.

Diagnosis ladder:
1. `grep -c '^CF_ALPACA[123]_WORKER_TOKEN=' .env` — 0 = unconfigured, not a dead worker.
2. `curl https://fib-alpaca-N-agent.gjl305.workers.dev/bridge` → HTTP 426 = worker alive (WS upgrade required).
3. `wrangler deployments list` proves deployed code; `wrangler secret list` proves BRIDGE_TOKEN exists.

Worker secrets are **write-only** (Cloudflare secret API has no read). If the
value is unknown, rotate: generate one token, `wrangler secret put BRIDGE_TOKEN`
on all workers, write the same value to all three `.env` keys. Any open bridge
consumers break mid-rotation until `.env` matches.

## wrangler CLI auth

A stale `CLOUDFLARE_API_TOKEN` in the environment breaks every call
(`Invalid access token [code: 9109]` / `Authentication error`). The working
pattern on this box is OAuth: always run `env -u CLOUDFLARE_API_TOKEN wrangler ...`.
Never pass the env token.

## CF cron weekday quirk

Cloudflare rejects `0` as a weekday in cron (`invalid cron string`), and rejects
many forms that other cron parsers accept. Verified valid for Sat+Sun:
`* * * * 6,7` (6=Saturday, 7=Sunday). Do NOT write `* * * * 0,6` — deploy
partially fails ("triggers only partially updated") and the crypto cron never lands.

## Per-desk model routing (@cloudflare/think getModel)

`Think.getModel(): ThinkModel` accepts either a string or a `LanguageModel`:
- String `@cf/...` → Workers AI binding directly (free tier where model allows).
- String `provider/model` → CF AI Gateway (needs gateway/dashboard config).
- `LanguageModel` → wrap in `createAiGateway({ binding: env.AI.gateway(id) })`
  to route any AI SDK provider through the gateway universal endpoint.

The OpenRouter path that typechecks: `createOpenAI({ apiKey, baseURL:
"https://openrouter.ai/api/v1" })(model)` inside `createAiGateway(...)` — the
`@ai-sdk/openai` provider is LanguageModel **v4**. Do NOT use
`ai-gateway-provider/providers/openrouter` (its provider is v3 and fails the
`LanguageModelV4` type). Provider is auto-detected by the baseURL host
(`openrouter.ai/api` → openrouter), auth header carries the BYOK key.

Workers AI billing: GLM-5.3-flash is NOT free (`@cf/zai-org/glm-5.3-flash` needs
Workers Paid or AI Gateway credits). GLM-4.7-flash is the free Workers AI tier.

## Ledger path (portfolio + trades for the UI)

Worker runCycle broadcasts `ledger.snapshot` (account + positions + today's D1
`desk_trades`) every cycle; the station stores per-desk in `_WORKER_LEDGERS` and
serves `/api/ledger` + `/api/ledger/health`. Broker is gospel; D1 is memory;
when they disagree broker wins and the desk halts.

Advisory-token auth: `/api/data/desk-snapshots`, `/api/data/desk-events`,
`/api/logs/search`, `/api/data/telegram-snapshots` accept the local advisory
token (`X-Fib-Advisory-Token` header, `FIB_ADVISORY_LOCAL_TOKEN` in .env) in
do_GET; the do_POST `local_token_routes` tuple must list every advisory-read
route or the UI gets 403 without a browser session.

## Crash alerts: direct Telegram, zero Hermes dependencies

Fib supervisor (`scripts/fib-supervisor.ps1`) owns restarts and alerting. On
dead/park it relaunches fib-station and POSTs to `api.telegram.org` directly.
Standing user rule: **never** wire alerts through Hermes components — no Hermes
webhook (`hermes webhook subscribe` needs the gateway + `~/.hermes` config), no
`ws_agent.py` daemon, no `local_token_routes`-dependencies. The supervisor reads
`.env` itself (TELEGRAM_BOT_TOKEN / TELEGRAM_HOME_CHANNEL). Verified sendMessage
returns `{"ok":true}`.

Note: `Get-EnvValue` parsing and `Invoke-RestMethod` are the only bits needed;
there is no bridge/daemon in the persistence story — trading keeps running in CF
workers whether or not the local display server is up.

## HMAC verification on Windows/MSYS

Verify webhook/HMAC signatures with **Python** (`hmac.new(secret, payload,
sha256).hexdigest()`), not `openssl dgst -sha256 -hmac` in git-bash — the
MSYS openssl prints `SHA2-256(stdin)=` prefixed output and the parsed hex
diverges from what the server computes, producing false 401s. When a signature
check fails, compute the expected value in Python before blaming the server.
