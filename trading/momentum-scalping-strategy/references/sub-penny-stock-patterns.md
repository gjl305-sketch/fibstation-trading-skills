# Sub-Penny Stock Trading Patterns

## Why Sub-$1 Stocks Are Different

### Structural Limitations
- **No shorting:** Most are hard-to-borrow, Alpaca blocks short sells
- **No options:** No puts to buy, no calls to sell — long only
- **Wide spreads:** 30-60% bid/ask spread is normal
- **Thin volume:** 2,000-10,000 shares/day is typical
- **You ARE the market:** Your order moves the price against you

### The Retail Pump Dynamic
User insight: "It doesn't matter if the price goes up. Retailers buy in trying to ride the momentum."

**The flow:**
1. Stock gaps up on news/catalyst
2. Early buyers (you) get in at $0.25-$0.35
3. Retail traders see the mover on scanners/social media
4. Retail piles in, pushing price higher
5. You sell into their buying pressure
6. Price dumps when retail stops buying

**Key:** You're not betting on fundamentals. You're betting on retail attention.

## Entry Patterns

### Pattern 1: Premarket Gap + Pullback
```
4:00 AM - Stock gaps up 50%+ on scanner
4:00-4:15 AM - Price spikes, then pulls back
4:15-4:30 AM - Consolidation at support
4:30+ AM - Gap up confirmation → ENTER
```
**Why wait:** The first spike often fades. The second move is more sustainable.

### Pattern 2: Level 2 Bid Stacking
```
Watch for: Multiple large bids stacking at a price level
Signal: Market makers accumulating before the push
Entry: When bids stack AND price starts moving up
```

### Pattern 3: Volume Confirmation
```
Rule: Volume must be 10x average for pennies
Check: If volume is thin, the move won't sustain
Entry: Only after volume confirms the move is real
```

## Exit Rules

### Quick Flip (3-Minute Scalp)
- Buy at gap, sell within 3 minutes
- Target: 20-50% profit
- Stop: -15% (wider on pennies due to spread)
- **Don't get greedy** — the gap IS the profit

### Momentum Ride
- Buy on pullback + gap up
- Scale out: 50% at +30%, 30% at +60%, trail rest
- Stop: -15% or volume dies
- **Exit when retail stops buying**

## Position Sizing

| Account | Conservative | Aggressive |
|---------|--------------|------------|
| $50K | 5,000 shares ($1,500) | 15,000 shares ($4,500) |
| $100K | 10,000 shares ($3,000) | 30,000 shares ($9,000) |
| $200K | 20,000 shares ($6,000) | 50,000 shares ($15,000) |

**Rule of thumb:** 3-5% of account for high-conviction, 1-2% for speculative.

## Common Mistakes

1. **Chasing the first spike** — wait for pullback
2. **Holding too long** — these dump fast, take profits
3. **Using tight stops** — -5% stop gets hit by spread noise, use -15%
4. **Ignoring volume** — thin volume = no exit liquidity
5. **Going too big** — you ARE the market, size accordingly

## Alpaca-Specific Notes

- `extended_hours: true` required for premarket orders
- Bracket orders rejected in extended hours (use separate stop order)
- Stop orders rejected in extended hours (place at market open)
- Check `attributes` for `overnight_tradable` vs `overnight_halted`
- Use `feed="delayed_sip"` for live premarket data (iex shows stale)

## Example: SMTK June 5, 2026

- **Gap:** +119% premarket on scanner
- **Spread:** 59% ($0.251-$0.399)
- **Volume:** 2,796 shares (thin)
- **Verdict:** Tradeable at size if volume picks up at open
- **Entry:** Wait for pullback + gap up confirmation
- **Size:** 15,000 shares (~$5,000 = 5% of $100K account)
- **Target:** +50% ($0.495)
- **Stop:** -15% ($0.28)
