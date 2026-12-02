# Sub-$1 Penny Stock Patterns & Crypto Stop Limitations

## Sub-$1 Penny Stock Patterns (from 2026-06-05 session)

### The Reality
Sub-$1 penny stocks (MASK, SMTK, CXAI, etc.) are a **different game**:

- **Cannot short** — most are hard-to-borrow, Alpaca blocks shorting
- **No options** — no puts to buy, no calls to sell
- **Wide spreads** — 30-60% spread is common, instant loss on round trip
- **Thin volume** — 2,000-5,000 shares/day is normal
- **You ARE the market** — your order moves the price

### How to Trade Them
1. **Long only** — buy the momentum, sell into the pump
2. **Ride retail** — retailers pile in after you, they provide the exit liquidity
3. **Quick flips** — 3-minute scalps, don't hold overnight
4. **Size appropriately** — on a $100K account, 10,000-30,000 shares ($3K-$9K) is reasonable for a high-conviction play
5. **Don't chase** — if it runs without you, wait for pullback + gap up confirmation
6. **Cut fast** — if volume dies, exit immediately

### Entry Timing
- **Premarket is where the biggest action happens** — 4AM-9:30AM ET
- **Wait for pullback + gap up** — don't buy the initial spike
- **First 5-10 minutes** — let it establish a range, then trade the breakout
- **Level 2 confirmation** — watch for bid stacking before entry

### Position Sizing for Sub-Penny
| Account Size | Conservative | Aggressive |
|--------------|--------------|------------|
| $50K | 5,000 shares ($1,500) | 15,000 shares ($4,500) |
| $100K | 10,000 shares ($3,000) | 30,000 shares ($9,000) |
| $200K | 20,000 shares ($6,000) | 50,000 shares ($15,000) |

**Rule of thumb:** 3-5% of account for high-conviction penny plays, 1-2% for speculative.

---

## Alpaca Crypto Stop Order Limitations (2026-06-09)

### Problem
**Alpaca does not support stop orders for crypto pairs** (e.g., `BTC/USD`, `AAVE/USD`, `SOL/USD`). Only `market` and `limit` order types are accepted.

| Order Type | Status | Notes |
|------------|--------|-------|
| `market` | ✅ Works | Immediate execution, slippage on thin pairs |
| `limit` | ✅ Works | Standard entry/exit |
| `stop` | ❌ Rejected | "invalid order type for crypto order" (40010001) |
| `stop_limit` | ❌ Rejected | "invalid crypto time_in_force" (42210000) |
| `trailing_stop` | ❌ Rejected | "invalid order type for crypto order" (40010001) |
| `bracket` | ❌ Rejected | Not supported for crypto |

### Impact on Momentum Scalping Rules

**Standard Rules (Equities):**
- Place stop loss order IMMEDIATELY at entry (5% hard stop)
- Scale-out: 50% at +5%, 30% at +10%, trail rest at 3%
- Time stop: exit if flat >15 min

**Modified Rules (Crypto):**
- **NO stop order at entry** — cannot place
- **NO guaranteed scale-out orders** — limit orders work but may not fill in thin markets
- **Time stop only via monitoring** — sell-off detector (1-min cron) checks unrealized P&L
- **Hard stop = market sell on -5% alert** — sell-off detector triggers, auto-executor places market sell

### Sell-Off Detector as Replacement for Stop Orders
The `sell-off-detector.py` cron job (runs every 1 minute, `*/1 9-16 * * 1-5`) monitors all positions and outputs alerts for:
- 🔴 **HARD STOP**: `unrealized_plpc < -5%` → immediate market sell
- 🔴 **FLASH CRASH**: drop >3% in 5 min
- 🟡 **FAST DROP**: `unrealized_plpc < -3%` + accelerating
- 🟡 **GAVE BACK**: near breakeven (-1% to +0.5%) after being up >2%

**For crypto positions:** When HARD STOP triggers → place `market` sell order for full quantity immediately.

### Position Sizing Adjustment for Crypto
Since crypto has **no order-level stop protection**:
- **Reduce position size**: 2-3% of account (vs 5-10% for equities)
- **Wider mental stops**: Accept 1-2% additional slippage on market exits
- **Higher conviction only**: Trade crypto only with strong momentum + volume + catalyst
- **No overnight holds**: Crypto trades must be intraday (or monitored 24/7 via detector)

### Verification Test
```bash
# Test that stop orders fail for crypto
curl -X POST "https://paper-api.alpaca.markets/v2/orders" \
  -H "APCA-API-KEY-ID: $KEY" -H "APCA-API-SECRET-KEY: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"BTC/USD","qty":"0.01","side":"sell","type":"stop","stop_price":"50000","time_in_force":"day"}'
# Expected: 422 {"code":40010001,"message":"invalid order type for crypto order"}
```