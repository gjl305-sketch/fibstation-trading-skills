#!/usr/bin/env python3
"""Verify stop protection on crypto positions - proactive detection for -2% to -5% range."""
import json
import urllib.request
import os
import sys

# Load credentials from config
config_path = os.path.expanduser('~/AppData/Local/hermes/config.yaml')
api_key = secret = ''
try:
    with open(config_path) as f:
        for line in f:
            line = line.strip()
            if line.startswith('ALPACA_API_KEY:'):
                api_key = line.split(':', 1)[-1].strip().strip('"')
            if line.startswith('ALPACA_SECRET_KEY:'):
                secret = line.split(':', 1)[-1].strip().strip('"')
except:
    pass

# Environment fallback
api_key = os.getenv('ALPACA_API_KEY') or os.getenv('APCA-API-KEY-ID') or api_key
secret = os.getenv('ALPACA_SECRET_KEY') or os.getenv('APCA-API-SECRET-KEY') or secret

def alpaca_get(path):
    url = f"https://paper-api.alpaca.markets{path}"
    req = urllib.request.Request(url)
    req.add_header('APCA-API-KEY-ID', api_key)
    req.add_header('APCA-API-SECRET-KEY', secret)
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        return json.loads(resp.read())
    except Exception as e:
        return {'error': str(e)}

def main():
    positions = alpaca_get('/v2/positions')
    if 'error' in positions:
        print(f"❌ Positions error: {positions['error']}")
        return
    
    crypto_positions = [p for p in positions if p.get('asset_class') == 'crypto']
    print(f"🛡️ Checking {len(crypto_positions)} crypto positions for stop protection...\n")
    
    issues = []
    for pos in crypto_positions:
        symbol = pos['symbol']
        pnl_pct = float(pos.get('unrealized_plpc', 0))
        
        # Check for linked sell orders
        orders = alpaca_get(f'/v2/orders?status=open&symbols={symbol}')
        sell_orders = [o for o in (orders if isinstance(orders, list) else []) if o.get('side') == 'sell']
        
        # Risk detection
        if pnl_pct < -0.05 and len(sell_orders) == 0:
            issues.append(f"🔴 {symbol}: P&L {pnl_pct*100:.1f}% UNPROTECTED - SYSTEM FAILURE")
        elif pnl_pct < -0.02 and len(sell_orders) == 0:
            issues.append(f"🟡 {symbol}: P&L {pnl_pct*100:.1f}% - consider stop placement")
        elif pnl_pct > 0.05 and len(sell_orders) == 0:
            issues.append(f"🟢 {symbol}: P&L +{pnl_pct*100:.1f}% - consider scale-out")
    
    if issues:
        for i in issues:
            print(i)
        print(f"\n⚠️ {len([i for i in issues if i.startswith('🔴')])} CRITICAL unprotected positions")
    else:
        print("✅ All positions have adequate stop protection")
        print("[SILENT]")

if __name__ == "__main__":
    main()