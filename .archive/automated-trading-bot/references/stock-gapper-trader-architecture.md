# Stock Gapper Trader — Architecture & Design Decisions

**Created**: 2026-06-09  
**Script**: `C:\Users\germi\AppData\Local\hermes\scripts\stock-gapper-trader.py`  
**Monitor wrapper**: `C:\Users\germi\AppData\Local\hermes\scripts\stock-monitor.py`  
**Cron jobs**: `trading-bot-scanner` (*/3 6-15 ET), `trading-bot-monitor` (*/3 9-16 ET)

## Why This Script Exists

The user's stock trading bot was broken because:
1. The old `trading-bot-scanner` used an LLM prompt that generated >4096 chars → Telegram delivery failure
2. The old `trading-bot-monitor` was LLM-driven → slow, expensive, unreliable
3. The user said: "fix cron jobs and the bot not working at all when it comes to trading stocks if anything just add it to the crypto trading bot because that seems to be working"

The crypto trading bot works because it's script-based with `no_agent: true`. The stock bot now follows the same pattern.

## Architecture

```
TradingView Scanner API (POST /america/scan)
  → Filter: gap ≥5%, price $0.50-$50, volume ≥100K, market cap <$5B
  → Returns top 60 gappers
        ↓
Alpaca Data API (bars + quotes)
  → Try IEX → delayed_sip → SIP for daily bars
  → MACD filter if bars available (30+ days)
  → Skip MACD if no bars (micro-caps)
  → Spread filter from delayed_sip quotes
        ↓
Alpaca Paper API (orders)
  → Limit buy at bid + $0.01, extended_hours=true
  → ATR-based stop (1.5× ATR, min 8% from entry)
  → Position mgmt: scale-out +5%, breakeven +$250, trail +$500
        ↓
Output: compact one-liner per action (or silent)
```

## Key Design Decisions

### 1. Micro-Cap Bar Data Fallback
Alpaca has NO historical bars for micro-cap stocks on ANY feed (IEX, delayed_sip, SIP). These stocks are tradeable but have no bar history.

**Decision**: Trade without MACD for stocks with no bars. Rely on:
- TradingView gap % (≥5%)
- TradingView volume (≥100K)
- Alpaca spread filter (≤4% for penny, ≤2% for normal)
- Fallback ATR: 4% of price

### 2. Equity-Only Position Limits
Crypto positions (9) + equity positions (4) = 13 total on the same Alpaca account. The stock bot must only count equity positions toward its limits.

**Decision**: Filter by `asset_class == "us_equity"` for both positions and order counts.

### 3. Wrapper Scripts for CLI Modes
The cron scheduler runs `python <script>` without passing CLI args. For scripts with `--monitor` mode, create a thin wrapper.

**Alternative**: Use env vars (like `SCANNER_TIER=peak` in fast-peak-scanner.py).

### 4. Silent When Nothing to Report
The script produces output ONLY when it takes action (places order, manages position). If nothing qualifies, it stays silent — zero Telegram delivery cost.

## Filter Parameters

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Min gap % | 5.0% | Filters noise, catches real momentum |
| Price range | $0.50 - $50.00 | Avoids sub-penny and large caps |
| Market cap | < $5B | Small/mid cap focus |
| Min volume | 100,000 | Ensures liquidity |
| Min relative volume | 3.0x (with bars) | Above-average interest |
| Min dollar volume | $250K (with bars) | Ensures tradeable size |
| Max spread | 2.0% (> $5), 4.0% (< $5) | Prevents slippage |
| MACD | Histogram rising, no 3+ drops | Confirms momentum |
| Max positions | 10 equity | Risk management |
| Max buys/day | 15 equity | Prevents overtrading |
| Position size | 5% starter, 10% max | Conservative sizing |

## Order Execution Pattern (Updated 2026-06-13)

```
1. Place LIMIT buy at bid + $0.01, extended_hours=true
2. Place STOP sell at entry - 1.0×ATR (or -3.5%), time_in_force=gtc
3. Monitor cycle:
   a. +5% → scale-out 50% (limit sell at entry × 1.05)
   b. +$1,500 P&L → move stop to breakeven
   c. +$5,000 P&L → activate 3% trailing stop (gtc)
   d. +$1,000 P&L → activate 0.5% trailing stop (gtc)
   e. Missing stop → place at -3.5% (gtc)
4. EOD (3:50 PM): cancel ALL orders first (stops lock balance), then market sell
```

### Critical: Stop TIF Rules
- **Protective stops**: ALWAYS `time_in_force: "gtc"` (persists overnight)
- **Entry buys**: `time_in_force: "day"` (stale buys are dangerous)
- **Scale-out sells**: `time_in_force: "day"` (stale sells at old prices are dangerous)
- **EOD cleanup**: `time_in_force: "day"` (one-shot exit)
- See `references/gtc-vs-day-tif-pattern.md` for full details

### Critical: EOD Order Cancellation
Stops lock buying power. Before placing EOD market sells, cancel ALL existing orders for each symbol:
```python
open_orders = api_get(f"/v2/orders?status=open&symbols={sym}")
if isinstance(open_orders, list):
    for o in open_orders:
        api_delete(f"/v2/orders/{o['id']}")
# THEN place market sell
```

## Verification

After changes, verify:
1. `python stock-gapper-trader.py` runs without errors (may be silent)
2. `python stock-monitor.py` runs without errors
3. `cronjob list` shows `last_status: ok` for both jobs
4. Manually trigger: `cronjob action=run job_id=<id>` — check delivery
