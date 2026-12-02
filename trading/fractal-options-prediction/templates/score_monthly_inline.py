import json
from datetime import date

# Template: Score monthly expiry setups when gte/lte misses monthly expiries
# Usage: Edit the JULY_PUT_DATA/JULY_CALL_DATA dicts below with MCP chain response, then run

def score_put(sym, data, underlying_price):
    """Score a put option using 7-factor model optimized for 30-45 DTE setups"""
    strike = int(sym[10:]) / 1000.0
    iv, delta = data.get('iv', data.get('impliedVolatility', 0)), data.get('greeks', {}).get('delta', 0)
    from collections.abc import Mapping
    
    # Handle nested structure (iv might be in 'impliedVolatility' key)
    if 'impliedVolatility' in data and isinstance(data, Mapping):
        iv = data.get('impliedVolatility', 0)
    
    ask = data.get('ask', data.get('latestQuote', {}).get('ap', 0))
    bid = data.get('bid', data.get('latestQuote', {}).get('bp', 0))
    vol = data.get('vol', data.get('dailyBar', {}).get('v', 0))
    oi = data.get('oi', data.get('dailyBar', {}).get('n', 1))
    
    score = 0
    # Delta quality (0.30-0.55 = prime for puts)
    da = abs(delta) if delta else 0
    if 0.30 <= da <= 0.55: score += 10
    elif 0.15 <= da < 0.30 or 0.55 < da <= 0.65: score += 7
    else: score += 3
    
    # IV reasonableness
    if 0.20 <= iv <= 0.30: score += 10
    elif iv < 0.20: score += 5
    elif iv > 0.50: score += 2
    
    # Volume
    score += min(10, vol // 100)
    
    # Spread tightness
    spread = (ask - bid) / ((ask + bid) / 2) * 100 if (ask + bid) else 999
    if spread <= 5: score += 10
    elif spread <= 10: score += 7
    else: score += 3
    
    # Theta efficiency
    theta = data.get('greeks', {}).get('theta', 0)
    if ask > 0 and theta:
        te = abs(theta) / ask
        if te <= 0.05: score += 10
        elif te <= 0.10: score += 7
    
    # DTE sweet spot (monthly)
    score += 10
    
    # OTM distance (1-5% = target zone)
    otm = abs(strike - underlying_price) / underlying_price * 100
    if 1 <= otm <= 5: score += 10
    elif otm < 1: score += 3
    else: score += 5
    
    return {'symbol': sym, 'strike': strike, 'score': score, 'iv': iv, 'delta': delta, 
            'vol': vol, 'vol_oi': vol/oi if oi else 0, 'ask': ask, 'otm': otm, 'spread': spread}

# Edit these with your MCP chain data
JULY_PUTS = {}  # Populate: sym -> {iv, greeks: {delta, theta}, dailyBar: {v, n}, latestQuote: {ap, bp}}
JULY_CALLS = {}

UNDERLYING_PRICE = 740.0

if __name__ == '__main__':
    puts = [score_put(s, d, UNDERLYING_PRICE) for s, d in JULY_PUTS.items() if d.get('greeks')]
    puts.sort(key=lambda x: x['score'], reverse=True)
    
    print(f"=== MONTHLY FRACTAL SCAN ===")
    print(f"Underlying: ${UNDERLYING_PRICE}")
    
    hc = [p for p in puts if p['score'] >= 50]
    print(f"\nHigh conviction setups: {len(hc)}")
    
    for p in puts[:10]:
        flag = "EXTREME" if p['vol_oi'] > 5 else ""
        print(f"{p['symbol']} {p['strike']:.0f} {p['score']}/70 | IV:{p['iv']:.0%} Δ:{p['delta']:.3f} | Vol/OI:{p['vol_oi']:.1f}x {flag}")