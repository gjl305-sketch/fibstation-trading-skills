#!/usr/bin/env python3
"""Template: Process cached option chain data and score monthly fractal setups.

Usage:
    # After MCP tools store chain data to cache (call_*.txt files)
    python templates/process_cached_chains.py
    
This implements the write_file → terminal pattern for cron execution.
Handles:
- Line-number prefix stripping (read_file artifact)
- Double-encoded JSON in cached MCP results
- OCC symbol parsing (18-char format)
- 7-factor scoring model
- Cross-ETF divergence detection
"""
import json, math, os
from datetime import date, datetime

TODAY = date(2026, 6, 22)

def parse_occ(sym):
    """Parse 18-char OCC symbol -> (UL, expiry_date, type, strike)"""
    c = sym.split('_')[0]
    if len(c) < 18:
        return None, None, None, None
    try:
        ul = c[:3]
        exp = datetime.strptime(c[3:9], '%y%m%d').date()
        typ = 'call' if c[9] == 'C' else 'put'
        strike = int(c[10:]) / 1000.0
        return ul, exp, typ, strike
    except:
        return None, None, None, None

def score_contract(data, underlying_price, ul):
    """7-factor scoring model."""
    greeks = data.get('greeks') or {}
    iv = data.get('impliedVolatility') or 0
    delta = abs(greeks.get('delta', 0) or 0)
    theta = greeks.get('theta', 0) or 0
    quote = data.get('latestQuote') or {}
    bp, ap = quote.get('bp', 0) or 0, quote.get('ap', 0) or 0
    premium = (bp + ap) / 2 if bp and ap else 0
    sym = data.get('symbol', '')
    parsed_ul, exp, typ, strike = parse_occ(sym)
    if not exp:
        return None
    dte = (exp - TODAY).days
    if dte < 0 or dte > 60:
        return None
    otm_pct = ((underlying_price - strike) / underlying_price * 100) if typ == 'put' else ((strike - underlying_price) / underlying_price * 100)
    spread_pct = ((ap - bp) / premium * 100) if premium > 0 and ap > 0 and bp > 0 else 999
    vol = data.get('dailyBar', {}).get('v', 0) or 0
    oi_proxy = data.get('dailyBar', {}).get('n', 100) or 100
    vol_oi = vol / max(oi_proxy, 1)
    
    f1 = 10 if 0.15 <= delta <= 0.40 else 7 if 0.40 < delta <= 0.55 else 5 if 0.10 <= delta < 0.15 else 2
    f2 = 10 if 0.20 <= iv <= 0.35 else 7 if 0.15 <= iv < 0.20 else 5 if 0.35 < iv <= 0.45 else 2
    f3 = min(10, math.log10(vol) * 2.5) if vol > 0 else 2
    f4 = 10 if spread_pct <= 2 else 7 if spread_pct <= 5 else 4 if spread_pct <= 10 else 1
    f5 = 10 if premium > 0 and abs(theta) / premium <= 0.05 else 7 if premium > 0 and abs(theta) / premium <= 0.10 else 4 if premium > 0 and abs(theta) / premium <= 0.15 else 2
    f6 = 10 if 30 <= dte <= 45 else 10 if 2 <= dte <= 5 else 8 if dte == 1 or dte == 6 else 7 if 7 <= dte <= 14 else 6 if 15 <= dte <= 21 else 7 if 22 <= dte <= 30 else 6 if 45 < dte <= 60 else 3
    f7 = 10 if 0.5 <= otm_pct <= 3 else 5 if otm_pct < 0.5 else 7 if 3 < otm_pct <= 5 else 3
    
    total = f1 + f2 + f3 + f4 + f5 + f6 + f7
    return {'symbol': sym, 'underlying': ul, 'type': typ, 'strike': strike, 'dte': dte,
            'delta': delta, 'iv': iv, 'theta': theta, 'vol': vol, 'vol_oi': vol_oi,
            'premium': premium, 'spread_pct': spread_pct, 'score': total}

def load_chain_file(filepath):
    """Load chain from cache file with double-encoded JSON handling."""
    with open(filepath, 'r') as f:
        raw = f.read()
    if raw and raw[0] != '{':
        raw = raw[raw.find('{'):]
    outer = json.loads(raw)
    result_str = outer.get('result', raw)
    inner = json.loads(result_str) if isinstance(result_str, str) else result_str
    snapshots = inner.get('snapshots', {})
    for sym, data in snapshots.items():
        data['symbol'] = sym
    return snapshots

def main():
    cache_dir = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'hermes', 'cache', 'terminal', 'hermes-results')
    all_results = []
    
    for f in os.listdir(cache_dir):
        if not (f.startswith('call_') and f.endswith('.txt')):
            continue
        fpath = os.path.join(cache_dir, f)
        try:
            snapshots = load_chain_file(fpath)
            for sym, data in snapshots.items():
                ul = sym[:3]
                ul_price = 740 if ul == 'QQQ' else 750
                scored = score_contract(data, ul_price, ul)
                if scored and scored['score'] >= 45:
                    all_results.append(scored)
        except: pass
    
    all_results.sort(key=lambda x: x['score'], reverse=True)
    fractal = [r for r in all_results if 30 <= r['dte'] <= 45 and r['score'] >= 55]
    momentum = [r for r in all_results if 0 <= r['dte'] <= 14 and r['score'] >= 55]
    
    # Cross-ETF divergence
    qqq_puts = sum(1 for r in all_results[:30] if r['underlying'] == 'QQQ' and r['type'] == 'put')
    qqq_calls = sum(1 for r in all_results[:30] if r['underlying'] == 'QQQ' and r['type'] == 'call')
    spy_puts = sum(1 for r in all_results[:30] if r['underlying'] == 'SPY' and r['type'] == 'put')
    spy_calls = sum(1 for r in all_results[:30] if r['underlying'] == 'SPY' and r['type'] == 'call')
    
    print(f"SIGNAL: {'CONSENSUS BEARISH' if qqq_puts > qqq_calls and spy_puts > spy_calls else 'MIXED'}")
    print(f"Fractal setups ≥55: {len(fractal)}")
    for r in fractal[:5]:
        print(f"  {r['symbol']} {r['type']} K{r['strike']:.0f} DTE:{r['dte']} Score:{r['score']}")

if __name__ == '__main__': main()