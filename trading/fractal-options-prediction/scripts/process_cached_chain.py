#!/usr/bin/env python3
"""
Process cached MCP chain data for fractal options scan.
Use in cron context when MCP tools unavailable or for historical analysis.

Usage: python process_cached_chain.py <path_to_cached_json>
"""
import json, sys, re
from datetime import datetime

def load_cached_chain(path):
    raw = open(path, 'r').read()
    if raw[0] != '{':
        idx = raw.find('{')
        if idx >= 0: raw = raw[idx:]
    outer = json.loads(raw)
    if 'result' in outer and outer['result']:
        inner = json.loads(outer['result'])
        return inner.get('snapshots', {})
    return outer.get('snapshots', {})

def parse_oc_symbol(sym):
    m = re.match(r'([A-Z]+)(\d{6})([CP])(\d{8})', sym)
    if not m: return None, None, None, None
    ul, exp_str, typ, strike_str = m.groups()
    strike = int(strike_str) / 1000
    dte_map = {'0610': 1, '0611': 2, '0612': 3, '0615': 6, '0617': 8, '0710': 21, '0717': 28}
    dte = dte_map.get(exp_str[2:], 0)
    return ul, dte, 'Call' if typ == 'C' else 'Put', strike

def score_setup(s):
    score = 0
    # Delta Quality (0-10)
    da = abs(s['delta'])
    if 0.15 <= da <= 0.40: score += 10
    elif 0.40 < da <= 0.55: score += 7
    else: score += 2
    # IV Reasonableness (0-10)
    if s['iv'] is not None:
        if 20 <= s['iv'] <= 35: score += 10
        elif 15 <= s['iv'] < 20 or 35 < s['iv'] <= 45: score += 7
        elif s['iv'] < 20: score += 1
        else: score += 3
    # Volume (0-10)
    score += min(10, s['vol'] / 1000 * 2.5)
    # Spread (0-10)
    if s['spread'] <= 2: score += 10
    elif s['spread'] <= 5: score += 7
    elif s['spread'] <= 10: score += 4
    else: score += 1
    # Theta Efficiency (0-10)
    if s['ask'] > 0 and s['theta']:
        te = abs(s['theta']) / s['ask']
        if te <= 0.05: score += 10
        elif te <= 0.10: score += 7
        elif te <= 0.15: score += 4
        else: score += 2
    # DTE Sweet Spot (0-10)
    if 30 <= s['dte'] <= 45: score += 10
    elif 2 <= s['dte'] <= 7: score += 10
    elif 8 <= s['dte'] <= 14: score += 7
    else: score += 3
    # OTM Distance (0-10)
    ulp = 740 if s['ul'] == 'QQQ' else 748  # adjust as needed
    otm = abs(s['strike'] - ulp) / ulp * 100
    if 0.5 <= otm <= 3: score += 10
    elif otm < 0.5: score += 5
    elif 3 < otm <= 5: score += 7
    else: score += 3
    return score

def main(cache_path):
    snapshots = load_cached_chain(cache_path)
    setups = []
    for sym, d in snapshots.items():
        ul, dte, typ, strike = parse_oc_symbol(sym)
        if dte is None or dte <= 0: continue
        g = d.get('greeks', {}) or {}
        lq = d.get('latestQuote', {}) or {}
        db = d.get('dailyBar', {}) or {}
        vol_oi = db.get('v', 0) / db.get('n', 1) if db.get('n') else 0
        spread = (lq.get('ap', 0) - lq.get('bp', 0)) / ((lq.get('ap', 0) + lq.get('bp', 0)) / 2) * 100 if (lq.get('ap', 0) + lq.get('bp', 0)) else 999
        setups.append({
            'symbol': sym, 'ul': ul, 'dte': dte, 'type': typ, 'strike': strike,
            'delta': g.get('delta', 0), 'theta': g.get('theta', 0),
            'iv': d.get('impliedVolatility', 0), 'ask': lq.get('ap', 0),
            'bid': lq.get('bp', 0), 'vol': db.get('v', 0), 'oi': db.get('n', 0),
            'vol_oi': vol_oi, 'spread': spread
        })
    for s in setups: s['score'] = score_setup(s)
    setups.sort(key=lambda x: x['score'], reverse=True)
    
    high_conv = [s for s in setups if s['score'] >= 62]
    extreme = [s for s in setups if s['vol_oi'] > 25]
    
    print(f"HIGH CONVICTION (Score >= 62): {len(high_conv)} setups")
    for s in high_conv[:5]:
        print(f"  {s['symbol']} {s['type']} {int(s['strike'])} {s['dte']}DTE | IV:{s['iv']*100:.0f}% Vol/OI:{s['vol_oi']:.1f}x Score:{s['score']:.1f}")
    
    if extreme:
        print(f"\nEXTREME VOL/OI (>25x): {len(extreme)}")
        for s in extreme[:3]: print(f"  {s['symbol']}: {s['vol_oi']:.1f}x")

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results\scan_results_0619.json')