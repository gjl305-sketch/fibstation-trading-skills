# REST API Fallback Template — Positions & Orders (Session 2026-06-21)

When MCP tools return connection errors or timeouts, use this template for REST API fallback.

```python
import json, urllib.request, os

config_path = os.path.expanduser('~/AppData/Local/hermes/config.yaml')
api_key = secret = ''

with open(config_path) as f:
    for line in f:
        line = line.strip()
        if 'ALPACA_API_KEY:' in line:
            api_key = line.split('ALPACA_API_KEY:')[-1].strip().strip('"')
        if 'ALPACA_SECRET_KEY:' in line:
            secret = line.split('ALPACA_SECRET_KEY:')[-1].strip().strip('"')

base = "https://paper-api.alpaca.markets"

def get_positions():
    req = urllib.request.Request(f"{base}/v2/positions")
    req.add_header('APCA-API-KEY-ID', api_key)
    req.add_header('APCA-API-SECRET-KEY', secret)
    resp = urllib.request.urlopen(req, timeout=15)
    return json.loads(resp.read())

def get_orders(status='open', limit=100):
    req = urllib.request.Request(f"{base}/v2/orders?status={status}&limit={limit}")
    req.add_header('APCA-API-KEY-ID', api_key)
    req.add_header('APCA-API-SECRET-KEY', secret)
    resp = urllib.request.urlopen(req, timeout=15)
    return json.loads(resp.read())

def place_limit_sell(symbol, qty, limit_price):
    body = json.dumps({
        "symbol": symbol,
        "side": "sell",
        "type": "limit",
        "qty": str(qty),
        "time_in_force": "gtc",
        "limit_price": str(limit_price),
        "client_order_id": f"scaleout-{symbol.lower()}-{int(9999999999)}"
    }).encode()
    req = urllib.request.Request(f"{base}/v2/orders", data=body, method='POST')
    req.add_header('APCA-API-KEY-ID', api_key)
    req.add_header('APCA-API-SECRET-KEY', secret)
    req.add_header('Content-Type', 'application/json')
    resp = urllib.request.urlopen(req, timeout=10)
    return json.loads(resp.read())

def cancel_order(order_id):
    req = urllib.request.Request(f"{base}/v2/orders/{order_id}", method='DELETE')
    req.add_header('APCA-API-KEY-ID', api_key)
    req.add_header('APCA-API-SECRET-KEY', secret)
    urllib.request.urlopen(req, timeout=10)
```

## Key Pitfalls Verified This Session

1. **unrealized_pct key missing** - Use `p.get('unrealized_pl_pct', p.get('unrealized_pct', '0'))` to handle both key variants

2. **Scale-out validation pattern** - Always verify:
   - 50% order qty ≈ position.qty * 0.5
   - 30% order qty ≈ position.qty * 0.3
   - Sum of both ≈ 80% (not 100%)

3. **ALPACA_ASSET_SYMBOL format** - For bars endpoint use `BTC/USD` (slash format), for asset lookup use `BTCUSD` (no slash)

4. **Position classification** - Filter by `p.get('asset_class') == 'crypto'` vs `us_equity`