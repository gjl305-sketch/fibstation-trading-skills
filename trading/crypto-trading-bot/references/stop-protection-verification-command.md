# Stop Protection Verification Script

**CRITICAL**: Positions in the -2% to -5% range without stop orders are unprotected and will likely breach hard stop before next cycle.

## Quick Check Command

```bash
# Check stop orders on a crypto position
API_KEY=$(grep ALPACA_API_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')
SECRET=$(grep ALPACA_SECRET_KEY /c/Users/germi/AppData/Local/hermes/config.yaml | awk '{print $2}')
curl -s -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/orders?status=open&symbols=XRPUSD" | \
  python -c "import json,sys; data=json.load(sys.stdin); sells=[o for o in data if o.get('side')=='sell']; print(f'{len(sells)} sell orders')"
```

## Batch Verification (All Crypto Positions)

```bash
# Check all crypto positions for stop protection
curl -s -H "APCA-API-KEY-ID: $API_KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  "https://paper-api.alpaca.markets/v2/positions" | python -c "
import json, sys, urllib.request
data = json.load(sys.stdin)
for p in data:
    if p.get('asset_class') != 'crypto': continue
    symbol, pnl = p['symbol'], float(p.get('unrealized_plpc', 0)) * 100
    print(f'{symbol}: {pnl:+.2f}% - ', end='')
    url = f'https://paper-api.alpaca.markets/v2/orders?status=open&symbols={symbol}'
    req = urllib.request.Request(url)
    req.add_header('APCA-API-KEY-ID', '$API_KEY')
    req.add_header('APCA-API-SECRET-KEY', '$SECRET')
    # Count sell orders - if 0 and pnl < -2, this is a system failure
"