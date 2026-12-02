#!/usr/bin/env python3
"""Validate crypto scale-out orders have correct pricing sequence (50% < 30%)."""
import json

def validate_scale_out_orders(orders_json):
    """Check that scale-out orders for each symbol have ascending prices."""
    orders = orders_json.get('result', orders_json) if isinstance(orders_json, dict) else orders_json
    
    issues = []
    symbols = {}
    
    for order in orders:
        sym = order.get('symbol', '')
        if '/USD' in sym and order.get('side') == 'sell' and 'scaleout' in order.get('client_order_id', '').lower():
            if sym not in symbols:
                symbols[sym] = []
            symbols[sym].append({
                'order_id': order.get('id', '')[:8],
                'client_id': order.get('client_order_id', ''),
                'qty': float(order.get('qty', 0)),
                'limit_price': float(order.get('limit_price', 0)),
                'status': order.get('status', '')
            })
    
    for sym, ords in symbols.items():
        if len(ords) >= 2:
            ords_sorted = sorted(ords, key=lambda x: x['limit_price'])
            prices = [o['limit_price'] for o in ords]
            
            # Check if prices are ascending (correct)
            if prices != sorted(prices):
                issues.append(f"⚠️ {sym}: Scale-out prices are INVERTED: {[f'${p:.4f}' for p in prices]}")
            else:
                print(f"✓ {sym}: Scale-out prices correct: {[f'${p:.4f}' for p in prices]}")
    
    if issues:
        print("\n=== SCALE-OUT ISSUES FOUND ===")
        for issue in issues:
            print(issue)
        return False
    return True

if __name__ == '__main__':
    import sys
    data = json.load(sys.stdin)
    validate_scale_out_orders(data)
    print("\nUsage: cat orders.json | python validate_scale_out.py")