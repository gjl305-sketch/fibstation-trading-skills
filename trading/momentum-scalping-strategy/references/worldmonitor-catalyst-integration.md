# World Monitor Catalyst Finder Integration

**Added 2026-06-30.** How to wire World Monitor's global intelligence feeds into momentum scalping signals for an edge in predicting biggest gainers.

## What It Does

World Monitor (github.com/koala73/worldmonitor) is a real-time global intelligence dashboard — 500+ RSS news feeds, finance radar (29 exchanges, commodities, crypto), cross-source signal correlation, and country instability index. The finance variant tracks market-moving news across categories: earnings, M&A, FDA, energy, geopolitics, central banks, and more.

The catalyst finder script (`scripts/worldmonitor-catalyst-finder.py`) bridges this intelligence into trading signals:

1. **Google News RSS** — 10 targeted queries (earnings surprise, FDA approval, merger, gap up premarket, etc.) → ~900 headlines per scan
2. **Catalyst keyword scoring** — 35+ patterns mapped to market impact (FDA approval = +10, merger = +10, rate cut = +8, etc.)
3. **Symbol matching** — maps headlines to known tickers via direct symbol match + company name keyword map
4. **TradingView premarket confirmation** — merges news catalyst score with live price action
5. **Combined ranking** — `total = news_score + price_alignment_bonus + gap_score + volume_bonus`

## Architecture

```
World Monitor Dashboard (localhost:3100, finance variant)
       ↓ RSS feeds + finance radar
scripts/worldmonitor-catalyst-finder.py
       ↓ Google News RSS + TradingView premarket
worldmonitor/catalyst_output.json  ← shared catalyst scores
       ↓
moomoo_neural_trader.py (or any scanner)
       ↓ reads catalyst bonus per symbol
Entry decision: scan + L2 + neural_gate + catalyst_bonus > threshold
```

## Setup

```bash
# Clone and run World Monitor (finance variant)
git clone https://github.com/koala73/worldmonitor.git
cd worldmonitor
npm install
# Port 3000 conflicts with Docker Desktop on Windows — use 3100
npx cross-env VITE_VARIANT=finance vite --host 0.0.0.0 --port 3100
# → http://localhost:3100/
```

**Note:** Port 3000 is squatted by Docker Desktop on Windows. Use 3100 or another free port.

## Catalyst Output Format

`worldmonitor/catalyst_output.json`:
```json
{
  "scan_time": "2026-06-30T05:04:44",
  "headlines_scanned": 902,
  "movers_scanned": 50,
  "results": [
    {
      "symbol": "TSLA",
      "score": 80,
      "news_score": 45,
      "price_score": 35,
      "premarket_change": null,
      "direction": "bullish",
      "top_catalysts": ["spac", "merger", "analyst upgrade"],
      "headlines": ["Gary Black Warns Tesla-SpaceX Merger..."],
      "confirmed": false
    }
  ]
}
```

## Integration into Scanners

Any scanner can read the catalyst output as a bonus signal:

```python
import json, os
from datetime import datetime, timezone

def check_catalyst(symbol):
    path = os.path.join(os.path.dirname(__file__), "..", "..", "..",
                        "worldmonitor", "catalyst_output.json")
    path = os.path.normpath(path)
    if not os.path.exists(path):
        []
    with open(path) as f:
        data = json.load(f)
    # Check freshness (< 60 min)
    scan_time = data.get("scan_time", "")
    if scan_time:
        st = datetime.fromisoformat(scan_time.replace("Z", "+00:00"))
        age_min = (datetime.now(timezone.utc) - st).total_seconds() / 60
        if age_min > 60:
            return 0, []  # stale
    for pick in data.get("top_picks", data.get("results", [])):
        if pick.get("symbol") == symbol:
            bonus = min(pick.get("score", 0) / 10, 15)
            return bonus, pick.get("top_catalysts", [])
    return 0, []
```

## A/B Testing Pattern (2026-06-30)

To test whether the catalyst signal actually improves win rate:

1. **Keep baseline untouched** — `moomoo_realtime_trader.py` (scan + L2 → execute)
2. **Create parallel variant** — `moomoo_neural_trader.py` (scan + L2 + neural gate + catalyst → execute)
3. **Both write to same `decision_log.jsonl`** with a `variant` field (`"baseline"` vs `"neural_enhanced"`)
4. **Same account, same market conditions** — the only difference is the extra scoring gate
5. **Compare after 2-4 weeks** — win rate, avg P&L per trade, max drawdown

**Key insight:** The neural models (Ruflo) currently return 0.33 confidence — they need 100+ training trades to be meaningful. Right now the **local heuristic** (gap_sweet_spot + vol_ideal + liquidity + spread + MACD) is doing the actual scoring. The catalyst bonus adds 0-15 points on top.

## Cron Schedule

```
moomoo-neural-catalyst-scan: */15 4-20 * * 1-5 (ET)
  → Runs catalyst finder + neural trader scan
  → Delivers to @MoneyMakingMoo_Bot on Telegram
```

## Why This Matters for Momentum Scalping

The existing pipeline is: TradingView scan → Moomoo L2 → execute. This is **reactive** — you see the price already moving.

World Monitor adds a **predictive** layer:
- News catalyst appears BEFORE the gap fully forms (earnings leak, FDA rumor, geopolitical event)
- Cross-source correlation (military + economic + disaster signals converging on a country/sector) flags sector-wide moves before they show up in price
- Country Instability Index (CII) spikes → energy/materials sector rotation → catch the rotation early

The catalyst score is not a standalone signal — it's a **confirmation layer** that sits alongside L2 and neural gates. A stock with strong L2 + strong catalyst = highest conviction entry.
