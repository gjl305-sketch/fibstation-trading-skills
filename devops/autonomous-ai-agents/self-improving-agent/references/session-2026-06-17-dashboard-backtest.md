# Session 2026-06-17 — Dashboard + Backtest + Trading Analysis

## Summary
Full bootstrap completed, dashboard server launched, trading bot performance analyzed (66 trades), backtest framework validated with CPU portfolio-backtester (cufolio GPU unavailable).

## Key Operational Patterns

### Dashboard Server on Windows/MSYS
```bash
# Launch with nohup for background persistence
nohup /c/Users/germi/.venv/Scripts/python.exe /c/Users/germi/AppData/Local/hermes/scripts/dashboard-server.py --port 8770 > /tmp/dashboard.log 2>&1 &

# Verify
curl -v http://127.0.0.1:8770/
# Browser/SSE clients work; curl shows "Received HTTP/0.9 when not allowed" — client quirk, server is fine

# Check process
process(action="list")
```

### HTTP/0.9 Quirk
- Python `http.server` on Windows/MSYS emits HTTP/0.9 responses
- `curl` rejects with `curl: (1) Received HTTP/0.9 when not allowed`
- **Not a server failure** — browser, SSE, and fetch() work correctly
- Workaround: test with browser or `curl --http1.1` (if supported), or just trust the nohup log output

### cufolio → portfolio-backtester Fallback
```python
# Detect cuOpt availability
python3 -c "import cvxpy as cp; print(hasattr(cp, 'CUOPT'))"
# False → use CPU portfolio-backtester

# Equivalent operations:
# cufolio: CvarParameters + CVaR(returns).solve_optimization_problem(solver=cp.CUOPT)
# CPU: optimize_cvar(returns, confidence=0.95, risk_aversion=1.0, w_min=0.0, w_max=0.4, num_scen=10000)
# Both produce weights dict; CPU uses bootstrapped Gaussian scenarios instead of GPU KDE
```

### Trading Bot Performance (66 trades, trade_outcomes.json)
| Metric | Value |
|--------|-------|
| Win Rate | 28.8% |
| Total P&L | -$2,183 |
| Best Scanner | stock-gapper-trader |

**Actionable Patterns:**
- Hold <5min: +11.7% avg (3 wins)
- Hold 5-15min: +24.8% avg (2 wins) ← sweet spot
- Scale-out at +3%+: +17% avg (5 wins) ← make mandatory
- Wednesday: 0% WR (5 trades) ← skip
- Stop-loss: 46min avg hold, 15 losses ← widen ATR multiplier / tighten entry

### Scanner Auto-Optimizer Parameters
| Parameter | Current | Suggested |
|-----------|---------|-----------|
| min_price_movement | 5% | 7% |
| min_volume_ratio | 3x | 4x |
| max_float_millions | 10M | 10M |
| min_dollar_volume_k | $500K | $1M |
| max_spread_pct | 1.5% | 0.5% |

### Backtest Results (CPU portfolio-backtester)
| Universe | Method | Constraint | Allocation | Sharpe | Max DD | Return |
|----------|--------|------------|------------|--------|--------|--------|
| QQQ,SPY,AAPL,TSLA,NVDA | Mean-Var | none | NVDA 100% | 0.94 | 71.9% | 477% |
| QQQ,SPY,AAPL,TSLA,NVDA | Mean-Var | w_max=0.4 | NVDA 40%, AAPL 40%, QQQ 20% | 0.91 | 49.1% | 229% |
| MNTS,DSY,UBXG,EDHL,LESL,MTEN | Mean-Var | none | LESL 85%, MTEN 15% | 3.37 | 37.2% | 266% |
| BTC,ETH,SOL,ADA,AVAX | CVaR | w_max=0.4 | BTC 40%, SOL 40%, ETH 20% | -1.42 | 32.1% | -20.3% |

**Key Insight**: `w_max=0.4` forces practical diversification without crushing returns. NVDA dominates unconstrained 2021-2026.

## Files Updated
- `shared-notes.md` — session log entry
- `context-notes.md` — system state snapshot
- `agents/hermes/personal.md` — agent status
- `portfolio-backtester/references/session-2026-06-17-backtest-validation.md` — detailed backtest reference

## Next Actions (for future sessions)
1. Apply scanner optimizations to `stock-gapper-trader.py` and `fast-market-scanner.py`
2. Add `w_max=0.3-0.4` to production backtest configs
3. Restart Pieces OS via `os_server.exe` symlink in WindowsApps
4. Schedule recurring backtest via cron (pattern: `scanner-auto-optimizer-daily`)
5. Run efficient frontier on active scanner universe