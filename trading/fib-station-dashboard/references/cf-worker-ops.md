# CF Desk Worker Ops — ingress, crons, ledger, crash recovery

Operating the three Cloudflare desk workers (fib-alpaca-1/2/3-agent) that own ALL trading execution. The local Fib Station is UI/display + watchdog only; trading stays in the workers.

## Worker bridge-token wiring (station -> worker ingress)

- Station `_build_agent_link_supervisor()` builds one receive-only WS link per desk ONLY when `.env` has the matching token. Identity keys: `CF_ALPACA1_WORKER_TOKEN` / `CF_ALPACA2_WORKER_TOKEN` / `CF_ALPACA3_WORKER_TOKEN`.
- The value must equal the worker's `BRIDGE_TOKEN` secret (`wrangler secret put BRIDGE_TOKEN`). Worker secrets are WRITE-ONLY (no read API) — to restore a lost match, rotate: put one new token on all 3 workers AND write it to the 3 `.env` keys. Cannot guess the old value.
- When tokens are missing, the status endpoint now returns `state: "unconfigured"` + the builder warnings — treat `unconfigured` as a config gap, not a connection fault.
- Missing tokens symptom map: every dashboard panel UNAVAILABLE, `/api/ledger*` 503 `worker_ledger_ingress_required`, `/api/market/clock` 503 `desk_worker`, all `market_websockets` `not_started` — while `wrangler deployments list` and `curl <worker>/bridge` (HTTP 426 = WS-upgrade-required) prove the worker is fine.
- `wrangler deployments list` and all wrangler API calls on this box require OAuth: prepend `env -u CLOUDFLARE_API_TOKEN` — a stale env token shadows OAuth with `Invalid access token [code: 9109]`.

## Cron structure (per user spec, cascaded)

- alpaca-1: 2 crons (`* * * * *` stocks + `* * * * 6,7` crypto), cascade offset 0ms.
- alpaca-2: same 2 crons, offset 20000ms.
- alpaca-3: 1 cron (stocks only, `CRYPTO_ENABLED=false`), offset 40000ms.
- NEVER all at once: the 20s offsets keep rate limits and compute from throttling; the DO alarm re-arms itself on the interval.
- CF cron weekday quirk: `0` is INVALID (rejected as `invalid cron string`), `6` = Saturday, `7` = Sunday. Comma lists DO work when values are valid: `6,7` deploys fine, `0,6` fails. Probe each candidate with `wrangler deploy` to validate syntax.
- The crypto-cron detection regex in `scheduled()` must match the deployed weekday form — `/\* \* \* (6|7)(,|$)/` for `6,7`.

## Ledger pipeline (worker push -> station store)

- Worker `broadcastStationUpdate()` also pushes `ledger.snapshot` envelope every cycle: portfolio (equity, cash, positions w/ market_value + unrealized_pl) + today's trades from D1 `desk_trades`.
- Station side needs THREE parts or the endpoint 503s: (1) `ledger.snapshot` added to the WorkerIngress kind allowlist in `scripts/bridge/advisory/agent_link.py`; (2) an `on_ledger` callback wired into `WorkerIngress(...)` in the server's `_build_agent_link_supervisor`; (3) module-state store `_WORKER_LEDGERS` + `/api/ledger` + `/api/ledger/health` handlers.
- `/api/data/desk-snapshots` requires the advisory token (`FIB_ADVISORY_LOCAL_TOKEN` in `.env`, header `X-Fib-Advisory-Token`) — session-cookie-only gates 403 curls. Do_GET's `local_token_routes` allowlist had to include desk-events/desk-snapshots/logs/search or the lazy UI 403s even when the mirror has data.

## Crash recovery + alerting (no daemon, no Hermes deps)

- User rule: server is UI only; all trading lives in CF workers. Do NOT run a bridge/ws-agent daemon.
- On crash: supervisor relaunches fib-station and POSTs a crash alert. The alert path is the Hermes GATEWAY webhook (`hermes webhook subscribe crash-alert` → URL `http://localhost:8644/webhooks/crash-alert`, deliver telegram, chat `8219703246`) — this is sanctioned because it IS the gateway, not a Hermes binary dependency.
- Signature header is `X-Hub-Signature-256: sha256=<hex>` (NOT `X-Hermes-Signature` — that 401s). Compute HMAC in Python or .NET; plain `openssl dgst` from MSYS bash mangles the signature output and looks like a valid signature but 401s.
- `scripts/crash_recovery.py` is the standalone backup watchdog: probes fib-station (5000) + hermes gateway (8644)/health, relaunches whichever is down, max 3 retries / 60s cooldown, alerts via the same webhook on failure. Register as ONLOGON task `FibCrashRecovery` via `crash-recovery.task.xml` + `crash-recovery.vbs`, run with `schtasks /Run`.
- VBS launcher 800A03EA: the runner string must use the exact `shell.Run """ & py & """ -B """ ... """, 0, False` quadruple-quote pattern (same as fib-supervisor.vbs) — broken quote escaping OR a non-ASCII em-dash in a comment both trigger VBScript 800A03EA. No em-dashes in .vbs files.
- `schtasks /Create` with `/RL HIGHEST` fails from a non-elevated MSYS shell ("Access is denied") but the SAME registration from an already-elevated context succeeds. Prefer XML registration via `schtasks /Create /XML <task>.task.xml` when the task needs LeastPrivilege and runs wscript.
- Supervisor's own Telegram alert should read tokens itself from `.env` (Get-EnvValue) rather than calling `hermes` binaries — the supervisor must never depend on Hermes being up to page about Hermes being down.

## Model routing per desk (AI Gateway + Workers AI)

- alpaca-1: `@cf/zai-org/glm-5.3-flash` (CF-hosted, direct via AI binding).
- alpaca-2: `@cf/zai-org/glm-4.7-flash` (free tier).
- alpaca-3: `deepseek/deepseek-v4-flash-0731` via AI Gateway → OpenRouter (`LLM_PROVIDER=gateway`, `AI_GATEWAY_ID=jeremiah-ai-gateways`).
- cf-hosted models run on the FREE tier only for older models; `glm-5.3-flash` is paid (Workers Paid plan or prepaid AI Gateway credits). Do not promise 'free' for it.
- Think/decision-agent `getModel()`: return `ThinkModel` = a string id (Workers AI binding / `<provider>/<model>` slug via AI Gateway) or a constructed LanguageModel. For OpenRouter-through-gateway, `createOpenAI({ baseURL: "https://openrouter.ai/api/v1" })` wrapped in `createAiGateway({ binding: env.AI!.gateway(id) })` is the v4 provider relationship — do NOT use `@openrouter/ai-sdk-provider`'s `createOpenRouter` (it is a v3 LanguageModel and ai-gateway-provider expects v4; typecheck fails).
