# External Dashboard Integration Pattern

How to wire an external dashboard/app (e.g. Google AI Studio / fib-station app) to live Hermes trading data without building redundant infrastructure.

## Golden Rule: Use Existing Infra First

**DO NOT** build a separate data pipeline or middleware layer. The Hermes system already has:
- `trade_outcomes.json` — all closed trades with P&L, timing, scanner attribution
- `logs/decision_log.jsonl` — every scan/entry/exit decision with reasoning
- Alpaca MCP — real-time account, positions, orders
- Dashboard v3 — port 8767 with live agent views

## Architecture

```
External Dashboard (port 3000/3001, e.g. fib-station)
    ↓  /api/hermes/* proxy routes in Express server
Hermes Bridge (Python, port 8081) ← sidecar, reads local files + Alpaca REST
    ↓  reads trade_outcomes.json, decision_log.jsonl under HERMES_ROOT
Hermes Trading System
```

### The Bridge (hermes-bridge.py)

A lightweight Python HTTP server (stdlib `http.server`, no pip deps needed) that:
- Reads `trade_outcomes.json` for aggregated stats (win rate, total P&L, top scanner)
- Reads `logs/decision_log.jsonl` for live scanner news feed
- Calls Alpaca via `urllib.request` (preferred over SDK — see hermes-trading-architecture SKILL)
- Falls back gracefully when Alpaca API is unavailable

**DO NOT** bridge Moomoo data through this — Moomoo OpenD is port 11111 and needs its SDK.

### The Proxy (server.ts)

Add to the existing Express server (NOT a second server):

```typescript
const HERMES_BRIDGE = process.env.HERMES_BRIDGE_URL || 'http://127.0.0.1:8081';
```

Proxy GET and POST `/api/hermes/*` (including settings). Node 18+ global `fetch`.

**Docker:** Inside the fib container, `HERMES_BRIDGE_URL` must be `http://hermes-bridge:8081`, not localhost.

### LLM layer (OpenRouter default)

Do not exit the process when `GEMINI_API_KEY` is unset. Hermes stack uses OpenRouter:

- `LLM_PROVIDER=openrouter` (default), `OPENROUTER_API_KEY`, `LLM_MODEL`
- `Authorization: Bearer <key>` on `https://openrouter.ai/api/v1/chat/completions`
- Optional `LLM_PROVIDER=gemini` + `GEMINI_API_KEY`

Full Fib recipe: `references/fib-station-openrouter-docker.md`

### The Startup

Run the bridge as a background process or compose service:

```bash
python hermes-bridge.py --port 8081 &
```

Or `hermes-bridge` service in `docker-compose.yml` with `HERMES_ROOT` volume mount.

## Key Endpoints

| Endpoint | Returns | Backend |
|----------|---------|---------|
| `/api/hermes/stats` | Aggregated trade stats (WR, P&L, counts) | `trade_outcomes.json` |
| `/api/hermes/news-feed` | Scanner results as news items | `decision_log.jsonl` |
| `/api/hermes/account` | Alpaca account (equity, cash, BP) | Alpaca REST |
| `/api/hermes/positions` | Open positions | Alpaca REST |
| `/api/hermes/agents` | Hermes agents definition | Static / mapped |
| `/api/hermes/trades` | Recent closed trades | `trade_outcomes.json` |
| `/api/hermes/decision-log` | Recent decision log entries | `decision_log.jsonl` |
| `/api/hermes/settings` | GET/POST keys stored in `HERMES_ROOT/settings.json` | Bridge file |

## Frontend: Replace Simulated Data

1. **Agents card**: Replace hardcoded mock agents with real Hermes agents
2. **News feed**: Pull from `/api/hermes/news-feed` first, fallback to simulated
3. **Account stats**: Pull from `/api/hermes/stats` + `/api/hermes/account` on mount via `useEffect`
4. **Always fall back**: If bridge is down, the dashboard still works with default data
5. **Settings modal**: Use `OPENROUTER_API_KEY` / `LLM_MODEL`, not Gemini-only fields

## Pitfalls

- **Bridge scanner route typo**: `self._send_json({"scan": scan})` — trailing comma after the call makes a no-op tuple expression in Python.
- **API keys**: Bridge uses `HERMES_ROOT/config.yaml` and `settings.json` — align with Hermes, not a parallel secret store.
- **Don't proxy through the bridge what dashboard v3 already exposes** on port 8767 unless fib-station needs a shape v3 doesn't provide.
- **Startup ordering**: Bridge must be reachable before initial frontend fetch; in Docker use `depends_on: hermes-bridge`.

See also: `references/fib-station-openrouter-docker.md` (OpenRouter headers, compose, TDD invariants).