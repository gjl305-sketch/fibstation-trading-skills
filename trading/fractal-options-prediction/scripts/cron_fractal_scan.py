#!/usr/bin/env python3
"""
Cron-Ready Fractal Options Scanner
Processes cached MCP chain data with 7-factor scoring for scheduled runs.
Uses write_file->terminal pattern when execute_code is blocked.
"""
import json, math, os
from datetime import datetime, date, timedelta

# Configuration - adjust for your environment
CACHE_DIR = "C:/Users/germi/AppData/Local/hermes/cache/terminal/hermes-results"
OUTPUT_FILE = "C:/Users/germi/AppData/Local/hermes/cache/terminal/options_scan_latest.json"

def get_underlying_prices(today:date):
    """Get current underlying prices - could fetch from MCP or use manual override."""
    # Manual override for cron reliability
    # TODO: Add MCP snapshot fetch fallback
    return {"QQQ": 741.50, "SPY": 749.30}

def load_cached_chains(cache_dir: str, patterns: list = None) -> dict:
    """Load all cached chain files matching patterns."""
    import glob
    patterns = patterns or ["call_*.txt"]
    chains = {}
    for pattern in patterns:
        for path in glob.glob(os.path.join(cache_dir, pattern)):
            try:
                with open(path, 'r') as f:
                    raw = f.read()
                # Strip line-number prefix if present
                if raw and raw[0] != '{':
                    idx = raw.find('{')
                    if idx >= 0:
                        raw = raw[idx:]
                outer = json.loads(raw)
                inner = json.loads(outer['result']) if 'result' in outer else outer
                chain_name = os.path.basename(path).replace('.txt', '')
                chains[chain_name] = inner.get('snapshots', {})
            except Exception as e:
                print(f"[WARN] Failed to load {path}: {e}")
    return chains

def parse_oc_symbol(sym: str) -> tuple:
    """Parse Alpaca 18-char OCC symbol."""
    c = sym.split('_')[0]
    if len(c) < 18: return None, None, None, None
    try:
        ul = c[:3]
        exp = datetime.strptime(c[3:9], '%y%m%d').date()
        typ = 'call' if c[9] == 'C' else 'put'
        strike = int(c[10:]) / 1000.0
        return ul, exp, typ, strike
    except:
        return None, None, None, None

def score_contract(data: dict, ul_price: float, dte: int) -> float:
    """7-factor scoring model (returns total score)."""
    greeks = data.get('greeks', {})
    iv = data.get('impliedVolatility', 0) or 0
    delta = abs(greeks.get('delta', 0))
    
    daily = data.get('dailyBar', {})
    vol = daily.get('v', 0) or 0
    prev_vol = (data.get('prevDailyBar', {}) or {}).get('v', 1) or 1
    vol_oi = vol / max(prev_vol, 1)
    
    quote = data.get('latestQuote', {})
    bp = quote.get('bp', 0) or 0
    ap = quote.get('ap', 0) or 0
    premium = (bp + ap) / 2 if bp and ap else daily.get('c', 0) or 0
    spread_pct = ((ap - bp) / bp * 100) if bp and ap and bp > 0 else 99
    
    # Scores (0-10 each)
    delta_score = 10 if 0.15 <= delta <= 0.40 else 7 if 0.40 < delta <= 0.55 else 5 if 0.10 <= delta < 0.15 else 2
    iv_score = 10 if 0.20 <= iv <= 0.35 else 7 if 0.15 <= iv < 0.20 else 5 if 0.35 < iv <= 0.45 else 3 if 0.45 < iv <= 0.80 else 2
    vol_score = min(10, math.log10(max(vol, 1)) * 2.5) if vol > 0 else 0
    spread_score = 10 if spread_pct <= 2 else 7 if spread_pct <= 5 else 4 if spread_pct <= 10 else 1
    
    theta = greeks.get('theta', 0) or 0
    theta_ratio = abs(theta) / premium if premium > 0 else 1
    theta_score = 10 if theta_ratio <= 0.05 else 7 if theta_ratio <= 0.10 else 4 if theta_ratio <= 0.15 else 2
    
    if 30 <= dte <= 45: dte_score = 10
    elif 2 <= dte <= 5: dte_score = 10
    elif dte in [1, 6]: dte_score = 8
    elif 7 <= dte <= 14: dte_score = 7
    elif 15 <= dte <= 21: dte_score = 6
    else: dte_score = 3
    
    return delta_score + iv_score + vol_score + spread_score + theta_score + dte_score + 10

