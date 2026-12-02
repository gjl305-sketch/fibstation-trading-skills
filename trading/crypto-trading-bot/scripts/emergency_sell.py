#!/usr/bin/env python3
"""Emergency sell handler for crypto stop violations.
When a position exceeds -8% with no stop orders, this script:
1. Cancels pending orders to free qty
2. Places market sell for full position
Usage: python scripts/emergency_sell.py DOTUSD
"""
import json, urllib.request, os, ssl, sys

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

# Load creds from config
HERMES_HOME = os.path.expanduser('~/AppData/Local/hermes')
KEY = SECRET = None
with open(os.path.join(HERMES_HOME, 'config.yaml')) as f:
    for line in f:
        if line.strip().startswith('ALPACA_API_KEY:') and 'PK' in line:
            KEY = line.split(':', 1)[1].strip()
        elif line.strip().startswith('ALPACA_SECRET_KEY:'):
            SECRET = line.split(':', 1)[1].strip()

if len(sys.argv) < 2:
    print("Usage: emergency_sell.py <SYMBOL>")
    sys.exit(1)

symbol = sys.argv[1].upper()
symbol_api = f"{symbol[:3]}/USD" if '-' not in symbol else symbol  # DOTUSD -> DOT/USD

# Get position
try:
    req = urllib.request.Request(f"https://paper-api.alpaca.markets/v2/positions/{symbol_api}")
    req.add_header("APCA-API-KEY-ID", KEY)
    req.add_header("APCA-API-SECRET-KEY", SECRET)
    with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
        pos = json.loads(resp.read())
except Exception as e:
    print(f"No position found or auth error: {e}")
    sys.exit(0)

pl_pct = float(pos.get('unrealized_plpc', 0)) * 100
qty = pos.get('qty', '0')
current = pos.get('current_price', 'N/A')

print(f"{symbol}: {qty} @ {current}, P&L={pl_pct:+.2f}%")

if pl_pct >= -8:
    print("Position above stop threshold, no action needed")
    sys.exit(0)

# Check for stop orders
try:
    req = urllib.request.Request(f"https://paper-api.alpaca.markets/v2/orders?status=open&symbols={symbol_api}")
    req.add_header("APCA-API-KEY-ID", KEY)
    req.add_header("APCA-API-SECRET-KEY", SECRET)
    with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
        orders = json.loads(resp.read())
except:
    orders = []

has_stop = any(o.get('type') in ['stop', 'stop_limit'] or o.get('order_class') == 'oco' for o in orders)
print(f"Stop orders active: {len([o for o in orders if o.get('type') in ['stop','stop_limit'] or o.get('order_class')=='oco'])}")

if has_stop:
    print("Stop protection exists, no emergency action needed")
    sys.exit(0)

# Cancel all orders to free qty
if orders:
    print(f"Cancelling {len(orders)} pending orders...")
    req = urllib.request.Request(f"https://paper-api.alpaca.markets/v2/orders?symbols={symbol_api}")
    req.add_header("APCA-API-KEY-ID", KEY)
    req.add_header("APCA-API-SECRET-KEY", SECRET)
    req.get_method = lambda: 'DELETE'
    with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
        result = json.loads(resp.read())
        print(f"Cancelled: {result}")

# Place market sell
print(f"Placing market sell for {qty} {symbol_api}...")
req = urllib.request.Request(
    "https://paper-api.alpaca.markets/v2/orders",
    data=json.dumps({"symbol": symbol_api, "qty": qty, "side": "sell", "type": "market", "time_in_force": "gtc"}).encode(),
    headers={"APCA-API-KEY-ID": KEY, "APCA-API-SECRET-KEY": SECRET, "Content-Type": "application/json"}
)
req.get_method = lambda: 'POST'
with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
    order = json.loads(resp.read())
    print(f"Order placed: {order['id']} - {order['status']}")