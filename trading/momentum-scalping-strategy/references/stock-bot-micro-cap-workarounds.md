# Stock Bot Micro-Cap Workarounds (2026-06-09)

## Problem: Alpaca Has No Bar Data for Micro-Caps

All of these stocks are "active" on Alpaca but return EMPTY bar data on every feed:
- INHD, CCTG, EPSM, AZI, CHAI, AHMA, PAVS, SLGB, ELPW, LESL, HIHO, TOPP, GLE, BESS, VCIG, MTEN, HXHX, HPAI, WBUY, HTCO

```
Alpaca API: /v2/stocks/bars?symbols=CCTG&timeframe=1Day&limit=60&feed=iex → empty
Alpaca API: /v2/stocks/bars?symbols=CCTG&timeframe=1Day&limit=60&feed=delayed_sip → empty
Alpaca API: /v2/stocks/bars?symbols=CCTG&timeframe=1Day&limit=60&feed=sip → empty
Alpaca API: /v2/assets/CCTG → {"status": "active"} ← asset exists!
```

## Workaround in stock-gapper-trader.py

The script tries IEX → delayed_sip → SIP. If all fail:
- Skip MACD filter (can't compute without bars)
- Use fallback ATR: 4% of price
- Still trade based on: TradingView gap %, volume, spread filter
- TradingView's scanner has its own data source (not Alpaca)

## Why This Happens

Alpaca's bar data comes from IEX/SIP exchanges. Micro-cap Chinese reverse merger stocks and very thin OTC-level stocks traded on NASDAQ may not have sufficient tape data for Alpaca's data provider to reconstruct daily OHLCV bars. The asset is "active" (Alpaca allows trading it) but the data feed doesn't cover it.

## Impact on Other Tools

- `mcp_alpaca_get_stock_bars` — same issue, returns empty
- `mcp_alpaca_get_stock_snapshot` — may return stale close data
- `compute_macd()` / `compute_atr()` — cannot run without bar data
- Vision scanner (TradingView HTML) — still works (TradingView has its own data)
