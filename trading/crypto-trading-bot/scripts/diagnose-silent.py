#!/usr/bin/env python3
"""Check why scanner returned [SILENT] - minimal viable diagnostic"""
import json, urllib.request, os
from datetime import datetime, timezone

# CoinGecko - public API, no auth needed
url = ('https://api.coingecko.com/api/v3/coins/markets?'
       'vs_currency=usd&order=volume_desc&per_page=30&page=1&'
       'sparkline=false&price_change_percentage=1h,24h')
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=15) as resp:
        coins = json.loads(resp.read())
except:
    print("[ERROR] CoinGecko unreachable")
    exit(1)

# Check for volume spikes
print("=== VOLUME SPIKE CHECK ===")
for c in coins[:15]:
    vol = c.get('total_volume', 0)
    chg1h = c.get('price_change_percentage_1h_in_currency') or 0
    chg24h = c.get('price_change_percentage_24h_in_currency') or 0
    sym = c.get('symbol', '').upper()
    if vol >= 100000000 and abs(chg1h) >= 0.5:
        print(f"  {sym}: vol=${vol/1e6:.0f}M  1h={chg1h:+.2f}%  24h={chg24h:+.2f}%")

print("\n[SILENT] means: no pair had ALL THREE conditions:")
print("  1. Volume > $100M")
print("  2. |1h change| >= 0.5%")
print("  3. Alpaca MACD (would need bars API)")