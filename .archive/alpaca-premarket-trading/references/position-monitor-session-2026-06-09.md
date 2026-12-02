# Position Monitor Session Notes — 2026-06-09

## Scope
Scheduled Alpaca position monitor using MCP Alpaca tools plus REST fallback for high-volume bar/fill parsing.

## Inputs and checks
- `mcp_alpaca_get_all_positions()`
- `mcp_alpaca_get_account_info()`
- `mcp_alpaca_get_orders(status="open")`
- `mcp_alpaca_get_account_activities_by_type(activity_type="FILL", after="2026-06-09T00:00:00Z", page_size=100, direction="asc")`
- `mcp_alpaca_get_stock_bars()` / `mcp_alpaca_get_crypto_bars()` for 1-minute volume/time-stop checks.

## Account-level P&L
Use account-level `equity - last_equity`, not the sum of position intraday P&L.

- Equity: `$106,744.90`
- Last equity: `$107,732.35`
- Today P&L: `-$987.45`
- Result: no portfolio profit-protection stop adjustment.

## Triggered actions
### OCC
- Position before action: `3.15` shares, avg entry `$17.78`, current about `$20.64`.
- P&L: about `+16.06%`.
- Volume check: latest 1-minute volume `101` vs entry-minute volume `215`, ratio `0.47`; dry-up exit triggered.
- Rule applied: sell down to 1 share.
- Order: `SELL 2.15 OCC` market, `time_in_force=day`.
- Result: filled at `$20.55`.
- Verified remaining position: `1 OCC`.

### ETH/USD
- Position before action: `0.000000002` ETH, avg entry `$1,564.60`, current about `$1,655.60`.
- P&L: about `+5.82%`, so 50% scale-out triggered.
- Initial `SELL 0.000000001 ETH/USD` was rejected by Alpaca: minimum order qty was `0.000000002`.
- Fallback: because the minimum order qty equaled the entire dust position, sell the full dust position rather than leave a stuck sub-minimum half-size.
- Order: `SELL 0.000000002 ETH/USD` market, `time_in_force=gtc`.
- Result: filled at `$1,648.65`.
- Verified remaining position: none.

## Lessons for future monitors
1. **Verify suspicious positions with order history before selling.** Position snapshots and recent fills can look inconsistent. For OCC, recent sells existed but order history confirmed remaining `3.15` shares, so the sell-down-to-1-share order was safe.
2. **Use order history when scale-out/exit qty could create an unintended short.** Call `mcp_alpaca_get_orders(status="all", symbols="<symbol>")` and reconcile buys/sells against current qty.
3. **Crypto dust may be below half-size order minimums.** If a 50% scale-out is rejected because it is below Alpaca's minimum qty, and the minimum equals the full dust position, sell the full dust position and report the exception.
4. **Large bar/fill outputs may be persisted to cache.** Parse persisted MCP outputs or use REST fallback with page_size `100`; never print credentials or secrets.
5. **Time/volume checks need first-fill and 1-minute bars.** If fill data is too large, fetch with REST or MCP and parse programmatically; skip only when the required data is unavailable, and say so in the final report.
