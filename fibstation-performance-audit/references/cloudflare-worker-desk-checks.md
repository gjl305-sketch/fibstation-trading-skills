# Cloudflare worker desk checks (alpaca-1/2/3)

Use when asked about the CF desk agents' health or performance and the Fly
journal endpoints are not the right source. Everything here is read-only.

## Auth first

Wrangler OAuth lives in `~/.wrangler/config/default.toml`. A stale
`CLOUDFLARE_API_TOKEN` env var overrides it and breaks auth — always unset it:

```bash
env -u CLOUDFLARE_API_TOKEN wrangler whoami
```

Run wrangler from each desk's `cloudflare/` dir so the local `wrangler.jsonc`
supplies the right database/binding names.

## Reach the data, not the public host

`fib-alpaca-N-agent.gjl305.workers.dev` can return HTTP 403 error 1010 from a
residential LAN. Cloudflare Access service-token headers do NOT bypass this.
Do not conclude the worker is down from a 1010.

Authoritative sources through the authenticated API:

- **Deployment recency** (proves the worker is still being updated):
  `env -u CLOUDFLARE_API_TOKEN wrangler deployments list`.
- **D1 trades/decisions/events**:
  `env -u CLOUDFLARE_API_TOKEN wrangler d1 execute fib-alpaca-N-db --remote --json --command "SELECT ..."`.
  Adapters wrap this because `--json` returns a list whose first element holds
  `results`.
- **Live cycling**: `wrangler tail fib-alpaca-N-agent --format json`. One cadence
  is ~60s; a 12-second tail showing no frames proves nothing.

D1 schema common to all three desks: `desk_trades`, `desk_decisions`,
`desk_events`, `desk_daily_logs`, `desk_state_mirror`, `desk_archive_events`.
Useful reads: `GROUP BY state` on `desk_trades`; `GROUP BY kind` on
`desk_events`; `MAX(ts)` to bound history (but see pitfall below).

## Critical pitfall: D1 recency is not liveness

Checkpoints and scans stream over the bridge (`LOCAL_ONLY_STATE_KEYS`) instead
of being written to D1. Quiet D1 tables with a last write weeks old are EXPECTED
and do not mean the desks stopped. Confirm liveness with deployment timestamps,
`wrangler tail`, or bridge/health endpoints. If the user asserts a desk is active
and D1 looks stale, the D1 inference is wrong — say so and switch sources.

## GitHub side

Repos: `fibstation-equities` (hub) and `fibstation-desk-alpaca-1/2/3`.
`gh api repos/gjl305-sketch/<repo>/commits?per_page=6` and
`gh api repos/gjl305-sketch/<repo>/issues?state=open` give current state. Cluster
fixes across the three desk repos to spot which desk is missing a patch (e.g.
session-rotation and fractional-preservation fixes landing on all three).
