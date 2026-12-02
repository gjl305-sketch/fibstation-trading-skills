"""
Monthly Fractal Options Scanner
==============================
For 30-45 DTE setups on QQQ/SPY/TQQQ/SQQQ.
Use exact expiration_date to ensure Greeks availability.
"""
import json
import math
from datetime import date, datetime

def load_chain_cache(path):
    """Load chain cache with double-encoded JSON handling."""
    with open(path, 'r') as f:
        raw = f.read()
    if raw[0] != '{':
        idx = raw.find('{')
        if idx >= 0: raw = raw[idx:]
    depth = 0; end = 0
    for i, ch in enumerate(raw):
        if ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0: end = i + 1; break
    clean = raw[:end]
    outer = json.loads(clean)
    if 'result' in outer:
        inner = json.loads(outer['result'])
        return inner.get('snapshots', {})
    return outer.get('snapshots', {})

def parse_occ_symbol(sym):
    """Parse 18-char OCC symbol."""
    c = sym.split('_')[0]
    if len(c) < 18: return None
    ul = c[:3]
    exp = datetime.strptime(c[3:9], '%y%m%d').date()
    opt_type = 'call' if c[9] == 'C' else 'put'
    strike = int(c[10:]) / 1000.0
    return ul, exp, opt_type, strike

def score_monthly_setup(sym, data, underlying_price, today):
    """Score 30-45 DTE monthly option setups."""
    parsed = parse_occ_symbol(sym)
    if not parsed: return None
    ul, exp, opt_type, strike = parsed
    
    dte = (exp - today).days
    if dte < 25 or dte > 60: return None  # Focus on 30-45 DTE sweet spot
    
    greeks = data.get('greeks', {}) or {}
    iv = data.get('impliedVolatility')
    delta = greeks.get('delta') if greeks else None
    
    daily_bar = data.get('dailyBar', {})
    vol = daily_bar.get('v', 0)
    prev_bar = data.get('prevDailyBar', {}) or {}
    oi = prev_bar.get('v', vol)
    
    quote = data.get('latestQuote', {}) or {}
    ask_price = quote.get('ap', 0)
    bid_price = quote.get('bp', 0)
    
    if iv is None or delta is None or iv == 0: return None
    
    score = 0
    
    # Delta Quality (optimum 0.20-0.35)
    if 0.20 <= abs(delta) <= 0.35: score += 10
    elif 0.15 <= abs(delta) < 0.20 or 0.35 < abs(delta) <= 0.50: score += 7
    else: score += 4
    
    # IV Reasonableness (optimum 15-30%)
    iv_pct = iv * 100
    if 15 <= iv_pct <= 30: score += 10
    elif 10 <= iv_pct < 15 or 30 < iv_pct <= 45: score += 7
    else: score += 4
    
    # Volume (log scale)
    vol_score = min(10, math.log10(max(vol, 1)) * 2.5) if vol > 0 else 0
    score += vol_score
    
    # DTE Sweet Spot
    if 30 <= dte <= 45: score += 10
    else: score += 5
    
    # OTM Distance
    otm_pct = abs(strike - underlying_price) / underlying_price * 100
    if 1.0 <= otm_pct <= 4.0: score += 10
    elif 0.5 <= otm_pct < 1.0 or 4.0 < otm_pct <= 6.0: score += 7
    else: score += 3
    
    # Spread Tightness
    if ask_price > 0 and bid_price > 0:
        spread_pct = (ask_price - bid_price) / ((ask_price + bid_price) / 2) * 100
        if spread_pct <= 3: score += 10
        elif spread_pct <= 8: score += 7
        else: score += 2
    
    return {
        'symbol': sym,
        'underlying': ul,
        'strike': strike,
        'type': opt_type,
        'dte': dte,
        'delta': delta,
        'iv': iv_pct,
        'volume': vol,
        'oi': oi,
        'vol_oi_ratio': round(vol / max(oi, 1), 1) if oi > 0 else vol,
        'score': round(score, 1)
    }

if __name__ == "__main__":
    import sys
    # Usage: python scan_monthly_fractals.py
    today = date(2026, 6, 18)
    
    # These paths would be populated by MCP tool calls
    # See references/2026-06-22-july-monthly-analysis.md for cache processing pattern
    base = "C:/Users/germi/AppData/Local/hermes/cache/terminal/hermes-results/"
    
    print("Monthly Fractal Scanner Template")
    print("Usage: Load chain data into snapshots dict, adjust underlying_price")