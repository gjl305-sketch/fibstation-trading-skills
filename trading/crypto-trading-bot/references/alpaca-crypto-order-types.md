# Alpaca Crypto Order Types — Critical Limitations

## Supported Order Types (Paper Trading)

| Order Type | Supported? | Notes |
|------------|------------|-------|
| `market` | ✅ | Immediate execution at best price |
| `limit` | ✅ | Price must be within precision limits (max 9 decimals) |
| `stop` | ❌ | Rejected: `422 invalid order type for crypto order` |
| `stop_limit` | ❌ | Rejected: `422 invalid order type for crypto order` |
| `trailing_stop` | ❌ | Not supported for crypto |

## How Stops Work in This System

Since Alpaca crypto doesn't support stop orders, **stops are enforced programmatically by the `crypto-stop-monitor-1min` cron job** (runs every minute):

1. Cron fetches all positions via `GET /v2/positions`
2. For each crypto position, calculates stop price (3× ATR below entry, or trailing from high)
3. If current price ≤ stop price → places **market sell order** for full/remaining quantity
4. Logs action; suppressed if no stops hit (`[SILENT]` mode)

## Implications for Agents/Scanners

- **Never attempt to place stop/stop_limit orders for crypto** — they will fail
- **Scale-outs use limit orders** — these work perfectly (validated: ETH 50% at +7.4%, LINK 50% at +5.4% filled)
- **Entry orders use limit orders** — place at ask + 0.5% for tight crypto spreads
- **Verify cron health** — if `crypto-stop-monitor-1min` dies, positions have NO stop protection

## Precision Handling

- Maximum precision: **9 decimal places** for limit prices
- Low-price pairs (PEPE, SHIB, BONK): round stop/target prices to **8 decimals max**
- Use `round(price, 8)` in Python before submitting
- Stop orders (market on trigger) don't have limit_price → avoid precision issues entirely

## Equities vs Crypto

| Feature | Equities | Crypto |
|---------|----------|--------|
| Stop orders | ✅ | ❌ |
| Stop-limit orders | ✅ | ❌ |
| Trailing stops | ✅ | ❌ |
| Extended hours | Via param | Always 24/7 |
| PDT rules | Apply | No |

## Verification

```bash
# Check if stop monitor cron is running
hermes cron list | grep crypto-stop-monitor-1min

# Expected: last_status=ok, last_run=recent (within 2 min)
# If last_run > 5 min ago or status=error → stops NOT enforced
```