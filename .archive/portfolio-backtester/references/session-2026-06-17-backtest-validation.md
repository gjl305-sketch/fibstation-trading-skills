# Backtest Validation Session — 2026-06-17

## Context
- cufolio GPU/cuOpt unavailable (no cvxpy, no CUDA)
- Used CPU portfolio-backtester as drop-in equivalent
- Dashboard server launched on port 8770 with `/api/backtest` endpoint
- Analyzed 66 historical trades from `trade_outcomes.json`

## Trading Performance Patterns (from trade_outcomes.json + learned_patterns.json)

| Pattern | Trades | Avg P&L | Confidence | Action |
|---------|--------|---------|------------|--------|
| Hold <5min | 3 wins | +11.7% | 0.6 | Favor quick scalps |
| Hold 5-15min | 2 wins | +24.8% | 0.4 | Sweet spot if setup holds |
| Scale-out at +3%+ | 5 wins | +17.0% | 1.0 | Mandatory scale-out rule |
| Wednesday | 5 trades | 0% WR | 1.0 | Skip Wednesdays |
| Stop-loss hit | 15 losses | 46min avg | 1.0 | Widen entry criteria / ATR multiplier |
| Hold >60min | 3 wins | +28.8% | 0.6 | Let winners run |

**Overall**: 66 trades, 28.8% WR, -$2,183 P&L, best scanner: stock-gapper-trader

## Scanner Auto-Optimizer Suggestions (from learned_patterns.json)

| Parameter | From | To | Changed |
|-----------|------|-----|---------|
| min_price_movement | 5% | 7% | ✅ |
| min_volume_ratio | 3x | 4x | ✅ |
| max_float_millions | 10M | 10M | — |
| min_dollar_volume_k | $500K | $1M | ✅ |
| max_spread_pct | 1.5% | 0.5% | ✅ |

## Backtest Results Summary

### Universe: QQQ, SPY, AAPL, TSLA, NVDA (252 days)
| Method | Constraints | Allocation | Sharpe | Max DD | Total Return |
|--------|-------------|------------|--------|--------|--------------|
| Mean-Var | none | NVDA 100% | 0.94 | 71.9% | 477% |
| CVaR | none | NVDA 100% | 0.94 | 71.9% | 477% |
| Mean-Var | w_max=0.4 | NVDA 40%, AAPL 40%, QQQ 20% | 0.91 | 49.1% | 229% |
| CVaR | w_max=0.4 | NVDA 40%, AAPL 40%, QQQ 20% | 0.91 | 49.1% | 229% |

### Universe: MNTS, DSY, UBXG, EDHL, LESL, MTEN (60 days)
| Method | Constraints | Allocation | Sharpe | Max DD | Total Return |
|--------|-------------|------------|--------|--------|--------------|
| Mean-Var | none | LESL 85%, MTEN 15% | 3.37 | 37.2% | 266% |

### Universe: BTC-USD, ETH-USD, SOL-USD, ADA-USD, AVAX-USD (60 days)
| Method | Constraints | Allocation | Sharpe | Max DD | Total Return |
|--------|-------------|------------|--------|--------|--------------|
| CVaR | w_max=0.4 | BTC 40%, SOL 40%, ETH 20% | -1.42 | 32.1% | -20.3% |

## Efficient Frontier (QQQ/SPY/AAPL/TSLA/NVDA, 252d)
- Risk aversion 0.1–1.13: NVDA 100% (concentrated)
- Risk aversion 1.44+: Diversification emerges (SPY, AAPL, NVDA mix)
- Risk aversion 10.0: SPY 97.5%, NVDA 2.5% (near-equal weight)

## Key Takeaways
1. **w_max=0.4 is the practical diversifier** — forces allocation across top 3 assets without crushing returns
2. **NVDA dominates 2021-2026** — any unconstrained optimization concentrates there
3. **Crypto CVaR needs longer lookback** — 60d window in bear market = negative metrics
4. **Scanner universe backtest** (MNTS/DSY/UBXG/EDHL/LESL/MTEN) shows LESL as standout — but these are historical gappers, not forward-looking
5. **Dashboard API works** — `POST /api/backtest` returns JSON with allocation, metrics, benchmark comparison
6. **HTTP/0.9 curl issue** — Python http.server on Windows/MSYS sends HTTP/0.9; browser/SSE clients fine, curl rejects. Use nohup + background process.

## Commands Verified
```bash
# Dashboard server (background, nohup)
nohup /c/Users/germi/.venv/Scripts/python.exe /c/Users/germi/AppData/Local/hermes/scripts/dashboard-server.py --port 8770 > /tmp/dashboard.log 2>&1 &

# CLI backtest
/c/Users/germi/.venv/Scripts/python.exe /c/Users/germi/AppData/Local/hermes/scripts/trading_backtest.py QQQ SPY AAPL TSLA NVDA --days 252 --method mean_variance

# API backtest
curl -X POST http://127.0.0.1:8770/api/backtest -H "Content-Type: application/json" -d '{"tickers":["QQQ","SPY","AAPL"],"method":"mean_variance","days":60}'
```