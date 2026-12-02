#!/usr/bin/env python3
"""
Cron-safe crypto scanner — standalone Python stdlib-only CoinGecko scanner.
No external dependencies. Designed to work when execute_code is blocked in cron mode.

Usage:
  python3 /c/Users/germi/AppData/Local/hermes/scripts/cron_crypto_scanner.py

Output format:
  SCANNER: N hot signals (1h>=3% + vol/mcap>=0.05)

  BEAT/USD     | Audiera              | $2.2500   | 1h:+4.99% | 24h:+34.27% | vol/mcap:0.0724 | score:70

  (Or if no hot signals:)
  No hot signals. Top 10 by 1h change:
  ...
"""
import json
import urllib.request

def main():
    """Fetch CoinGecko top 250, score by momentum formula, output structured report."""
    url = ("https://api.coingecko.com/api/v3/coins/markets"
           "?vs_currency=usd&order=market_cap_desc&per_page=250"
           "&price_change_percentage=1h,24h&sparkline=false")

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req, timeout=25)
    data = json.loads(resp.read())

    candidates = []

    for c in data:
        sym = (c.get('symbol') or '').upper()
        price = c.get('current_price') or 0
        mcap = c.get('market_cap') or 0
        vol = c.get('total_volume') or 0
        ch1h = c.get('price_change_percentage_1h_in_currency') or 0
        ch24h = c.get('price_change_percentage_24h_in_currency') or 0
        name = c.get('name') or ''

        vol_mcap = vol / mcap if mcap > 0 else 0

        # Hot signal: 1h >= 3% AND vol/mcap >= 0.05
        if ch1h >= 3.0 and vol_mcap >= 0.05:
            # Score: 24h movement (50 pts max)
            if ch24h >= 20: score_24h = 50
            elif ch24h >= 10: score_24h = 40
            elif ch24h >= 5: score_24h = 30
            elif ch24h >= 3: score_24h = 20
            else: score_24h = 10 if ch24h > 0 else 0

            # 1h momentum (15 pts max)
            if ch1h >= 5: score_1h = 15
            elif ch1h >= 2: score_1h = 10
            else: score_1h = 5

            # Volume (30 pts max)
            if vol_mcap >= 0.3: score_vol = 30
            elif vol_mcap >= 0.15: score_vol = 20
            elif vol_mcap >= 0.05: score_vol = 10
            else: score_vol = 0

            score = score_24h + score_1h + score_vol
            candidates.append({
                'pair': f'{sym}/USD',
                'name': name,
                'price': price,
                'ch1h': ch1h,
                'ch24h': ch24h,
                'vol_mcap': vol_mcap,
                'score': score,
            })

    candidates.sort(key=lambda x: x['score'], reverse=True)

    print(f"SCANNER: {len(candidates)} hot signals")
    print()

    if candidates:
        for c in candidates[:10]:
            print(f"  {c['pair']:12s} | {c['name']:20s} | ${c['price']:<8.4f} | "
                  f"1h:{c['ch1h']:+.2f}% | 24h:{c['ch24h']:+.2f}% | "
                  f"vol/mcap:{c['vol_mcap']:.4f} | score:{c['score']}")
    else:
        all_sorted = sorted(
            data,
            key=lambda x: x.get('price_change_percentage_1h_in_currency') or 0,
            reverse=True,
        )
        print("No hot signals. Top 10 by 1h change:")
        for c in all_sorted[:10]:
            sym = (c.get('symbol') or '').upper()
            ch1h = c.get('price_change_percentage_1h_in_currency') or 0
            ch24h = c.get('price_change_percentage_24h_in_currency') or 0
            mcap = c.get('market_cap') or 0
            vol = c.get('total_volume') or 0
            vm = vol / mcap if mcap > 0 else 0
            print(f"  {sym:8s} | 1h:{ch1h:+.2f}% | 24h:{ch24h:+.2f}% | "
                  f"vol/mcap:{vm:.4f} | ${c.get('current_price', 0):.4f}")


if __name__ == '__main__':
    main()
