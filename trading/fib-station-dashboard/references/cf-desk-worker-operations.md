# CF Desk Worker Operations (ingress, model routing, crons, ledger)

Per-desk isolation is a user mandate: each of alpaca-1/2/3 owns its own worker,
wrangler.jsonc, env/vars/secrets, D1, Vectorize, scripts, crons. Never share
across desks, never hardcode a ticker/model per desk.

## Ingress wiring (station → 3 workers)

`_build_agent_link_supervisor()` (windows_fib_station_server.py) SKIPS a desk
link when `CF_ALPACA{1,2,3}_WORKER_TOKEN` is absent from `.env` — the health
endpoint then shows `degraded`/`unconfigured`, `connected_workers: 0`, and every
dashboard panel goes UNAVAILABLE (but the workers themselves are fine).

- The token must EQUAL that worker's `BRIDGE_TOKEN` secret. Secrets are
  write-only (cannot be read back): rotate by piping to all three and writing
  the same value into .env, then restart the station:
  `echo "$NEW" | env -u CLOUDFLARE_API_TOKEN wrangler secret put BRIDGE_TOKEN --name fib-alpaca-N-agent`
- Verify worker up WITHOUT a station: `curl https://fib-alpaca-N-agent...workers.dev/bridge`
  → HTTP 426 (WebSocket upgrade required) means reachable and correct.
  `env -u CLOUDFLARE_API_TOKEN wrangler deployments list` for deploy state.
- wrangler CLI on this box: a stale env `CLOUDFLARE_API_TOKEN` breaks every call
  (`Invalid access token 9109` / `Authentication error 10000`). Always run
  `env -u CLOUDFLARE_API_TOKEN wrangler ...` (OAuth).

## Advisory token for local cache reads

`/api/data/desk-snapshots`, `/api/data/desk-events`, `/api/logs/search` 403 a
plain curl. Pass `X-Fib-Advisory-Token: <FIB_ADVISORY_LOCAL_TOKEN>` for
non-session local reads (or seed a cookie via GET / first).

When ADDING any new local cache read route, patch TWO guards or it 403s:
1. `local_token_routes` tuple in do_POST (session allowlist);
2. the route's own guard in do_GET must accept `_has_advisory_local_token()`.
The two live in different functions — fixing only one leaves the other firing.

## Per-desk Think model routing (decision-agent.ts getModel)

`getModel()` returns `ThinkModel`: a bare string `@cf/...` routes via Workers
AI; a `LanguageModel` routes through `createAiGateway`. Gate on env var
`LLM_PROVIDER` (`gateway` vs default).

- Workers AI FREE tier only covers `@cf/...` models. `@cf/zai-org/glm-5.3-flash`
  is PAID (Workers Paid plan or prepaid AI Gateway credits). On OpenRouter the
  same model is `z-ai/glm-5.3-flash` (no `:free` variant — the free stealth
  listing is dead).
- AI Gateway binding path needs NO raw API token in the worker:
  `createAiGateway({ binding: this.env.AI.gateway((this.env.AI_GATEWAY_ID ?? "jeremiah-ai-gateways").trim()) })`.
- Do NOT use `ai-gateway-provider/providers/openrouter`: its
  `OpenRouterChatLanguageModel` is `specificationVersion v3` and ai-gateway
  accepts `LanguageModelV4` — typecheck fails. Use `createOpenAI` from
  `@ai-sdk/openai` with `baseURL: "https://openrouter.ai/api/v1"`; ai-gateway
  detects the provider by baseURL host and routes BYOK via the authorization
  header carrying `OPENROUTER_API_KEY`.
- `this.env.AI` is optional-typed → reference it as `this.env.AI!` or the
  typecheck errors `Object is possibly 'undefined'`.
- After any getModel change, `npm run typecheck` in the desk's cloudflare dir
  BEFORE `wrangler deploy` — the node_modules are per-desk, so a package added
  to alpaca-1 is NOT present in alpaca-2/3 until installed there too.

Known-good config: a1 `z-ai/glm-5.3-flash` + gateway; a2 `@cf/zai-org/glm-4.7-flash`
free Workers AI; a3 `deepseek/deepseek-v4-flash-0731` + gateway.

## Worker cron structure (user spec, deployed)

- Cascade: `CASCADE_OFFSET_MS` 0 / 20000 / 40000 (a1/a2/a3), interval 60000 —
  desks never run a cycle at the same second (rate-limit + compute headroom).
