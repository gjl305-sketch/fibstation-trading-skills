# Stop-Loss Fallback: CoinGecko Price Check When Alpaca Auth Fails

## Problem
When Alpaca MCP tools are unavailable or auth fails, the bot cannot check real-time prices for stop-loss enforcement.

## Solution: CoinGecko Price Bridge
Use CoinGecko API as a fallback price oracle for positioned crypto assets.

## Endpoint
```
GET https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,solana,cardano,avalanche,polkadot,ripple,chainlink,uniswap,render-token,dogecoin,litecoin&vs_currencies=usd
```

## Response Format
```json
{
  "aave": {"usd": 76.56},
  "polkadot": {"usd": 0.9758},
  "ripple": {"usd": 1.16}
}
```

## Symbol Mapping
Alpaca uses FX-style notation (e.g., `DOT/USD`, `AAVE/USD`), CoinGecko uses coin IDs:

| Alpaca | CoinGecko ID |
|--------|--------------|
| DOT/USD | polkadot |
| AAVE/USD | aave |
| XRP/USD | ripple |
| AVAX/USD | avalanche-2 |
| SOL/USD | solana |
| ETH/USD | ethereum |
| BTC/USD | bitcoin |
| UNI/USD | uniswap |
| RENDER/USD | render-token |
| DOGE/USD | dogecoin |
| LINK/USD | chainlink |

## Usage Pattern
When Alpaca snapshot fails:
1. Translate symbol to CoinGecko ID
2. Fetch price via `/simple/price` endpoint
3. Calculate P&L vs entry price stored in state
4. Compare against stop-loss (-5%) or take-profit targets

## Limitations
- CoinGecko prices may differ slightly from exchange prices (5-30 seconds lag)
- No bid/ask spread data available
- Use as monitor/fail-safe, not primary data source

## Example: Position Monitor via CoinGecko
```python
import urllib.request, json

COIN_IDS = {
    'DOTUSD': 'polkadot',
    'AAVEUSD': 'aave', 
    'XRPUSD': 'ripple'
}

# Check DOT position
position_entry = 1.0153  # stored from previous order
cg_price = urllib.request.urlopen(
    f'https://api.coingecko.com/api/v3/simple/price?ids={COIN_IDS["DOTUSD"]}&vs_currencies=usd'
).read()
price = json.loads(cg_price)['polkadot']['usd']
pl_pct = (price - position_entry) / position_entry * 100
# pl_pct = -4.42% for DOT at current price
```