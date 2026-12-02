# Fib Station Session Learnings (2026-08-02)

## 9. _merged_env() must override inherited os.environ (CRITICAL)

The `_merged_env()` function in `windows_fib_station_server.py` loads `.env`
files from both `PROJECT_ROOT/.env` and `HERMES_ROOT/.env`. The original code
used `merged.setdefault(key, value)` which means **keys already in
`os.environ` (inherited from the parent process) are never overridden**.

This causes silent failures when:
- The Hermes gateway process has old env vars in its environment
- A different .env file at HERMES_ROOT has stale keys
- You change .env but the parent shell still has old values

**Fix:** Always use direct assignment:
```python
def _merged_env() -> dict[str, str]:
    merged = dict(os.environ)
    for env_file in (PROJECT_ROOT / ".env", HERMES_ROOT / ".env"):
        parsed = _parse_dotenv(env_file)
        for key, value in parsed.items():
            merged[key] = value  # NOT setdefault — .env always wins
    for key, value in merged.items():
        os.environ[key] = value
    return merged
```

**Verification:** After changing .env keys, restart the server AND verify:
```bash
curl -s http://127.0.0.1:5000/api/hermes/alpaca-2/account | python -m json.tool
# Should show equity/cash, NOT "HTTP Error 401: Unauthorized"
```

## 10. Dual paper account setup

Both Alpaca accounts use PAPER keys (PK prefix). Never use live keys (AK prefix).

| Account | Keys | Purpose | Crypto |
|---------|------|---------|--------|
| hermes-trading | PK7I... | Stocks (primary) | None |
| hermes-trading-2 | PK36... | Stocks + Crypto | ACTIVE |

**Environment variables:**
```bash
# Account 1 (hermes-trading)
ALPACA_API_KEY=PK7I...
ALPACA_SECRET_KEY=5a1L...

# Account 2 (hermes-trading-2)
ALPACA_LIVE_DATA_API_KEY=PK36...
ALPACA_LIVE_DATA_SECRET_KEY=F17U...
ALPACA_2_PAPER=1
```

**IMPORTANT:** When changing keys, update BOTH files:
1. `PROJECT_ROOT/.env` (trading-system-overhaul directory)
2. `HERMES_ROOT/.env` (`~/AppData/Local/hermes/.env`)

The server reads BOTH, and HERMES_ROOT/.env can override PROJECT_ROOT/.env
if the `_merged_env()` function uses `setdefault()`.

## 11. /api/smoke — health check endpoint

`GET /api/smoke` runs 13 health checks:
- Port checks: Fib Station (5000), OpenD (11111), Honcho API (8000), OmniRoute (20128)
- Docker containers: germi-api-1, germi-deriver-1, germi-redis-1, germi-database-1, omniroute
- Alpaca API connectivity
- Crypto bars (BTC)
- Stream status (6 live = all healthy)

Response:
```json
{
  "fib_station": true,
  "opend": true,
  "honcho_api": true,
  "omniroute": true,
  "docker:germi-api-1": true,
  "docker:germi-deriver-1": true,
  "docker:germi-redis-1": true,
  "docker:germi-database-1": true,
  "docker:omniroute": true,
  "alpaca_api": true,
  "crypto_bars": true,
  "streams_live": 6,
  "streams_total": 6,
  "summary": "13/13 checks passed",
  "healthy": true
}
```

## 12. Watchdog script

`scripts/watchdog.py` monitors 6 services every 30 seconds:
- Fib Station (port 5000) — restart via pythonw.exe
- Moomoo OpenD (port 11111) — restart via moomoo_OpenD.exe
- Honcho API (docker: germi-api-1)
- Honcho Deriver (docker: germi-deriver-1)
- Honcho Redis (docker: germi-redis-1)
- Honcho Database (docker: germi-database-1)

Logs to `~/AppData/Local/hermes/logs/watchdog.log` (5MB rotation).
Enforces cooldown per service to prevent restart loops.

## 13. UI hermes-trading-2 card wiring

The `loadAgents()` function in `index.html` needs a dedicated handler for
`hermes-trading-2`. Without it, the card falls into the generic `else`
block and shows $0 balance.

```javascript
} else if (a.id === 'hermes-trading-2') {
  const a2Ok = alpaca2Account && !alpaca2Account.error;
  const a2Equity = a2Ok ? parseFloat(alpaca2Account.equity || 0) : 0;
  const a2DayPnl = a2Equity - (a2Ok ? parseFloat(alpaca2Account.last_equity || a2Equity) : 0);
  Object.assign(patch, {
    balance: a2Equity, pnl: a2DayPnl,
    status: a2Ok ? 'Active' : 'Idle',
    cryptoStatus: a2Ok ? alpaca2Account.crypto_status : 'UNAVAILABLE',
  });
}
```

The fetch call must be added to the `Promise.all` in `loadAgents()`:
```javascript
const [agentsRes, account, tg, tradesRes, moomooAcct, tradeLogRes, alpaca2Account] = await Promise.all([
  this.api('/api/hermes/agents'),
  this.api('/api/hermes/account'),
  this.api('/api/hermes/telegram-status'),
  this.api('/api/hermes/trades?limit=200'),
  this.api('/api/hermes/moomoo/account'),
  this.api('/api/ledger?limit=500'),
  this.api('/api/hermes/alpaca-2/account')
]);
```

## 14. MCP tools consolidated into server

All 21 MCP tools are built into `windows_fib_station_server.py` — no
external MCP server processes needed. Tools are served via:
- SSE: `GET /mcp` (MCP SSE transport)
- JSON-RPC: `POST /mcp/messages` (tool calls)

Tool categories:
- Health & System: health, streams, time
- Alpaca Stocks: alpaca_account, alpaca_positions, alpaca_orders, alpaca_bars, alpaca_clock
- Alpaca Crypto: alpaca2_account, alpaca2_positions, alpaca2_orders, crypto_bars
- Moomoo: moomoo_account, moomoo_positions, moomoo_quote
- Scanner & Market: scanner, premarket_rank, movers
- Portfolio: stats, trades, ledger