- Triggers: a1/a2 have TWO crons — `"* * * * *"` (stock every minute) and
  `"* * * * 6,7"` (crypto, weekend-only per user rule); a3 has ONE `"* * * * *"`
  stock-only (`CRYPTO_ENABLED: "false"`).
- CF cron weekday quirk: `0,6` is REJECTED with `invalid cron string ... [code:
  10100]`; `0` is an invalid weekday. Use `6,7` (Sat=6, Sun=7). The worker's
  `isCryptoCron` regex must match `* * * * (6|7)` to arm the crypto cascade.
- `wrangler deploy` surfaces partial trigger failures with the exact invalid
  string; the raw schedules PUT API is not usable (10026 body parse) — wrangler
  owns trigger deployment.

### Crypto execution spec (weekend crons only)

Crypto runs on the SAME desk workers but with a different order style and
cadence — gate on the cron weekday, not a separate binary:

- CLOCKS: crypto alarm cadence `CRYPTO_CADENCE_S=45` (stocks stay 60s) —
  `alarm()` must re-arm 45s when the cycle detected a crypto cron. Stocks and
  crypto must never share one DO alarm slot: the stock arm cancels the crypto
  alarm, so make the stock arm a no-op on weekends.
- ORDERS: entry = MARKET order (`type: "market"`, `market_entry: true`, no
  limit price), then AFTER fill confirmation place BOTH:
  - stop-limit 3% below entry (`CRYPTO_STOP_PCT=0.03`, stop-limit type, limit
    price = stop price so it fills IF TOUCHED),
  - take-profit LIMIT 9% above entry (`CRYPTO_TARGET_PCT=0.09`).
  No brackets, no trailing stops for crypto. Alpaca rejects bracket/oco on
  crypto pairs (422) — two independent orders are mandatory.
- ROTATION: rank-exit dominates — sell when the pair falls out of the top-5;
  buy the new top-5 entrant.
- Crypto pair symbols (BTCUSD/ETHUSD/...) use the v1beta3 snapshot endpoint for
  discovery, never CoinGecko from the worker (egress blocked).
- Helpers live in `protected_order.ts`: `buildTargetLimitPayload` (TP limit),
  `buildStopPayload` (stop-limit), plus the `market_entry` intent flag.

## Ledger pipeline (D1 → station → UI)

`/api/ledger` returning 503 `worker_ledger_ingress_required` means the station
never received a ledger envelope — usually the agent_link kind allowlist, not
missing data.

- Worker side (in `broadcastStationUpdate`): query D1 `desk_trades` for today
  (`substr(ts,1,10) = ?`) and `broadcastPrivate("ledger.snapshot", {...})` with
  account, positions (+ market_value/unrealized_pl), trades, equity,
  portfolio_value, cash, generated_at.
- Station side: `WorkerIngress._handle_incoming` (agent_link.py) drops any kind
  NOT in its allowlist — add `"ledger.snapshot"`. Wire an explicit `on_ledger`
  callback through the WorkerIngress constructor → server `_WORKER_LEDGERS`
  dict → `/api/ledger` + `/api/ledger/health` replace the old 503 stubs.
- Verify: `curl /api/ledger` shows `state: available` with all three desks;
  `/api/ledger/health` 200.

## Crash → alert → relaunch (user mandate)

User expects: server crash → Hermes/Telegram alerted directly AND the overseer
relaunches the server + ALL websockets (station + worker links + Hermes bridge
owner), never a silent gap.

- `fib-supervisor.ps1` supervises `fib-station` (server, port 5000) and
  `hermes-bridge` (Kind=agent, `bridge/adapters/hermes/ws_agent.py --owner
  hermes.overseer`) — the bridge is a SEPARATE process dialing
  `ws://127.0.0.1:5002/ws/agent`, NOT spawned by the station. If it is not
  registered (Task Scheduler / supervisor service), it dies between boots and
  `/api/bridge/ws/status` shows `connected_owners: []` — register it, don't
  just restart it manually.
- `Notify-Telegram` helper fires on `[dead] relaunching` and `[parked]` using
  TELEGRAM_BOT_TOKEN + TELEGRAM_HOME_CHANNEL.

## Editing the large CRLF server file safely

`windows_fib_station_server.py` is ~190KB CRLF. The fuzzy patch tool mangles
indentation and misses CRLF blocks (reports success while bytes unchanged).
Deterministic path: read bytes, decode, normalize `\r\n`→`\n`, assert the old
block appears EXACTLY once, replace, restore `\r\n`, write bytes,
`py_compile.compile(doraise=True)`. Never fight the fuzzy matcher more than
once on this file.
