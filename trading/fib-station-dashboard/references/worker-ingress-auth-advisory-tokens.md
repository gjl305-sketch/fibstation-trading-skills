# Worker ingress auth (tokens) + advisory-token reads

## Missing worker tokens → 0/3 connected (not a dead Worker)

The three Worker links are skipped at startup when `.env` lacks
`CF_ALPACA{1,2,3}_WORKER_TOKEN`: `_build_agent_link_supervisor` prints a warning
and builds a bare supervisor, so `worker_ingress` shows `connected_workers: 0`
while the Workers themselves are fully healthy.

Diagnose 0/3 in one pass:
- `grep -c '^CF_ALPACA[123]_WORKER_TOKEN=' .env` → 0 means unconfigured.
- `curl -s -o /dev/null -w '%{http_code}' https://fib-alpaca-<n>-agent.gjl305.workers.dev/bridge`
  → 426 (WebSocket upgrade required) proves the worker is alive; the break is
  auth on the station side.

The status endpoint must report `state: unconfigured` (not `degraded`) when no
supervisor exists, so a missing-token config is not dressed up as a live
connection fault.

## Worker secrets are write-only — rotate to align

`wrangler secret list` shows NAMES, never values. To align a local token with
the workers' `BRIDGE_TOKEN`, rotate: generate one value
(`python -c "import secrets; print(secrets.token_urlsafe(32))"`), then
`echo "$VAL" | env -u CLOUDFLARE_API_TOKEN wrangler secret put BRIDGE_TOKEN --name fib-alpaca-<n>-agent`
for each desk, and append the same value as `CF_ALPACA{1,2,3}_WORKER_TOKEN` in
`.env`. Mid-rotation other bridge consumers break until `.env` matches.

## Cache contract: mirror = last-known state

`state/influx_snapshot_mirror.json` (mirror of InfluxSnapshotCache) keeps the
last Worker push per desk; `/api/data/desk-snapshots` serves it, so the
dashboard lazy-loads last-known state even while ingress is disconnected. Never
call an UNAVAILABLE panel a Worker failure until the mirror has no fresh entry.

## Advisory-token reads (two guards!)

`/api/data/desk-events`, `/api/data/desk-snapshots`, `/api/logs/search` accept
`X-Fib-Advisory-Token: <FIB_ADVISORY_LOCAL_TOKEN from .env>` as an alternative
to a browser session cookie; plain curl gets `403 local_session_required`.

When adding a protected read, patch BOTH guards: the do_GET handler check
(`not self._has_local_session() and not self._has_advisory_local_token()`) AND
the do_POST `local_token_routes` tuple (desk-report, telegram-snapshots, +
your route). Two separate blocks that look identical — replacing only one
leaves the other firing 403.

## Bridge owner daemon (Hermes-owned)

`bridge/adapters/hermes/ws_agent.py --owner hermes.overseer` dials
`ws://127.0.0.1:5002/ws/agent`; it is NOT started by the server and not in
Task Scheduler by default — start manually (pythonw background) or register a
logon task. Verify with `/api/bridge/ws/status` → `connected_owners:
["hermes.overseer"]`; empty owners with `server_ready: true` means the daemon
is down.
