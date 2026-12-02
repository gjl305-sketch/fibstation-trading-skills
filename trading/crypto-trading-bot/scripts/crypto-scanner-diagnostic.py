#!/usr/bin/env python3
"""Diagnostic version of crypto-trading-bot-scanner.py to show filter stages."""
import json, sys, os, urllib.request
from datetime import datetime, timezone

COINGECKO_URL = "https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=volume_desc&per_page=50&page=1&sparkline=true&price_change_percentage=1h,24h"
CONFIG_PATH = r"C:\Users\germi\AppData\Local\hermes\config.yaml"
ALPACA_BASE = "https://paper-api.alpaca.markets/v2"
ALPACA_DATA_BASE = "https://data.alpaca.markets/v1beta3/crypto/us"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coingecko_cache import cached_get

def fetch_json(url, timeout=15):
    return cached_get(url, ttl=60, timeout=timeout)

def ema(arr, p):
    k = 2/(p+1); r = [arr[0]]
    for i in range(1, len(arr)): r.append(arr[i]*k + r[-1]*(1-k))
    return r

def compute_macd(prices):
    if len(prices) < 30: return None
    e12 = ema(prices, 12); e26 = ema(prices, 26)
    macd = [e12[i]-e26[i] for i in range(len(e12))]
    sig = ema(macd, 9); hist = [macd[i]-sig[i] for i in range(len(macd))]
    return {
        "macd": round(macd[-1], 6), "signal": round(sig[-1], 6),
        "histogram": round(hist[-1], 6),
        "hist_rising": hist[-1] > hist[-2] and hist[-2] > hist[-3] if len(hist) > 2 else False,
        "bullish": macd[-1] > sig[-1]
    }

def load_creds():
    import os
    key = os.getenv("ALPACA_API_KEY")
    secret = os.getenv("ALPACA_SECRET_KEY")
    if key and secret:
        return key.strip(), secret.strip()
    
    key = secret = None
    with open(CONFIG_PATH) as f:
        for line in f:
            if "ALPACA_API_KEY:" in line and "PK7" in line:
                try:
                    key = line.split("ALPACA_API_KEY:")[-1].strip().strip("'\" ")
                except:
                    pass
            if "ALPACA_SECRET_KEY:" in line:
                try:
                    secret = line.split("ALPACA_SECRET_KEY:")[-1].strip().strip("'\" ")
                except:
                    pass
    return key, secret

def data_request(path):
    key, secret = load_creds()
    if not key or not secret:
        return None
    url = f"{ALPACA_DATA_BASE}{path}"
    req = urllib.request.Request(url)
    req.add_header("APCA-API-KEY-ID", key)
    req.add_header("APCA-API-SECRET-KEY", secret)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read())
    except:
        return None

def get_bars(pair, timeframe="1Hour", limit=50):
    import urllib.parse
    try:
        encoded = urllib.parse.quote(pair, safe="")
        from datetime import timedelta
        start = (datetime.now(timezone.utc) - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ")
        data = data_request(f"/bars?symbols={encoded}&timeframe={timeframe}&limit={limit}&start={start}")
        if data and "bars" in data and pair in data["bars"]:
            return data["bars"][pair]
    except Exception as e:
        print(f"    Error fetching bars: {e}", file=sys.stderr)
    return []

def check_volume_spike(bars):
    if len(bars) < 5:
        return False, 0
    avg_vol = sum(b["v"] for b in bars) / len(bars)
    recent_vol = sum(b["v"] for b in bars[-3:])
    recent_avg = recent_vol / 3
    if avg_vol <= 0:
        return False, 0
    ratio = recent_avg / avg_vol
    return ratio > 1.5, ratio

def check_momentum(bars):
    if len(bars) < 5:
        return False, 0, 0
    closes = [b["c"] for b in bars[-15:]]
    if len(closes) < 14:
        return False, 0, 0
    gains = []; losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains[-14:]) / 14
    avg_loss = sum(losses[-14:]) / 14
    if avg_loss == 0:
        rsi = 100
    else:
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
    momentum = (closes[-1] - closes[-4]) / closes[-4] * 100
    bullish = momentum > 0.3 and rsi < 70
    return bullish, round(momentum, 2), round(rsi, 1)

ALPACA_CRYPTO_PAIRS = {
    "BTC": "BTC/USD", "ETH": "ETH/USD", "USDC": "USDC/USD",
    "SOL": "SOL/USD", "ADA": "ADA/USD", "LINK": "LINK/USD",
    "MATIC": "MATIC/USD", "UNI": "UNI/USD", "AAVE": "AAVE/USD",
    "DOGE": "DOGE/USD", "AVAX": "AVAX/USD", "DOT": "DOT/USD",
    "XRP": "XRP/USD", "SHIB": "SHIB/USD", "ATOM": "ATOM/USD",
}

def to_alpaca_pair(sym):
    return ALPACA_CRYPTO_PAIRS.get(sym)

def main():
    coins = fetch_json(COINGECKO_URL)
    print(f"CRYPTO BOT DIAGNOSTIC — {datetime.now(timezone.utc).strftime('%H:%M UTC')}")
    print(f"Analyzed {len(coins)} coins from CoinGecko")
    
    stage1_passed = []
    stage2_passed = []
    stage3_passed = []
    
    for c in coins:
        sym = (c.get("symbol") or "").upper()
        price = c.get("current_price") or 0
        vol = c.get("total_volume") or 0
        
        if vol < 5_000_000 or price < 0.01:
            continue
        
        pair = to_alpaca_pair(sym)
        if not pair:
            continue
        
        bars = get_bars(pair, "1Hour", 30)
        if len(bars) < 10:
            continue
        
        vol_spike, vol_ratio = check_volume_spike(bars)
        if vol_spike:
            stage1_passed.append((sym, price, vol, vol_ratio))
            
            momentum_ok, momentum_pct, rsi = check_momentum(bars)
            if momentum_ok:
                stage2_passed.append((sym, momentum_pct, rsi))
                
                closes = [b["c"] for b in bars]
                macd = compute_macd(closes)
                if macd and macd["bullish"]:
                    stage3_passed.append({
                        "symbol": sym,
                        "price": price,
                        "vol_ratio": vol_ratio,
                        "momentum": momentum_pct,
                        "rsi": rsi,
                        "macd": macd
                    })
    
    print(f"\nFilter Analysis:")
    print(f"Stage 1 (Volume >$5M + spike 1.5x avg): {len(stage1_passed)} coins")
    if stage1_passed:
        for sym, price, vol, ratio in sorted(stage1_passed, key=lambda x: -x[3])[:5]:
            print(f"   - {sym}: vol ${vol:,.0f}, spike {ratio:.1f}x")
    
    print(f"Stage 2 (Momentum + RSI<70): {len(stage2_passed)} coins")
    if stage2_passed:
        for sym, mom, rsi in stage2_passed[:5]:
            print(f"   - {sym}: momentum {mom:.1f}%, RSI {rsi}")
    
    print(f"Stage 3 (MACD bullish): {len(stage3_passed)} coins")
    if stage3_passed:
        for c in stage3_passed:
            print(f"   - {c['symbol']}: MACD {c['macd']['macd']:.6f}, signal {c['macd']['signal']:.6f}")
    
    print(f"\nFinal Result: {len(stage3_passed)} candidates passed all 3 gates")
    
    if not stage3_passed:
        print("\n[SILENT]")

if __name__ == "__main__":
    main()