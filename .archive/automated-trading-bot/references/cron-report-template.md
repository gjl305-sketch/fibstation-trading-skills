# Cron Job Report Template

Standardized output format for agent-driven cron jobs (`trading-bot-monitor`, `trading-bot-eod-cleanup`, `trading-day-review`).

## Report Structure

```
============================================================
MOMENTUM TRADING BOT - CRON JOB REPORT
============================================================
Timestamp: YYYY-MM-DD HH:MM:SS TZ
Market Status: OPEN/CLOSED (Next open: ...)

ACCOUNT SUMMARY
----------------------------------------
Equity:          $  XXX,XXX.XX
Buying Power:    $  XXX,XXX.XX
Cash:            $  XXX,XXX.XX
Daytrade Count:  N
Pattern Day Trader: True/False

RULE COMPLIANCE
----------------------------------------
Positions:       N / 10 max  [OK | *** VIOLATED ***]
Orders Today:    N / 15 max  [OK | *** VIOLATED ***]
Daily P&L:       X.XX% / -3% max  [OK | *** VIOLATED ***]
3-Loss Circuit:  N / 3 in 2h  [OK | *** TRIGGERED ***]
Penny Circuit:   N / 2  [OK | *** TRIGGERED ***]
TRADIER Token:   CONFIGURED / NOT CONFIGURED  [*** SCANNING DISABLED ***]

OPEN POSITIONS
----------------------------------------
  SYMBOL     QTY @ ENTRY -> CURRENT | P&L: $±XX.XX (±X.XX%) [ACTION FLAGS]

ACTIONS REQUIRED AT MARKET OPEN
----------------------------------------
1. ACTION - Reason
2. ACTION - Reason
...

TRADING RESTRICTIONS TODAY
----------------------------------------
- Restriction details

NEXT CRON RUN
----------------------------------------
Recommend running again at HH:MM TZ to...
============================================================
```

## Position Action Flags

| Flag | Trigger |
|------|---------|
| `[STOP LOSS HIT]` | P&L ≤ -8% |
| `[SCALE-OUT 50%]` | P&L ≥ +5% |
| `[SCALE-OUT 30%]` | P&L ≥ +10% |
| `[TRAIL 3%]` | P&L ≥ +$500 |
| `[BREAKEVEN STOP]` | P&L ≥ +$250 |

## Python Report Generator

```python
def generate_cron_report(account, positions, clock, orders_today, tradier_configured):
    et = pytz.timezone('US/Eastern')
    now_et = datetime.now(et)
    
    lines = [
        "=" * 60,
        "MOMENTUM TRADING BOT - CRON JOB REPORT",
        "=" * 60,
        f"Timestamp: {now_et.strftime('%Y-%m-%d %H:%M:%S %Z')}",
        f"Market Status: {'OPEN' if clock.is_open else 'CLOSED'} (Next open: {clock.next_open})",
        "",
        "ACCOUNT SUMMARY",
        "-" * 40,
        f"Equity:          ${float(account.equity):>12,.2f}",
        f"Buying Power:    ${float(account.buying_power):>12,.2f}",
        f"Cash:            ${float(account.cash):>12,.2f}",
        f"Daytrade Count:  {account.daytrade_count}",
        f"Pattern Day Trader: {account.pattern_day_trader}",
        "",
        "RULE COMPLIANCE",
        "-" * 40,
        f"Positions:       {len(positions)} / 10 max  {'** VIOLATED **' if len(positions) > 10 else 'OK'}",
        f"Orders Today:    {orders_today} / 15 max  {'** VIOLATED **' if orders_today > 15 else 'OK'}",
        # ... daily P&L, circuit breakers
        f"TRADIER Token:   {'CONFIGURED' if tradier_configured else 'NOT CONFIGURED'}  {'*** SCANNING DISABLED ***' if not tradier_configured else ''}",
        "",
        "OPEN POSITIONS",
        "-" * 40,
    ]
    
    for p in positions:
        sym = p.symbol
        qty = float(p.qty)
        entry = float(p.avg_entry_price)
        mv = float(p.market_value)
        upl = float(p.unrealized_pl)
        upp = float(p.unrealized_plpc) * 100
        cp = mv / qty if qty else 0
        
        flag = ""
        if upp <= -8: flag = " [STOP LOSS HIT]"
        elif upp >= 10: flag = " [SCALE-OUT 30%]"
        elif upp >= 5: flag = " [SCALE-OUT 50%]"
        
        lines.append(f"  {sym:8s} {qty:>10.4f} @ ${entry:>7.2f} -> ${cp:>7.4f} | P&L: ${upl:>+8.2f} ({upp:>+6.2f}%){flag}")
    
    # Add actions, restrictions, next run
    return "\n".join(lines)
```

## Usage in Scripts

The `trading-bot-monitor` cron job (agent-driven, runs every 3 min during market hours) should output this format. When run in `no_agent=True` mode, output `[SILENT]` if no violations/actions needed.

## Sample Output (from 2026-06-08 04:40 ET run)

See the session that produced this reference file for the actual output with real data.