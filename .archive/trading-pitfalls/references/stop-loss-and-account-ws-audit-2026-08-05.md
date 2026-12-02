# Stop Loss & Account WS Audit — 2026-08-05

## Context
User asked to check stop losses and account WS in the trading-system-overhaul-2026-07-23 scripts directory. Pre-market hours (06:35 CT). Fib Station running on port 5000.

## Accounts Checked

### Account 1 (default — Alpaca Paper)
- **Equity**: $7,960.96 | Cash: $2,289.22
- **ADGM**: 900sh @ $0.6667 entry → $0.6550 (-1.75%) — Open order: `limit sell @ $0.72` (GTC). This is NOT a stop — it's a limit sell ABOVE current price ($0.6550), so it never fills as protection. Stale order from when state file thought entry was $0.80.
- **QNME**: 9,600sh @ $0.6064 entry → $0.5294 (-12.70%) — **NO open order at all.** Position is past the 10% hard stop with zero protection. The state file (`ruthless_scalper_state.json`) has `positions: {}` — empty — so the monitor loop never runs for this position.

### Account 2 (hermes-trading — Alpaca Paper)
- **Equity**: $57,819.95 (all cash) | No positions held
- **10 stale buy-limit orders** (8 duplicates):
  - BJDX: 3× 5,724 buy limit (triplicate, unfilled)
  - CISS: 3× 64,603 buy limit (triplicate, unfilled)
  - ONFO: 2× 71,470 buy limit (duplicate, unfilled)
  - 2 more (leftover from prior state)
- State file (`ruthless_acct2_state.json`) tracks CISS/BJDX/ONFO with `entry_confirmed: false`

### Moomoo SIMULATE
- State file (`moomoo_scalper_state.json`): 4 positions (AMIX, ADGM, PLTG, PTIR) with 10% stops. `today_flattened: true`.

## Key Findings

### 1. Acct1 Missing Adopt-Untracked Reconciliation
The acct2 script (`ruthless-momentum-scalper-acct2.py`) has a full "adopt untracked broker positions" block that picks up any broker-held position not in state and arms a protective stop. The acct1 script (`ruthless-momentum-scalper.py`) does NOT have this block. Result: QNME 9,600sh entered via 8 limit buys in after-hours (00:02-02:12 UTC Aug 5) never entered state → never got a stop.

### 2. "Stop" That's Actually a Limit Sell Above Market
ADGM's open order is a `limit sell @ $0.72` while current price is $0.6550. A limit sell above market only fills if price RISES — it provides zero downside protection. The order was left over from a stale state ($0.80 entry → $0.72 stop = 10%), but the actual broker entry was $0.6667.

### 3. Stale Buy-Limit Order Accumulation in Acct2
The acct2 scalper keeps placing new buy-limit orders for symbols that never filled, without canceling the old ones. 10 open orders (8 duplicates) — 3× BJDX, 3× CISS, 2× ONFO. The state file tracks them as `entry_confirmed: false` but the entry loop never checks for existing open orders before placing new ones.

## WS Status
- Fib Station: ✅ UP (port 5000, health OK)
- Account WS (5001): ✅ Running (AccountWebSocketServer for dual-account fan-out)
- Acct1 WS check: ✅ `ws_connected: true` — but this is a REST API ping, not a real WS connection
- Acct2 WS check: ❌ `ws_connected: null` — never checked
- Alpaca persistent WS streams: Not verified (no persistent WS daemon confirmed)

## Commands Used
```bash
# Fib Station clock
curl -s http://127.0.0.1:5000/api/market/clock

# Fib Station health
curl -s http://127.0.0.1:5000/api/health

# Account 1 positions via Alpaca REST
curl -s https://paper-api.alpaca.markets/v2/positions -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET"

# Account 1 open orders
curl -s https://paper-api.alpaca.markets/v2/orders?status=open -H "..."

# Account 2 positions (ALPACA_LIVE_DATA_API_KEY)
curl -s https://paper-api.alpaca.markets/v2/account -H "..."

# State files
cat scripts/ruthless_scalper_state.json
cat scripts/state/ruthless_acct2_state.json
cat scripts/moomoo_scalper_state.json

# Decision log for QNME
grep -i "QNME" scripts/logs/decision_log.jsonl | tail -20
```

## Skills Updated
- `trading-pitfalls` — Three new sections added:
  1. "Stop Order That Is Actually a Limit Sell ABOVE Market = Zero Protection"
  2. "Adopt-Untracked Broker Positions Must Exist in EVERY Scalper"
  3. "Stale Entry Orders Accumulate When Fills Never Confirm — Cancel-Before-Replace"