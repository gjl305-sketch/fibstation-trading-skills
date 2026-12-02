# Alpaca Paper vs Live Key Convention (2026-08-02)

## Key Prefix Rules
| Prefix | Type | Base URL | Notes |
|--------|------|----------|-------|
| `PK` | Paper | `paper-api.alpaca.markets` | Always paper, regardless of ALPACA_2_PAPER |
| `AK` | Live | `api.alpaca.markets` | Live trading, real money |

## ALPACA_2_PAPER Flag
- `ALPACA_2_PAPER=0` (or unset + AK prefix) → live base URL
- `ALPACA_2_PAPER=1` → paper base URL
- If key starts with `AK` and `ALPACA_2_PAPER` is not set, defaults to live (line 611 of server)

## Current Accounts (2026-08-02)
| Account | Key Prefix | Profile | Equity | Crypto | Status |
|---------|-----------|---------|--------|--------|--------|
| Account 1 | PK6S4H6XNXUHFGOSHJ5ZOUSB77 | hermes-trading | $10,000 | ACTIVE | Paper |
| Account 2 | PK36AHEMBSLQTC4O52EYZXYOIM | hermes-trading-2 | $80,692 | ACTIVE | Paper |

## .env Files (MUST update BOTH)
1. `trading-system-overhaul-2026-07-23/.env` (PROJECT_ROOT)
2. `~/AppData/Local/hermes/.env` (HERMES_ROOT)

The `_merged_env()` function reads PROJECT_ROOT first, then HERMES_ROOT. With the
setdefault fix (2026-08-02), PROJECT_ROOT values now always win.

## Verification After Key Change
```bash
# Check account 1
curl -s http://127.0.0.1:5000/api/hermes/account | python -c "import json,sys; d=json.load(sys.stdin); print(f'equity={d[\"equity\"]} crypto={d.get(\"crypto_status\")}')"

# Check account 2
curl -s http://127.0.0.1:5000/api/hermes/alpaca-2/account | python -c "import json,sys; d=json.load(sys.stdin); print(f'equity={d[\"equity\"]} crypto={d.get(\"crypto_status\")}')"
```
