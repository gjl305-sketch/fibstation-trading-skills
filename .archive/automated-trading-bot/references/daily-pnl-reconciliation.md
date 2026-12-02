# Daily P&L Reconciliation Patterns

Patterns for calculating daily P&L from Alpaca fills when `execute_code` is unavailable (cron jobs, no_agent scripts).

## Terminal-friendly P&L Extraction

### Extract TODAY'S fills only
```bash
# Get last 100 fills, filter to today via grep
mcp_alpaca_get_account_activities activity_types=[\"FILL\"] page_size=100 | \
  grep -o '"transaction_time":"[0-9-]*T[0-9:]*' | head -20
```

### Calculate matched P&L in terminal (no Python)
```bash
# For a single ticker: sum buys and sells separately
python3 -c "
import sys, json
data = json.load(sys.stdin)['result']
today = '$(date -u +%Y-%m-%d)'

buys = [x for x in data if x['side']=='buy' and today in x['transaction_time']]
sells = [x for x in data if x['side']=='sell' and today in x['transaction_time']]

buy_total = sum(float(x['qty']) * float(x['price']) for x in buys)
sell_total = sum(float(x['qty']) * float(x['price']) for x in sells)
print(f'${sell_total:.2f} - ${buy_total:.2f} = ${sell_total - buy_total:+.2f}')
" < fills.json
```

## Common Reconciliation Gotchas

### FIFO Doesn't Apply Simply
The Alpaca fills API returns individual fills, not matched pairs. For intra-day scalps:
- Match buy → sell by timestamp proximity
- Multiple buys may fill before one sell (dollar-cost averaging)
- Use quantity totals if positions were fully closed

### Partial Fill Tracking
Fields to watch:
- `qty` = total order quantity
- `cum_qty` = filled quantity so far  
- `leaves_qty` = remaining to fill

For scale-outs, the monitor places multiple market sells. Track `cum_qty` to know what's been exited.

### Held-for-Orders Reduces Available Quantity
After stop placement, `qty_available = remaining - held_for_orders`.
Check before placing scale-out sells or the order fails with qty_available=0.