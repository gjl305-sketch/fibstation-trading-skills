# Session 2026-06-15 — Backtesting Framework Build

## Context
Built portfolio backtesting framework integrated with Hermes local trading bot. 
cuFOLIO/cuOpt unavailable (no GPU on Windows). Used CPU-based numpy/scipy instead.

## TDD Cycle
- Wrote 9 failing tests in `tests/test_backtest.py` first
- All 9 failed with ImportError (RED verified)
- Implemented `trading_backtest.py` with 600+ lines
- All 9 passed (GREEN verified): `9 passed in 10.38s`
- Final full suite: `9 passed in 12.40s`

## API Verification

### Mean-Variance: QQQ/SPY (60 days)
```
{
  "allocation": {"QQQ": 1.0, "SPY": 0.0},
  "metrics": {
    "total_return": 0.2072, "sharpe": 3.508,
    "sortino": 4.544, "max_drawdown": 0.0755,
    "volatility": 0.222, "cvar_95": -0.0283,
    "benchmark_total_return": 0.1614, "benchmark_sharpe": 3.336
  },
  "n_observations": 64,
  "prices_from": "2026-03-13", "prices_to": "2026-06-12"
}
```

### CVaR: AAPL/MSFT/GOOGL (125 days)
```
{
  "allocation": {"GOOGL": 1.0, "AAPL": 0.0, "MSFT": 0.0},
  "metrics": {
    "total_return": 0.1428, "sharpe": 1.072,
    "sortino": 1.957, "max_drawdown": 0.2084,
    "volatility": 0.295, "cvar_95": -0.0326,
    "benchmark_total_return": -0.0018, "benchmark_sharpe": 0.073
  },
  "n_observations": 124,
  "prices_from": "2025-12-15", "prices_to": "2026-06-12"
}
```

### Dashboard server verified
- `GET /` → returns trading-dashboard.html (200 OK)
- `POST /api/backtest` → returns JSON (200 OK)
- Dashboard server process running (PID 17036)

## Scope Constraint
User explicitly: "no use other systems or code bases just use the hermes local home agent and trading agent. not the two other codebases that are deployed."

This means: when building trading features, everything stays LOCAL — Hermes scripts, cron jobs, dashboard server. No Cloudflare Workers, no JProfit Quantum Nexus, no external microservices.

## Output Files Created/Modified
| File | Action | Lines |
|------|--------|-------|
| `scripts/trading_backtest.py` | CREATE | 470 lines |
| `scripts/tests/test_backtest.py` | CREATE | 160 lines |
| `scripts/tests/__init__.py` | CREATE | 1 line |
| `scripts/dashboard-server.py` | CREATE | 145 lines |
| `~/Desktop/trading-dashboard.html` | REWRITE | 825 lines (was 824, major structural change: tabbed panels) |
| `.hermes/plans/2026-06-15_backtesting-framework.md` | CREATE | Implementation plan |
| `context-notes.md` | UPDATE | Added backtesting section |
| `shared-notes.md` | UPDATE | Added session summary |

## Design Decisions
1. **CPU-based CVaR**: Bootstrapped scenarios with Gaussian kernel noise instead of GPU KDE. Same concept, works on any machine.
2. **scipy minimize SLSQP**: Not as fast as cuOpt PDLP, but available everywhere. ~4s per solve.
3. **Equal-weight benchmark**: Default comparison, same as cuFOLIO's backtest pattern.
4. **Yahoo Finance via stocks_client.py**: Uses existing infrastructure. No new API keys needed.
5. **Dashboard server as subprocess runner**: Dashboard calls Python CLI via subprocess, parses JSON output. Simple, debuggable.