# Alpaca Symbol Validation (2026-06-22)

## Problem
CoinGecko returns all crypto tokens including small/meme coins. Alpaca supports only ~25 major pairs (BTC/USD, ETH/USD, SOL/USD, AVAX/USD, etc.). Hot signals detected on CoinGecko may not be available for trading on Alpaca.

## Detection Pattern
```bash
# Test Alpaca availability for a symbol
mcp_alpaca_get_crypto_latest_quote(loc="us", symbols="SYMBOL/USD")

# Response patterns:
# Available: {"quotes": {"BTC/USD": {"ap": 65039.7, "bp": 64973.03, ...}}
# Not available: {"quotes": {}}  # Empty dict
```

## Alpaca-Supported Major Pairs (2026-06)
BTC/USD, ETH/USD, SOL/USD, AVAX/USD, DOGE/USD, XRP/USD, ADA/USD, DOT/USD, LINK/USD, MATIC/USD, SHIB/USD, LTC/USD, BCH/USD, UNI/USD, NEAR/USD, APT/USD, ARB/USD, OP/USD, PEPE/USD, WIF/USD, SUI/USD, FIL/USD, ATOM/USD, INJ/USD, RENDER/USD

## Solution
After detecting hot signals via CoinGecko, filter against Alpaca-supported list:

```python
ALPACA_PAIRS = ['BTC', 'ETH', 'SOL', 'AVAX', 'DOGE', 'XRP', 'ADA', 'DOT', 'LINK', 
                'MATIC', 'SHIB', 'LTC', 'BCH', 'UNI', 'NEAR', 'APT', 'ARB', 'OP', 
                'PEPE', 'WIF', 'SUI', 'FIL', 'ATOM', 'INJ', 'RENDER']

# Filter hot signals
tradeable_hot = [s for s in hot_signals if s['base'] in ALPACA_PAIRS]
info_only = [s for s in hot_signals if s['base'] not in ALPACA_PAIRS]
```

## 2026-06-22 Findings
- BTW +7.37% 1h, RE +3.86% 1h, DYDX +3.16% 1h all passed CoinGecko filter
- All returned empty quotes from Alpaca → informational alerts only
- DOTUSD position at -4.1% approaching stop threshold (hard stop -3.5%)