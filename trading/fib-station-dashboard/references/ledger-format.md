# Ledger Data Format Reference

## trade_outcomes.json

MUST be a dict with `"trades"` key — NOT a bare list.

Correct:
```json
{"trades": [
  {"symbol": "XRP/USD", "side": "buy", "qty": 9, "price": 1.09, "status": "filled", "buy_time": "2026-07-20T09:40:00Z", "broker": "alpaca", "agent": "hermes-trading"}
]}
```

Wrong (causes `'list' object has no attribute 'get'`):
```json
[{"symbol": "XRP/USD", ...}]
```

## decision_log.jsonl

Newline-delimited JSON. One JSON object per line. Created via `touch`.

## Alpaca Crypto Minimum

Alpaca paper crypto minimum order is **$10**. Orders below return:
```json
{"code": 40310000, "message": "cost basis must be >= minimal amount of order 10"}
```

## Files Location

- `C:\Users\germi\AppData\Local\hermes\scripts\trade_outcomes.json`
- `C:\Users\germi\AppData\Local\hermes\scripts\decision_log.jsonl`
