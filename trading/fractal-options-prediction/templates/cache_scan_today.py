#!/usr/bin/env python3
"""Scan cached MCP chain files for July monthly fractal setups (25-45 DTE)"""
import json, math, os
from datetime import datetime, date

TODAY = date(2026, 6, 11)
QQQ_PRICE = 740.0
SPY_PRICE = 750.0
CACHE_DIR = r"C:\Users\germi\AppData\Local\hermes\cache\terminal\hermes-results"

def load_all_chains():
    """Load all July expiry chain files from cache directory"""
    all_snaps = {}
    for fname in os.listdir(CACHE_DIR):
        if fname.startswith('call_') and fname.endswith('.txt'):
            fpath = os.path.join(CACHE_DIR, fname)
            try:
                with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                    raw = f.read()
                if raw[0] != '{':
                    idx = raw.find('{')
                    raw = raw[idx:] if idx >= 0 else '{}'
                depth = 0
                end = 0
                for i, ch in enumerate(raw):
                    if ch == '{': depth += 1
                    elif ch == '}':
                        depth -= 1
                        if depth == 0: end = i + 1; break
                clean = raw[:end]
                outer = json.loads(clean)
                inner = json.loads(outer.get('result', '{}'))
                snaps = inner.get('snapshots', {})
                for sym, data in snaps.items():
                    c = sym.split('_')[0]
                    if len(c) >= 18 and '2607' in c:
                        all_snaps[sym] = data
            except Exception as e:
                continue
    return all_snaps

def parse_oc_symbol(sym):
    c = sym.split('_')[0]
    if len(c) < 18: return None, None, None, None
    ul = c[:3]
    try:
        exp = datetime.strptime(c[3:9], '%y%m%d').date()
    except:
        return None, None, None, None
    typ = 'call' if c[9] == 'C' else 'put'
    strike = int(c[10:]) / 1000.0
    return ul, exp, typ, strike

def score_contract(sym, data, ul_price):
    ul, exp, typ, strike = parse_oc_symbol(sym)
    if ul is None: return 0, {}
    dte = (exp - TODAY).days
    if dte < 0: return 0, {}
    
    greeks = data.get('greeks', {}) or {}
    iv = data.get('impliedVolatility', 0) or 0
    delta = abs(greeks.get('delta', 0))
    theta = greeks.get('theta', 0) or 0
    
    daily = data.get('dailyBar', {}) or {}
    vol = daily.get('v', 0) or 0
    prev_vol = (data.get('prevDailyBar') or {}).get('v', 1) or 1
    vol_oi = vol / max(prev_vol, 1) if prev_vol > 0 else 0
    
    quote = data.get('latestQuote', {}) or {}
    bp = quote.get('bp', 0) or 0
    ap = quote.get('ap', 0) or 0
    premium = (bp + ap) / 2 if bp and ap else 0
    spread_pct = ((ap - bp) / bp * 100) if bp and ap and bp > 0 else 99
    
    # 7-factor scoring
    delta_score = 10 if 0.15 <= delta <= 0.40 else 7 if 0.40 < delta <= 0.55 else 5 if 0.10 <= delta < 0.15 else 2 if delta > 0 else 0
    iv_pct = iv * 100
    iv_score = 10 if 20 <= iv_pct <= 35 else 7 if 15 <= iv_pct < 20 else 5 if 35 < iv_pct <= 45 else 3 if 45 < iv_pct <= 80 else 2
    vol_score = min(10, math.log10(max(vol, 1)) * 2.5) if vol > 0 else 0
    spread_score = 10 if spread_pct <= 2 else 7 if spread_pct <= 5 else 4 if spread_pct <= 10 else 1
    theta_ratio = abs(theta) / premium if premium > 0 else 1
    theta_score = 10 if theta_ratio <= 0.05 else 7 if theta_ratio <= 0.10 else 4 if theta_ratio <= 0.15 else 2
    
    if 30 <= dte <= 45:
        dte_score = 10
    elif 25 <= dte < 30:
        dte_score = 8
    elif 1 <= dte < 25:
        dte_score = 3
    else:
        dte_score = 6
    
    otm_pct = abs(strike - ul_price) / ul_price * 100
    otm_score = 10 if 0.5 <= otm_pct <= 3.0 else 5 if otm_pct < 0.5 else 7 if 3.0 < otm_pct <= 5.0 else 3
    
    total = delta_score + iv_score + vol_score + spread_score + theta_score + dte_score + otm_score
    
    return total, {
        'symbol': sym, 'ul': ul, 'type': typ, 'strike': strike, 'dte': dte,
        'iv': round(iv_pct, 1), 'vol': vol, 'vol_oi': round(vol_oi, 1),
        'spread_pct': round(spread_pct, 2), 'delta': round(delta, 3),
        'premium': round(premium, 2), 'otm_pct': round(otm_pct, 2)
    }

print(f"Loading all July 2026 chain data from cache...")
all_snaps = load_all_chains()
print(f"Total July contracts loaded: {len(all_snaps)}")

results = []
for sym, data in all_snaps.items():
    ul, exp, typ, strike = parse_oc_symbol(sym)
    if ul is None: continue
    ul_price = QQQ_PRICE if ul == 'QQQ' else SPY_PRICE
    score, details = score_contract(sym, data, ul_price)
    if score >= 55 and 25 <= details['dte'] <= 45:
        results.append((score, details))

results.sort(key=lambda x: x[0], reverse=True)

print(f"\n{'='*80}")
print(f"JULY MONTHLY FRACTAL SCAN — {TODAY}")
print(f"{'='*80}")

fractal = results
if fractal:
    print(f"\nFRACTAL SETUPS (25-45 DTE, score≥55): {len(fractal)} contracts")
    for score, det in fractal[:10]:
        print(f"  {det['symbol']} | {det['ul']} {det['strike']:.0f}{det['type'][0].upper()} | DTE:{det['dte']} | Score:{score:.0f} | IV:{det['iv']}% | Vol:{det['vol']} | V/OI:{det['vol_oi']}x | Δ:{det['delta']:.3f}")
else:
    print("[SILENT]")
    exit(0)

extreme_vol = [(s, d) for s, d in fractal if d['vol_oi'] >= 3.0]
if extreme_vol:
    print(f"\nINSTITUTIONAL ACCUMULATION (V/OI≥3x, fractal zone): {len(extreme_vol)} contracts")
    for score, det in extreme_vol[:5]:
        print(f"  {det['symbol']} | {det['ul']} {det['strike']:.0f}{det['type'][0].upper()} | V/OI:{det['vol_oi']}x | Score:{score:.0f} | IV:{det['iv']}%")

qqq_puts = sum(1 for s, d in fractal if d['ul'] == 'QQQ' and d['type'] == 'put')
qqq_calls = sum(1 for s, d in fractal if d['ul'] == 'QQQ' and d['type'] == 'call')
spy_puts = sum(1 for s, d in fractal if d['ul'] == 'SPY' and d['type'] == 'put')
spy_calls = sum(1 for s, d in fractal if d['ul'] == 'SPY' and d['type'] == 'call')
print(f"\nCross-ETF Divergence:")
print(f"  QQQ: {qqq_puts} puts / {qqq_calls} calls in fractal zone")
print(f"  SPY: {spy_puts} puts / {spy_calls} calls in fractal zone")

with open('july_fractal_results.json', 'w') as f:
    json.dump({'date': str(TODAY), 'fractal_setups': [(s, d) for s, d in fractal], 'extreme_vol': extreme_vol}, f, indent=2, default=str)