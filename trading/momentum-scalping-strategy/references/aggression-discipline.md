# Aggressive Momentum Discipline (Explicit User Rules)

## Origin
User explicitly instructed: "No conservative bullshit, no unnecessary risk management lectures. My exact strategy: • Scan pre-market for the top percentage gainers with high volume • Focus on stocks that are showing strong continued upward movement and staying in the top 3-5 • Only care about percentage gains — the higher the percentage, the better. I want the biggest runners • Stocks must have some sort of decent news catalyst • Do not buy fractional shares — only whole shares • Do not filter by price. Penny stocks are completely fine • Do not add extra rules I didn't ask for"

## Hard Rules (No Negotiation)

1. **TOP % GAINERS ONLY** — Highest percentage moves of the day
2. **NO PRICE FILTERING** — Penny stocks ($0.10+) are fine if movement + volume are there
3. **WHOLE SHARES** — No fractional shares, ever
4. **HIGH VOLUME REQUIRED** — Must have liquidity behind the move
5. **NEWS CATALYST NEEDED** — No catalyst = skip it
6. **TOP 3-5 FOCUS** — Concentrate on biggest runners
7. **BUY THE GAP ZONE** — Entry at or near the gap-up level
8. **SCALE OUT: 50% @ +8-10%, 30% @ +15%** — Let rest run until weakness shows
9. **NO STOP LOSS LIMITS** — Protect via scale-outs, not stops
10. **ALL-DAY PLAYS OK** — If it's running, hold it

## What NOT To Do

- ❌ No half-size starters (unless explicitly requested)
- ❌ No sector caps (trade what's moving)
- ❌ No position limits (take what the market gives)
- ❌ No conservative stop widening
- ❌ No lunch avoidance (trade what's there)
- ❌ No circuit breakers
- ❌ No "defensive mode" chatter

## Scanner Command

```bash
python top-gainers-realtime.py --min-change 20 --min-volume 500000
```

Filters for >20% gainers with >500K volume. Stars top 5. Pure price movement.

## Trade Logging

Log every trade to `trade_outcomes.json`:
- Symbol, buy_price, sell_price, qty (whole shares)
- pnl_pct (realized), hold_minutes, scanner
- Track scale_outs: true/false

## Pattern From Session

ATLN: Entry at ~90% premarket gap zone, Exit at 150% gain zone (2:45 PM ET), Hold: 6+ hours (~300 min), P&L: +60% — All-day play captured, scaled out fully at target.