# Scanner Failure Patterns

## HTTP 403 Code 40310 — Insufficient Available Cash

Occurs when `available=0` in account even though equity and buying_power may be positive.

**Root cause**: Paper trading accounts require available cash balance to execute buys. Short positions or margin trades can create negative cash without available buying power.

**Detection in output**:
```
SKIPPED:
  SYMBOL: order failed — HTTP 403: {"available":"0","balance":"-4231.85","code":40310
```

## Silent Mode

When no signals meet threshold, scripts return `[SILENT]` and no Telegram delivery occurs. This is intentional to avoid spam.

## Warm Signal Pattern

`fast-crypto-scanner.py` returns signals with scores below threshold:
- Score 30-49: Warm (watch but don't auto-trade)
- Score 50+: Hot (trigger voice alert + Telegram)

Warm signals indicate potential opportunities when cash situation improves.