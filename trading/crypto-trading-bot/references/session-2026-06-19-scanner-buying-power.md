# Session 2026-06-19 — Scanner Run with Buying Power Block

## Summary
Ran `crypto-trading-bot-scanner.py` as a scheduled cron job (14:42 UTC). Scanner found **1 signal (AVAX)** passing all three gates (volume spike + momentum + MACD) but the buy order was **rejected with HTTP 403** due to insufficient crypto buying power.

## Scan Results
- **1 signal detected** (vol+momentum confirmed)
- Signal: **AVAX** (Avalanche)
- **Order failed**: `HTTP 403: {"available":"0","balance":"-4333.27","code":40310}`

## Error Analysis
- Alpaca error code `40310` = insufficient crypto buying power
- Account cash balance: **-$4,333.27** (negative from equity margin)
- Account equity: $147,438.41
- Day-trading buying power: $4,258.32 (derived from AALOT equity margin, NOT available for crypto)
- Long market value: $151,771.68

## Key Finding: Crypto vs Equity Buying Power Separation
Alpaca enforces **separate buying power pools** for crypto and equities:
- Equity margin buying power does NOT extend to crypto orders
- Crypto orders require **positive cash balance** or dedicated crypto margin
- A paper account with equity positions on margin can show buying_power > $0 but still fail crypto orders

## Portfolio Context (from MCP enrichment)
| Asset | Type | Qty | Value | P&L |
|-------|------|-----|-------|-----|
| AALOT | US Equity | 5,224 | $149,249.68 | +$1,097.04 |
| AAVEUSD | Crypto | 27.20 | $2,009.12 | -$20.02 |
| DOTUSD | Crypto | 528.26 | $512.48 | -$23.86 |
| XRPUSD | Crypto | 0.35 | $0.40 | -$0.00 |

The negative cash balance (-$4,333.27) is consumed by the AALOT equity position's margin requirement.

## Delivery Pattern
The cron delivery enriched the raw scanner output with:
1. Scanner results (signal + error)
2. Account status via `mcp_alpaca_get_account_info`
3. Current positions via `mcp_alpaca_get_all_positions`
4. Analysis of why the order failed

## Implication
When the account has negative cash from equity margin, the crypto scanner will detect valid signals but cannot execute them. The delivery should report both the signal quality AND the buying power constraint so the user can decide whether to:
1. Reduce equity positions to free up cash
2. Transfer funds to the account
3. Accept that crypto entries are blocked until cash is positive
