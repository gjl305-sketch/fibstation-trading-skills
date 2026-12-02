# Alpaca Crypto Stop Order Limitations

## Problem
Alpaca's crypto trading (paper and live) **does not support stop orders** — only `market` and `limit` order types are accepted for crypto pairs (e.g., `AAVE/USD`, `BTC/USD`, `DOGE/USD`).

### Rejected Order Types for Crypto
| Order Type | Error Code | Message |
|------------|------------|---------|
| `stop` | 40010001 | "invalid order type for crypto order" |
| `stop_limit` | 42210000 | "invalid crypto time_in_force" (or similar) |
| `trailing_stop` | 40010001 | "invalid order type for crypto order" |
| `bracket` | — | Not supported for crypto |

### Working Order Types for Crypto
- `market` — immediate execution at best available price
- `limit` — execute at specified price or better

## Impact on Trading Bot

### Hard Stops Cannot Be Placed as Orders
The standard position management workflow (place stop at entry, scale-outs at +5%/+10%) **fails for all crypto positions**. The bot must rely on alternative protection:

1. **Sell-off detector** (`sell-off-detector.py`, runs every 1 min via cron) monitors unrealized P&L and alerts when:
   - Position drops >5% from entry (hard stop threshold)
   - Position drops >3% rapidly (fast drop)
   - Position gives back gains (near breakeven after being up >2%)

2. **Manual/auto market sell on alert** — When sell-off detector triggers, a separate script or manual action must place a `market` sell order to exit the position.

3. **No order-level protection** — Unlike equities where stop orders sit on the book, crypto positions have **zero downside protection at the order level**. The only protection is the 1-minute monitoring cron.

## Workaround: Emulated Stop via Limit Order (NOT Recommended)
Placing a limit sell far below current price as a "stop" does NOT work because:
- Limit sell at $X when current price is $Y > $X will fill immediately at $Y (better price)
- This defeats the purpose of a stop loss

## Recommended Architecture

### For Equities (stocks, ETFs)
- Place `stop` / `stop_limit` orders at entry → order-level protection
- Place `limit` scale-outs at +5% / +10% → order-level protection
- Monitor for time stops, trailing stops

### For Crypto
- **No stop orders at entry** — skip entirely
- **No scale-out limit orders at entry** — can place but may not fill favorably in thin markets
- **Rely on sell-off detector** (1-min cron) to monitor:
  - `unrealized_plpc < -0.05` → HARD STOP trigger
  - `unrealized_plpc < -0.03` + accelerating → FAST DROP trigger
  - Near breakeven after >2% gain → GAVE BACK trigger
- **Execute market sell on trigger** — immediate exit, accepts slippage

## Sell-Off Detector Integration
The `sell-off-detector.py` script (cron: `*/1 9-16 * * 1-5`) outputs alerts when signals trigger. The trading bot monitor cycle (or a dedicated auto-executor) should:

1. Read sell-off detector output (or call its check function directly)
2. For each crypto position with HARD STOP alert → place `market` sell order for full qty
3. For equity positions with stops already on book → verify stop exists, only alert if missing

## Position Sizing Implication
Since crypto has no stop orders:
- Consider **smaller position sizes** for crypto (e.g., 2-3% vs 5-10% for equities)
- **Wider mental stops** — accept that exit slippage will be worse
- **Higher conviction required** — only trade crypto with strong momentum + volume confirmation

## Verification
Run this to confirm crypto stop rejection:
```bash
python3 -c "
import yaml, urllib.request, json, ssl
with open('C:/Users/germi/AppData/Local/hermes/config.yaml') as f:
    config = yaml.safe_load(f)
API_KEY = config['mcp_servers']['alpaca']['env']['ALPACA_API_KEY']
SECRET_KEY = config['mcp_servers']['alpaca']['env']['ALPACA_SECRET_KEY']
HEADERS = {'APCA-API-KEY-ID': API_KEY, 'APCA-API-SECRET-KEY': SECRET_KEY, 'Content-Type': 'application/json'}
ssl_context = ssl.create_default_context()
req = urllib.request.Request('https://paper-api.alpaca.markets/v2/orders',
    data=json.dumps({'symbol':'BTC/USD','qty':'0.01','side':'sell','type':'stop','stop_price':'50000','time_in_force':'day'}).encode(),
    headers=HEADERS, method='POST')
try:
    with urllib.request.urlopen(req, context=ssl_context) as resp:
        print(json.load(resp))
except urllib.error.HTTPError as e:
    print(f'HTTP {e.code}: {e.read().decode()}')
"
```
Expected: `HTTP 422: {"code":40010001,"message":"invalid order type for crypto order"}`