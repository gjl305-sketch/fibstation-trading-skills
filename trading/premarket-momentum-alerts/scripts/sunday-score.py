#!/usr/bin/env python3
"""
Reusable Sunday overnight premarket scan script.
Scores candidates and outputs alertable setups.
Works with curl-fetched JSON (movers.json, snapshots.json) or direct API calls.
"""
import json
import os

# Paths for curl workflow or direct API
MOVERS_FILE = "movers.json"
SNAPSHOTS_FILE = "snapshots.json"

def load_snapshots():
    """Load snapshots from file (curl pre-fetch) or return empty"""
    try:
        with open(SNAPSHOTS_FILE) as f:
            return json.load(f)
    except:
        return {}

def score_symbol(sym, snap):
    """Score a single symbol based on Sunday overnight criteria"""
    db = snap.get('dailyBar', {})
    pdb = snap.get('prevDailyBar', {})
    lt = snap.get('latestTrade', {})
    
    price = lt.get('p') or db.get('c', 0)
    prev_close = pdb.get('c', 0)
    prev_vol = pdb.get('v', 0)
    vol = db.get('v', 0)
    
    # Skip invalid
    if not price or not prev_close or price < 0.50:
        return None
    
    gap = (price - prev_close) / prev_close * 100
    vol_ratio = vol / prev_vol if prev_vol > 0 else 0
    
    # Skip thin volume
    if vol < 10000:
        return None
    
    if gap <= 0:
        return None
    
    # Score: Sunday threshold = 50
    vol_score = 30 if vol_ratio > 100 else (20 if vol_ratio > 50 else (15 if vol_ratio > 20 else (10 if vol_ratio > 10 else (5 if vol_ratio > 5 else (2 if vol_ratio > 2 else 0))))
    mom_score = 25 if gap > 100 else (20 if gap > 50 else (15 if gap > 20 else (10 if gap > 10 else (5 if gap > 5 else 0))))
    float_score = 10  # unknown float = neutral
    
    total = vol_score + mom_score + float_score
    
    return {
        'symbol': sym,
        'price': round(price, 2),
        'prev_close': round(prev_close, 2),
        'gap_pct': round(gap, 1),
        'volume': vol,
        'prev_volume': prev_vol,
        'vol_ratio': round(vol_ratio, 1),
        'vol_score': vol_score,
        'mom_score': mom_score,
        'float_score': float_score,
        'total': total
    }

def main():
    snaps = load_snapshots()
    
    candidates = []
    for sym, snap in snaps.items():
        result = score_symbol(sym, snap)
        if result:
            candidates.append(result)
    
    candidates.sort(key=lambda x: x['total'], reverse=True)
    
    alertable = [c for c in candidates if c['total'] >= 50]
    
    print(f"Scanned: {len(candidates)}, Alertable (score>=50): {len(alertable)}")
    
    for c in alertable[:5]:
        print(f"{c['symbol']}: ${c['price']:.2f} gap {c['gap_pct']:+.1f}% vol {c['vol_ratio']}x score {c['total']}")
    
    return alertable

if __name__ == "__main__":
    main()