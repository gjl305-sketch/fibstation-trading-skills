# Server Wedge + Overseer Monitoring — 2026-08-25

## Server Wedge Pattern

**Symptom**: Fib Station PID alive, port 5000 LISTENING, but `curl /api/health` returns HTTP 000 (timeout). CLOSE_WAIT connections pile up on port 5000. Supervisor crash-loops (58 restarts observed in one session).

**Root cause chain**:
1. Alpaca WebSocket streams drop (`ConnectionClosedError: sent 1011`)
2. DNS intermittently fails (`[Errno 11001] getaddrinfo failed`)
3. Server's async event loop gets stuck processing dead connections
4. Health endpoint times out because the server can't accept new requests

**Evidence from logs**:
- `logs/fib-supervisor.log`: `[wedged] unhealthy but 2 process(es) alive for 3 cycles - killing and relaunching`
- `logs/desk-agent-alpaca-1.log`: `[event] connect failed (TimeoutError), retry in 60s`
- `logs/fib-station-server.err.log`: `TimeoutError` in alpaca `trading/stream.py` → `websockets_legacy.connect`

**Fix sequence**:
1. Kill wedged PID: `taskkill /PID <pid> /F`
2. Wait 3s for TIME_WAIT ports to drain
3. Restart: `python scripts/windows_fib_station_server.py` or `start-fib-station.ps1`
4. Verify: `curl -s -o /dev/null -w "HTTP %{http_code}\n" http://127.0.0.1:5000/api/health --max-time 5` → 200

**Do NOT**: Keep restarting in a loop. The supervisor handles retries. If crash-loops >5 times, the issue is systemic.

## Alpaca-2 Key Mapping

The `alpaca-2` broker in `broker_adapters.py` (line 180) uses:
- `ALPACA_LIVE_DATA_API_KEY` (NOT `ALPACA_2_API_KEY`)
- `ALPACA_LIVE_DATA_SECRET_KEY` (NOT `ALPACA_2_SECRET_KEY`)

Both keys exist in the project-root `.env` and work correctly ($51,844 equity, ACTIVE status). The earlier "unauthorized" error was from using the wrong key name in manual curl commands.

## Overseer Monitoring Pattern

The overseer (default profile) must proactively check:
1. **Server health**: `curl http://127.0.0.1:5000/api/health`
2. **Positions without stops**: Alpaca REST `/v2/positions` + `/v2/orders?status=open`
3. **Agent errors**: `logs/desk-agent-alpaca-*.log` (connect failures, stream reconnects)
4. **Supervisor state**: `logs/fib-supervisor.state.json` (restart count)

**Monitor script**: `scripts/overseer_monitor.py` — checks all 4 areas, outputs concise report.
**Cron**: `fib-overseer-monitor` (every 15m, delivers to Telegram via `deliver: all`).

## Desk Agent Connection Failures

Both desk agents (alpaca-1, alpaca-2) hit intermittent:
- `getaddrinfo failed` — DNS resolution failures causing Alpaca API calls to fail
- `ConnectionClosedError` — WebSocket streams dropping, reconnecting with exponential backoff
- `ConnectionRefusedError` — when Fib Station is wedged/restarting

These are network-layer issues, not code bugs. The agents handle reconnection gracefully (exponential backoff 1s → 60s). No code fix needed — just monitoring.

## Dust Positions

Both Alpaca accounts had 12-17 crypto positions with qty `0.000000001` (effectively zero). These are residue from prior trades, not real exposure. No stop losses needed for dust. The guardian's `DUST_USD = 1.00` threshold correctly identifies these.
