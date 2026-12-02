# Alpaca Crypto Availability Check

When CoinGecko identifies hot signals, verify Alpaca availability BEFORE reporting as actionable. Many momentum coins aren't supported on Alpaca's crypto market.

## Check Methods

### Method 1: Asset Endpoint
```python
# Try asset lookup for crypto symbols
url = f"https://paper-api.alpaca.markets/v2/assets/{symbol}USD"
# Returns 404 if not available (e.g., VELVETUSD, REUSD, UBUSDT, JTOUSD)
```

### Method 2: Quote Endpoint  
```python
# Try crypto quotes endpoint
url = f"https://paper-api.alpaca.markets/v1beta1/crypto/us/quotes/latest?symbols={symbol}/USD"
# Returns 404 if symbol not supported
```

## Common Non-Available Coins

Coins frequently showing momentum on CoinGecko but NOT available on Alpaca (as of 2026-06):
- RE (sometimes) - check with REUSD or REN/USD
- JTO - not supported
- VELVET - not supported
- UB/U_BUSD - not supported
- MASK, SMTK, CXAI - penny crypto variants often missing

## Known Available Alpaca Crypto Pairs

Use `/USD` suffix format:
- BTC/USD, ETH/USD, SOL/USD, AAVE/USD, DOT/USD, XRP/USD
- AVAX/USD, LINK/USD, MATIC/USD, UNI/USD, NEAR/USD

## Pattern: Informational Signal Handling

When scanning finds hot signals but they're not available on Alpaca:

```text
🟢 INFORMATIONAL HOT SIGNALS:
  RE: +5.19% 1h, vol/mcap 1.266
  UB: +3.61% 1h, vol/mcap 0.212
  
  Note: None available on Alpaca crypto market. Informational only.
```

## Session 2026-06-23 Example: All Hot Signals Non-Tradable

CoinGecko scan detected 10 hot signals (≥3% 1h momentum, ≥0.05 vol/mcap). Upon checking Alpaca crypto availability, **ZERO were tradable**:

| Hot Signal | 1h % | vol/mcap | Alpaca Status |
|------------|------|----------|---------------|
| SYN | +19.6% | 1.71x | ❌ Not tradable |
| HEI | +19.6% | 1.97x | ❌ Not tradable |
| BEL | -3.8% | 2.65x | ❌ Not tradable |

The scanner correctly reported all hot signals from CoinGecko but the availability check revealed none can be traded on the Alpaca paper account. Report this as "No Tradable Hot Signals" with the informational table, then proceed to position monitoring.

Always include this distinction to avoid false trade expectations.