# Fib Desk Worker D1/KV Integration (2026-08-30)

How the three `fib-alpaca-N-agent` CF desk Workers were wired with integrated D1/KV + live trading.

## Live verified state (2026-08-31)

- All 3 workers: `ENVIRONMENT=live`, `DRY_RUN=false`, `TRADING_ENABLED=true`, `TRADING_MODE=stock_crypto`
- `entry_permitted=true`, reason `trading_enabled`; session CLOSED outside RTH
- `/internal/snapshot` returns HTTP 200 (before deploy: HTTP 404 — deployed bundle predated the route; Fib Station `worker_ingress` was `parked after 5 failures`)
- Fib Station `/api/health`: `worker_ingress.state=connected`, `connected_workers=3/3`, snapshots_received ~27 each

## Resources (ZERO new — reused existing free-plan infra per user directive)

- D1: `hermes-agent-db` (id `fd5ade1c-bf01-481f-9c0c-d12a7fa44267`) — already existed with legacy tables (`trade_audit`, `bot_events`, `position_snapshots`, `_cf_KV`, …)
- KV: `KV_STORE` (id `7868263ec2024cf88cd2545909720b23`) — shared namespace, per-desk prefixed keys `desk:alpaca-N:checkpoint`, `desk:alpaca-N:recent_trades`
- Created tables: `desk_scans`, `desk_trades`, `desk_events` (schema in `desks/migrations/001_desk_tables.sql`)

## D1 schema (essential columns)

- `desk_scans(id, desk_id, cycle_id, ts, kind, symbol, price, change_bps, source, payload, created_at)`
- `desk_trades(id, desk_id, client_order_id, state, symbol, side, qty, limit_price, stop_loss_price, take_profit_price, strategy_id, cycle_id, reason, broker_order, received_at, ts, created_at)`
- `desk_events(id, desk_id, kind, ts, payload, created_at)`
- Indexes on `(ts)` and `(desk_id, ts)` per table.

## wrangler.jsonc additions (all 3 desks)

```jsonc
"vars": { "DESK_ID": "alpaca-N", "ENVIRONMENT": "live", "DRY_RUN": "false",
          "TRADING_ENABLED": "true", "TRADING_MODE": "stock_crypto", "TELEGRAM_ENABLED": "true" },
"d1_databases": [{ "binding": "DB", "database_name": "hermes-agent-db",
                    "database_id": "fd5ade1c-bf01-481f-9c0c-d12a7fa44267",
                    "migrations_dir": "../../migrations" }],
"kv_namespaces": [{ "binding": "KV", "id": "7868263ec2024cf88cd2545909720b23" }]
```

## Code changes (index.ts, identical per desk except deskId + class name)

1. `Env` gains `DB: D1Database`, `KV: KVNamespace`, `TRADING_ENABLED`, `TRADING_MODE`, `TELEGRAM_ENABLED`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USERS`, `TELEGRAM_HOME_CHANNEL`
2. `runCycle()` checkpoint: `entry_permitted = TRADING_ENABLED==="true" && DRY_RUN==="false" && ENVIRONMENT==="live" && !recovery`, reason `trading_enabled` / `trading_disabled`
3. `handleClientMessage` execution branch: DRY_RUN logs `DRY_RUN` state to D1 + Telegram; LIVE path calls `submitProtectedPaperOrder` then `logTrade(SUBMITTED)` + Telegram
4. **Crypto protective stops**: crypto cannot use bracket orders (Alpaca HTTP 422), so after a crypto entry, `armPendingCryptoStop` stores a pending stop in DO storage; `runCycle` calls `armPendingCryptoStops(snapshot)` which, once the broker position qty >= intent qty, submits a separate `stop_limit` via `buildStopPayload` and broadcasts `STOP_ARMED`
5. `logScan`/`logTrade`/`logEvent` write timestamped D1 rows; KV caches checkpoint + last 20 trades (`expirationTtl 86400`)
6. `notifyTelegram()` posts to `api.telegram.org` with bot token + `TELEGRAM_HOME_CHANNEL` || `TELEGRAM_ALLOWED_USERS`; fire-and-forget, never breaks the desk
7. `/status` now reports `trading_enabled`, `trading_mode`, `db`, `kv`, `telegram`; `/internal/snapshot` returns `recent_trades` from KV

## Verified Live Checks

```bash
curl -s https://fib-alpaca-N-agent.gjl305.workers.dev/status | python -m json.tool
# expect: environment "live", dry_run false, trading_enabled true, db/kv/telegram true,
#         entry_permitted true, reason "trading_enabled"

# D1 rows (wrangler)
(cd desks/alpaca-1/cloudflare && env -u CLOUDFLARE_API_TOKEN npx wrangler d1 execute hermes-agent-db --remote \
  --command="SELECT desk_id, count(*) n, MAX(ts) last_ts FROM desk_scans GROUP BY desk_id;")

# KV via direct API (wrangler kv key list printed [] — use API)
TOK=$(grep -oE 'oauth_token = "[^"]+"' ~/.wrangler/config/default.toml | cut -d'"' -f2)
curl -s "https://api.cloudflare.com/client/v4/accounts/$ACCT/storage/kv/namespaces/$NS/keys?limit=10" \
  -H "Authorization: Bearer $TOK"
```

## Known gap (2026-08-30)

`private_clients=0` on all desks — nothing currently pushes `execution.protected_order.intent` to `/bridge`. Workers execute + log + broadcast any intent they receive, but the local strategy layer (scalpers / Fib Station) must connect and send intents for autonomous entries.

## Pitfalls hit this session

- `wrangler d1 execute --file` with multi-statement file failed `no such column: ts`; pre-existing `desk_trades` (prior session) lacked `ts` column and `IF NOT EXISTS` silently kept it → DROP TABLE (after `count(*)` confirmed empty) + recreate
- D1 free plan caps at 10 databases; 3rd `d1 create` failed → deleted the 2 just-created, reused `hermes-agent-db` instead
- `wrangler kv key list` prints `[]` even when keys exist (direct API shows them)
- `CLOUDFLARE_API_TOKEN` env (`cfat_…`) was stale/invalid; OAuth token in `~/.wrangler/config/default.toml` (`cfoat_…`, full scopes) works — use `env -u CLOUDFLARE_API_TOKEN`
