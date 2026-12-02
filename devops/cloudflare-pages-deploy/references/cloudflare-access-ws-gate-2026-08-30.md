# Cloudflare Access (Zero Trust) gates Worker WebSocket handshakes — HTTP 302

## Symptom (verified 2026-08-30 on `fib-alpaca-{1,2,3}-agent.gjl305.workers.dev`)

A local process dialing `wss://<worker>/bridge` (or any Worker path) gets:

```
InvalidStatus: server rejected WebSocket connection: HTTP 302
```

Plain curl agrees — 302 with an empty fallback `redirect_url`:

```
GET / -> 302 (redirect_url empty)
WS upgrade /bridge -> 302
```

## Root cause

NOT the Worker code and NOT the client. The Worker is behind **Cloudflare
Access (Zero Trust)**. Access intercepts the request BEFORE the Worker sees it
and returns a login redirect. Evidence in response headers:

```
HTTP/1.1 302 Found
Www-Authenticate: Cloudflare-Access resource_metadata="https://<worker>/.well-known/cloudflare-access-protected-resource/bridge"
Set-Cookie: CF_AppSession=...; HttpOnly
Location: https://<team>.cloudflareaccess.com/cdn-cgi/access/login/<worker>?kid=...&redirect_url=%2Fbridge
Server: cloudflare
```

The app-level `x-desk-bridge-token` header is never evaluated because Access
intercepts the socket first.

## Fix: Cloudflare Access Service Token

Create a service token in Zero Trust (Access → Service Auth → Service Tokens).
Every WS/HTTP client must send BOTH headers:

```
CF-Access-Client-Id: <client-id>
CF-Access-Client-Secret: <client-secret>
```

`websockets.sync.client.connect(uri, additional_headers={...})` supports this.

Alternative: exempt the protected path (e.g. `/bridge`) in the Access policy
for that Worker.

## Diagnostic routine

```bash
curl -s -i https://<worker>/bridge | head -20
```

- `Www-Authenticate: Cloudflare-Access` + `Location: ...cloudflareaccess.com/...`
  → Access gate, add service-token headers.
- Any other 302 with no Access headers → route mismatch or Worker-level redirect.

## Local bridge pattern (standalone, no Hermes deps)

Built 2026-08-30 as `scripts/agent_bridge_loop.py` in
trading-system-overhaul-2026-07-23 — a 2-way broadcast loop connecting the
local Fib Station WS hub (`ws://127.0.0.1:5002`, the `BridgeWsServer` from
`bridge/adapters/ws_server.py`) to every CF desk Worker `/bridge`.

Key points:

- Imports NO Hermes modules and reads NO Hermes env files — desk URLs/tokens
  come from CLI (`--desk identity:broker:wss://url:token`) or
  `config/agent-bridge.json` (values only).
- One outbound `BridgeHubClient` per desk with headers from `DeskConfig.headers()`:
  `x-desk-bridge-token` always; `CF-Access-Client-Id`/`Secret` when configured.
- Relays both directions: worker → hub, hub → all workers; per-worker reconnect
  with exponential backoff.
- Spec parsing pitfall: split `identity:broker:wss://host/bridge:TOKEN` on the
  FIRST two colons (partition), then `rpartition(':')` the remainder so a token
  containing colons cannot corrupt the URL.

## Related server-side wiring (windows_fib_station_server.py)

- `_WORKER_INGRESS_DESKS` (line ~635) defines 3 identities with env keys
  `CF_ALPACA{1,2,3}_WORKER_URL` and `CF_ALPACA{1,2,3}_WORKER_TOKEN`.
- `WorkerIngress` (scripts/bridge/advisory/agent_link.py) opens the outbound
  WS with `x-desk-bridge-token` and publishes received envelopes into the
  local hub. If the token env is empty the link is SKIPPED with a warning
  (`worker ingress unavailable: <TOKEN_ENV> is missing`) — not an error, and
  the dashboard then shows workers degraded. Check env BEFORE assuming WS
  failure.
- `BridgeWsServer` on port 5002 (`/ws/agent`, `/ws/desks`, `/ws/agents`) is
  the local 2-way broadcast loop; each connection registers as an owner in
  `BridgeWsHub`.

## Access-token key inventory (names only, no secrets)

As of 2026-08-30 the repo `.env` has the per-desk WORKER_TOKEN set (64-char)
but NO Cloudflare Access service-token key — exactly why all three desk
`/bridge` handshakes return 302. The fix requires Access service-token
credentials: either into `config/agent-bridge.json` or env, then presenting
the two CF-Access headers.
