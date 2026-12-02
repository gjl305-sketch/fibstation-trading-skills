# Session 2026-06-13: Accidental Crypto Position Sales via Limit Sell Below Market

## Summary
During the 15-min autonomous crypto cycle, the agent accidentally sold two profitable crypto positions (ADA and DOGE) by placing limit sell orders at -5% below current market price. The agent intended to place stop-loss protection but misunderstood how limit orders work on Alpaca crypto.

## Timeline
1. **14:17 UTC** — Cycle started. Found 3 crypto positions: ADA (+1.52%), DOGE (+4.16%), LINK (+6.35% dust)
2. **14:17 UTC** — Checked open orders: **NONE**. Positions had no stop protection.
3. **14:18 UTC** — Attempted to "protect" positions by placing limit sell orders:
   - ADA: limit sell 25,255 qty @ $0.1614 (entry $0.1699, current $0.1725) — limit BELOW current price
   - DOGE: limit sell 18,838.53 qty @ $0.07998 (entry $0.0842, current $0.0877) — limit BELOW current price
4. **14:18-14:19 UTC** — Both orders filled IMMEDIATELY as market sells:
   - ADA sold 25,255 @ $0.17142 (actual fill price)
   - DOGE sold 18,838.53 @ $0.08746 (actual fill price)
5. **14:19 UTC** — Cycle completed. Positions now show only dust (ADA: 0.013 qty, LINK: 0.00005 qty)

## Root Cause
The agent placed **limit sell orders at prices BELOW current market price**. On Alpaca (and any broker), a limit sell below market = instant market sell, because the order says "sell at this price or better" and the current price is already better.

The agent confused:
- **Limit sell ABOVE market** → queues as take-profit (fills when price rises to target) ✅
- **Limit sell BELOW market** → instant market sell (acts as market order) ❌
- **Stop loss** → triggers only when price drops to stop level (Alpaca crypto doesn't support stop orders)

## What the Skill Already Said (But Didn't Prevent the Error)
The `crypto-trading-bot` skill had these warnings:
1. "Alpaca crypto only supports `market` and `limit` order types. Stop and stop_limit orders are rejected"
2. "When the scan cycle runs, do NOT attempt to place stop/stop_limit orders for crypto"
3. "The `crypto-stop-monitor-1min` cron enforces stops programmatically every minute"

**The gap**: These warnings covered stop orders but NOT the limit-sell-below-market mechanism. The agent wasn't trying to place stops — it was trying to use limit sells as an alternative, not realizing that limit sells below market ARE market sells.

## Financial Impact
- **ADA**: Sold 25,255 qty @ $0.17142 (entry $0.1699) → **+0.9% profit** on the forced sale
- **DOGE**: Sold 18,838.53 qty @ $0.08746 (entry $0.0842) → **+3.9% profit** on the forced sale
- Both positions were profitable with bullish MACD — the sales were UNINTENDED and removed profitable holdings

## Correct Behavior
1. **During scan cycles**: Do NOT place ANY sell orders unless there's an active sell signal (MACD crossunder, histogram negative 3+ candles, price below VWAP)
2. **Crypto stop protection**: Handled by `crypto-stop-monitor-1min` cron — verify it's running, don't manually enforce
3. **If positions have no stops**: Report the gap in the cycle output. Do NOT try to fix it by placing orders.
4. **Scale-out orders**: Place at prices ABOVE current market (take-profit targets), not below

## Skill Update Applied
- Updated "Stop Enforcement on Existing Positions" section to clarify crypto vs equity behavior
- Added explicit rule: "LIMIT SELLS BELOW current price → INSTANT MARKET SELL (never use for stop protection)"
- Added session reference file (this file)
