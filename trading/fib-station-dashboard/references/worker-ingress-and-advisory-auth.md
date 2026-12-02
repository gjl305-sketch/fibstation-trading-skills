# Worker ingress, advisory auth & the local snapshot mirror

## Ingress 0/3 = missing .env tokens, not dead workers

- When `worker_ingress` shows `connected: 0 / expected: 3` with workers deployed,
  run `grep -c '^CF_ALPACA[123]_WORKER_TOKEN=' .env` FIRST. `_build_agent_link_supervisor()`
  silently skips a link whose token env var is absent, and the old status payload
  reported `degraded` from the static desk map even when no supervisor was ever
  built (now reports `state: unconfigured` + warnings when the supervisor is None).
- Workers are healthy if `curl https://fib-alpaca-N-agent.gjl305.workers.dev/bridge`
  returns HTTP 426 (WS upgrade required) and `wrangler deployments list` shows a
  recent version. 426 from a plain curl is the expected WS-only gate.
- Worker secrets are WRITE-ONLY: `wrangler secret list` shows names, never values.
  If the local `.env` token is lost, do NOT guess — rotate:
  `echo "$NEWTOK" | wrangler secret put BRIDGE_TOKEN --name fib-alpaca-N-agent` on
  ALL THREE workers, then put `CF_ALPACA1/2/3_WORKER_TOKEN=$NEWTOK` in `.env`.
  Both sides must match; the bridge handshake sends `x-desk-bridge-token` over
  `wss://<worker>.workers.dev/bridge` (built by `AgentLinkConfig.from_worker`).
- wrangler CLI on this box: a stale `CLOUDFLARE_API_TOKEN` in the env breaks every
  call (`Invalid access token 9109`). Use `env -u CLOUDFLARE_API_TOKEN wrangler ...`
  (OAuth) — never pass the env token.

## Advisory-token auth for dashboard cache reads

- The lazy dashboard reads (`/api/data/desk-snapshots`, `/api/data/desk-events`,
  `/api/logs/search`, `/api/data/telegram-snapshots`) accept a browser session
  cookie OR the advisory token: header `X-Fib-Advisory-Token` = value of
  `FIB_ADVISORY_LOCAL_TOKEN` in `.env`.
- `desk-snapshots` honors advisory explicitly; `desk-events` and `logs/search` also
  do now — each route has its OWN hardcoded gate, so when adding/reading a cache
  route check that route's guard accepts advisory, not just one sibling.
- Do NOT curl these without the token and conclude "backend broken": 403
  `local_session_required` from a cookie-less curl is the intended gate.

## Local last-known mirror (the "DB cache")

- `state/influx_snapshot_mirror.json` is the local mirror of the last worker pushes
  (one entry per desk). `InfluxSnapshotCache.latest()` → `_snapshot_cache_with_freshness()`
  serves it to `/api/data/desk-snapshots`.
- `InfluxSnapshotCache(None)` (settings None = any of FIB_INFLUX_URL/ORG/BUCKET/TOKEN
  missing) returns no data — the mirror is only read when settings exist.
- Mirror freshness lives in `mirrored_at`; panels show UNAVAILABLE / "awaiting Worker
  snapshots" while the cached payload is stale or absent.

## Restart flow (after server or .env edits)

- `taskkill /PID <pid> /F`, then re-check `netstat -ano | grep ':5000 .*LISTEN'` —
  the dead PID can linger for a couple seconds; wait and re-check before relaunch.
- Relaunch via terminal(background=true) with the same `pythonw.exe
  scripts/windows_fib_station_server.py` command; verify the listener and
  `/api/health` before declaring success.
- The server reads `_merged_env()` at startup only — env/.env edits require a restart.
- Supervisor note: `fib-supervisor.ps1` self-heals Fib only when it is actually
  running; a stale heartbeat file does not mean the supervisor is alive.
