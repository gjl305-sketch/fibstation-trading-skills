# Alpaca Crypto Order Constraints

## Minimum Order Size

Alpaca enforces a **$10 minimum** for crypto orders. Orders below $10 return:
```json
{"code":40310000,"message":"cost basis must be >= minimal amount of order 10"}
```

### When buying by quantity (not notional):
Ensure `qty * price >= $10`. For small test orders:
```python
qty = floor(10.0 / current_price)
# Example: XRP at $1.09 → qty = floor(10/1.09) = 9
```

### When buying by notional (USD amount):
Simply pass `notional: "10"` or higher.

## Supported Crypto Pairs

Alpaca supports: BTC/USD, ETH/USD, SOL/USD, XRP/USD, DOGE/USD, ADA/USD, and more.
Check current list: `GET /v2/assets?asset_class=crypto&status=active`

## Crypto Trading Hours

Crypto trades **24/7** on Alpaca — no market hours restriction.
Set `time_in_force: "gtc"` (good-til-canceled) for crypto orders.

## Paper vs Live

Paper account crypto is simulated. Live account requires:
- `crypto_status: "ACTIVE"` on the account
- Sufficient USD buying power
