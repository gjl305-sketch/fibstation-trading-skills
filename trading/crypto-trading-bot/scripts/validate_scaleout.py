# Scale-Out Order Validator Script

This script validates that crypto scale-out orders (50% + 30% = 80%) are correctly placed.

```python
import json

def validate_scaleouts(orders, positions):
    """
    Check all crypto scale-out orders sum to ~80% of position qty.
    
    Args:
        orders: list of open orders from mcp_alpaca_get_orders
        positions: list of positions from mcp_alpaca_get_all_positions
    
    Returns:
        dict with symbol -> validation status
    """
    results = {}
    
    for pos in positions:
        if pos['asset_class'] != 'crypto':
            continue
        
        sym = pos['symbol'].replace('/', '_').replace('USD', 'USD')
        qty = float(pos['qty'])
        
        # Get all scale-out orders for this symbol
        scaleouts = [o for o in orders 
                     if o.get('symbol') == pos['symbol'] 
                     and 'scaleout' in o.get('client_order_id', '').lower()]
        
        if not scaleouts:
            results[sym] = {'status': 'MISSING', 'total_pct': 0, 'orders': []}
            continue
        
        total_qty = sum(float(o['qty']) for o in scaleouts)
        total_pct = (total_qty / qty) * 100
        
        results[sym] = {
            'status': 'OK' if 75 <= total_pct <= 85 else 'BUG',
            'total_pct': total_pct,
            'orders': [{
                'id': o['client_order_id'],
                'qty': float(o['qty']),
                'pct': (float(o['qty']) / qty) * 100
            } for o in scaleouts]
        }
    
    return results

# Usage in cron cycle:
# 1. Fetch orders: mcp_alpaca_get_orders(status='open')
# 2. Fetch positions: mcp_alpaca_get_all_positions()
# 3. Call validate_scaleouts(orders['result'], positions['result'])
# 4. If any show 'BUG', cancel and replace with correct quantities
```