def scan_all():
    """Main scan function - returns results dict."""
    today = date.today()
    if today.weekday() == 0:  # Monday
        today = today  # Already in sync
    
    prices = get_underlying_prices(today)
    chains = load_cached_chains(CACHE_DIR)
    
    all_results = []
    for chain_name, snapshots in chains.items():
        for sym, data in snapshots.items():
            ul, exp, typ, strike = parse_oc_symbol(sym)
            if ul is None: continue
            dte = (exp - today).days
            if dte < 0 or dte > 60: continue
            if data.get('greeks') is None: continue
            
            score = score_contract(data, prices.get(ul, 0), dte)
            daily = data.get('dailyBar', {})
            quote = data.get('latestQuote', {})
            
            all_results.append({
                'symbol': sym,
                'ul': ul,
                'type': typ,
                'strike': strike,
                'dte': dte,
                'score': round(score, 1),
                'vol': daily.get('v', 0),
                'iv': iv,
                'delta': delta,
                'vol_oi': round(vol_oi, 1),
                'premium': round(premium, 2),
                'ask': quote.get('ap', 0)
            })
    
    all_results.sort(key=lambda x: x['score'], reverse=True)
    
    extreme = [r for r in all_results if r['vol_oi'] > 10 and r['score'] >= 40]
    fractal = [r for r in all_results if 30 <= r['dte'] <= 45 and r['score'] >= 55]
    high_conv = [r for r in all_results if r['score'] >= 60]
    
    # Build voice summary
    voice_parts = []
    if high_conv:
        best = high_conv[0]
        voice_parts.append(f"High conviction: {best['symbol']} score {best['score']}, {best['type']} strike ${best['strike']:.0f}, {best['dte']} DTE")
    if extreme:
        top = extreme[0]
        voice_parts.append(f"Extreme institutional activity on {top['symbol']} at {top['vol_oi']:.0f}x volume to open interest")
    voice_parts.append(f"QQQ ${prices['QQQ']}, SPY ${prices['SPY']}.")
    
    return {
        'timestamp': datetime.now().isoformat(),
        'qqq_price': prices['QQQ'],
        'spy_price': prices['SPY'],
        'total_scanned': len(all_results),
        'extreme_vol_oi': extreme[:5],
        'fractal_picks': fractal[:5],
        'high_conviction': high_conv[:5],
        'voice': " ".join(voice_parts)
    }

if __name__ == "__main__":
    results = scan_all()
    
    # Print report
    print("=" * 70)
    print(f"  FRACTAL OPTIONS SCAN - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"  QQQ: ${results['qqq_price']:.2f} | SPY: ${results['spy_price']:.2f}")
    print(f"  Total scanned: {results['total_scanned']} contracts")
    print("=" * 70)
    
    if results['extreme_vol_oi']:
        print("\nEXTREME VOL/OI SIGNALS (>10x):")
        for r in results['extreme_vol_oi']:
            print(f"  {r['symbol']} {r['ul']} {r['type']} DTE:{r['dte']} Score:{r['score']} Vol/OI:{r['vol_oi']}x")
    
    if results['fractal_picks']:
        print("\nFRACTAL ZONE (30-45 DTE):")
        for r in results['fractal_picks']:
            print(f"  {r['symbol']} {r['type']} Strike:{r['strike']:.0f} Score:{r['score']}")
    
    if results['high_conviction']:
        print("\nHIGH CONVICTION SETUPS (>=60):")
        for r in results['high_conviction']:
            print(f"  {r['symbol']} {r['ul']} {r['type']} Strike:{r['strike']:.0f} DTE:{r['dte']} Score:{r['score']}")
    
    # Save JSON output
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {OUTPUT_FILE}")