# Alpaca Stream Symbol Validation

## Pattern

`AlpacaMarketStreamAdapter.subscribe()` in `scripts/bridge/streams/alpaca.py` validates symbols per asset class with regex:

```python
# Stocks — no forward slash allowed
if asset == "stocks":
    wanted_symbols = {
        symbol for symbol in requested_symbols
        if re.fullmatch(r"[A-Z][A-Z0-9.-]{0,19}", symbol)
    }

# Crypto — forward slash REQUIRED (e.g. BTC/USD)
elif asset == "crypto":
    wanted_symbols = {
        symbol for symbol in requested_symbols
        if re.fullmatch(r"[A-Z]{1,5}/[A-Z]{2,5}", symbol)
    }
```

## Failure Mode

If the `elif asset == "crypto"` branch is absent, crypto symbols like `BTC/USD` pass through the stock regex path, fail silently (filtered out), and result in an empty symbol set. Alpaca rejects the empty subscription with `"invalid syntax"`.

## Verification

```python
import re
stock_symbols = [s for s in ["AAPL", "BTC/USD"] if re.fullmatch(r"[A-Z][A-Z0-9.-]{0,19}", s)]
# stock_symbols = ["AAPL"] — BTC/USD filtered out

crypto_symbols = [s for s in ["BTC/USD", "ETH/USD"] if re.fullmatch(r"[A-Z]{1,5}/[A-Z]{2,5}", s)]
# crypto_symbols = ["BTC/USD", "ETH/USD"]
```

## Scope

Applies to `AlpacaMarketStreamAdapter` and any custom stream adapters following the same asset-class-specific symbol validation pattern.