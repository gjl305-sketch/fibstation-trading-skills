# Multi-Account UI Wiring (2026-08-02)

When adding a second broker account (e.g. `hermes-trading-2` / `alpaca-2`) to
the Fib Station dashboard, three layers must be wired or the card shows $0
with no data.

## 1. Server routes (GET)

Add dedicated REST routes in `_route_hermes()` for the second account.
Reuse the existing `_alpaca2_rest_config()` helper for auth:

```python
elif path == "/api/hermes/alpaca-2/account":
    try:
        self._send_json(_read_alpaca2_account())
    except Exception as exc:
        self._send_json({"error": str(exc)}, 503)
elif path == "/api/hermes/alpaca-2/positions":
    try:
        self._send_json(_read_alpaca2_positions())
    except Exception as exc:
        self._send_json({"error": str(exc)}, 503)
elif path == "/api/hermes/alpaca-2/orders":
    try:
        self._send_json(_read_alpaca2_orders(
            qs.get("status", ["all"])[0],
            int(qs.get("limit", [50])[0]),
        ))
    except Exception as exc:
        self._send_json({"error": str(exc)}, 503)
```

Helper functions (place after `_read_alpaca2_operations()`):

```python
def _alpaca2_rest_config() -> tuple[str, dict]:
    env = _merged_env()
    key = env.get("ALPACA_LIVE_DATA_API_KEY") or env.get("ALPACA_API_KEY_2") or ""
    secret = env.get("ALPACA_LIVE_DATA_SECRET_KEY") or env.get("ALPACA_SECRET_KEY_2") or ""
    if not key or not secret:
        raise RuntimeError("secondary Alpaca credentials missing")
    paper = str(env.get("ALPACA_2_PAPER", "0")).strip().lower() in {"1", "true", "yes"}
    if key.startswith("AK") and "ALPACA_2_PAPER" not in env:
        paper = False
    base = "https://paper-api.alpaca.markets" if paper else "https://api.alpaca.markets"
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
    return base, headers

def _alpaca2_get(path: str):
    base, headers = _alpaca2_rest_config()
    request = urllib.request.Request(base + path, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def _read_alpaca2_account() -> dict:
    return _alpaca2_get("/v2/account")

def _read_alpaca2_positions() -> list:
    return _alpaca2_get("/v2/positions")

def _read_alpaca2_orders(status: str = "all", limit: int = 50) -> list:
    return _alpaca2_get(f"/v2/orders?status={status}&limit={limit}&direction=desc")
```

## 2. UI data binding (index.html)

In `loadAgents()`, add the second account to the `Promise.all` fetch:

```javascript
const [agentsRes, account, tg, tradesRes, moomooAcct, tradeLogRes, alpaca2Account]
  = await Promise.all([
    this.api('/api/hermes/agents'),
    this.api('/api/hermes/account'),
    this.api('/api/hermes/telegram-status'),
    this.api('/api/hermes/trades?limit=200'),
    this.api('/api/hermes/moomoo/account'),
    this.api('/api/ledger?limit=500'),
    this.api('/api/hermes/alpaca-2/account')   // NEW
]);
```

Then add a handler in the agent map (between the `moomoo` block and the
generic `else` block):

```javascript
} else if (a.id === 'hermes-trading-2') {
  const a2Ok = alpaca2Account && !alpaca2Account.error;
  const a2Equity = a2Ok ? parseFloat(alpaca2Account.equity || 0) : 0;
  const a2LastEq = a2Ok ? parseFloat(alpaca2Account.last_equity || a2Equity) : 0;
  const a2DayPnl = a2Equity - a2LastEq;
  const a2CryptoStatus = a2Ok ? (alpaca2Account.crypto_status || 'UNKNOWN') : 'UNAVAILABLE';
  Object.assign(patch, {
    balance: a2Equity, pnl: a2DayPnl,
    status: a2Ok ? 'Active' : 'Idle',
    cryptoStatus: a2CryptoStatus,
    note: a2Ok ? `Crypto: ${a2CryptoStatus}` : 'Account unavailable'
  });
} else {
  // default = Hermes-Overseer ...
```

**Without this handler, the card falls into the generic `else` block and
shows $0 balance** — even though the server returns real data.

## 3. Alpaca crypto_status check

Before assuming crypto trading works, verify:

```bash
curl -s -H "APCA-API-KEY-ID: <KEY>" -H "APCA-API-SECRET-KEY: <SECRET>" \
  https://api.alpaca.markets/v2/account | python -c "
import json,sys; d=json.load(sys.stdin)
print(f\"crypto_status: {d.get('crypto_status')}\")
print(f\"equity: {d.get('equity')}\")
print(f\"cash: {d.get('cash')}\")
print(f\"trade_suspended: {d.get('trade_suspended_by_user')}\")
"
```

Possible `crypto_status` values:
| Value | Meaning |
|-------|---------|
| `ACTIVE` | Crypto trading enabled, can place BTC/ETH orders |
| `INACTIVE` | Crypto not enabled — must activate via Alpaca dashboard |
| `RESTRICTED` | Account-level restriction, contact support |

**If INACTIVE:** The user must go to https://app.alpaca.market, navigate to
Account settings, and enable crypto trading manually. There is no API to
activate crypto.

**Key format tells paper vs live:**
- `PK...` prefix = paper account -> `https://paper-api.alpaca.markets`
- `AK...` prefix = live account -> `https://api.alpaca.markets`

## 4. Dual-key architecture

The second account uses `ALPACA_LIVE_DATA_API_KEY` + `ALPACA_LIVE_DATA_SECRET_KEY`
(replacing the old Tradier keys). One market socket per key set:

| Key pair | Role | Endpoint |
|----------|------|----------|
| `ALPACA_API_KEY` / `ALPACA_SECRET_KEY` | Paper trade_updates + stocks | `paper-api.alpaca.markets` |
| `ALPACA_LIVE_DATA_API_KEY` / `ALPACA_LIVE_DATA_SECRET_KEY` | Live data + second account | `api.alpaca.markets` |

`ALPACA_2_PAPER=0` (default for AK keys) routes the second account to the
live endpoint. Set `ALPACA_2_PAPER=1` to override to paper.

## 5. Verification

After wiring, verify all three layers:

```bash
# Server route
curl -s http://127.0.0.1:5000/api/hermes/alpaca-2/account | python -m json.tool

# Streams status (should show alpaca-2:market + alpaca-2:account as "live")
curl -s http://127.0.0.1:5000/api/streams/status | python -m json.tool

# Agents manifest (should show hermes-trading-2 with brokers: ["alpaca-2"])
curl -s http://127.0.0.1:5000/api/hermes/agents | python -c "
import json,sys
for a in json.load(sys.stdin).get('agents',[]):
    print(f\"{a['id']:20s} brokers={a.get('brokers',[])}\")
"
```
