---
name: portfolio-backtester
description: Portfolio-level backtesting with Mean-Variance and CVaR optimization — equities, ETFs, crypto. CPU-based (numpy/scipy), no GPU needed. Integrated with Hermes trading dashboard.
category: trading
metadata:
  hermes:
    tags: [backtesting, portfolio-optimization, mean-variance, cvar, risk-management, dashboard]
    related_skills: [automated-trading-bot, cufolio, momentum-scalping-strategy, stocks]
---

# Portfolio Backtester

## Overview

Backtest and optimize stock/crypto portfolios using Mean-Variance (Markowitz) or CVaR (Conditional Value-at-Risk) optimization — all CPU-based with numpy/scipy. No GPU or cuOpt required.

**Use when:**
- User asks to backtest a basket of tickers
- User wants optimal portfolio weights for a set of holdings
- User wants to compare a portfolio against an equal-weight benchmark
- User asks "what's the best allocation for these stocks?"
- cuFOLIO/cuOpt is unavailable (no GPU) and you need an equivalent

**Do NOT use for:**
- Single-stock analysis (use the `stocks` skill)
- Real-time trading signals (use scanners/crons)
- Options pricing or options backtesting

## Files

| File | Location | Purpose |
|------|----------|---------|
| Main module | `scripts/trading_backtest.py` | CLI + API: fetch, returns, optimize, backtest, frontier |
| Tests | `scripts/tests/test_backtest.py` | 9 TDD tests (run via `.venv` pytest) |
| Dashboard server | `scripts/dashboard-server.py` | HTTP server with `/api/backtest` endpoint |
| Dashboard HTML | `~/Desktop/trading-dashboard.html` | UI with Backtest tab (allocation bars, metrics, benchmarks) |

## Quick Start

### CLI
```bash
python3 /c/Users/germi/AppData/Local/hermes/scripts/trading_backtest.py QQQ SPY AAPL --days 252 --method mean_variance
```

### API (via dashboard server)
```bash
curl -s http://127.0.0.1:8770/api/backtest \
  -X POST -H 'Content-Type: application/json' \
  -d '{"tickers":["QQQ","SPY"],"method":"mean_variance","days":60}'
```

### Tests
```bash
/c/Users/germi/.venv/Scripts/python.exe -m pytest scripts/tests/test_backtest.py -v
```

## Architecture

```
┌──────────────────────┐      HTTP      ┌──────────────────────┐
│  Trading Dashboard   │ ←──────────→   │  dashboard-server.py │
│  (HTML + JS)         │  /api/backtest │  (port 8770)         │
└──────────────────────┘                └──────────┬───────────┘
                                                   │ subprocess
                                                   ↓
┌─────────────────────────────────────────────────────────────┐
│  trading_backtest.py                                       │
│  ┌─────────┐  ┌──────────┐  ┌────────────┐  ┌───────────┐ │
│  │ Yahoo   │→ │ Returns  │→ │ Optimizer  │→ │ Backtest  │ │
│  │ prices  │  │ (LOG)    │  │ (MV/CVaR)  │  │ + Metrics │ │
│  └─────────┘  └──────────┘  └────────────┘  └───────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## Data Sources

| Source | Method | Pros | Cons |
|--------|--------|------|------|
| Yahoo Finance (stocks skill) | `stocks_client.py history` | Free, full history | Rate limited, unofficial API |
| Alpaca MCP | `mcp_alpaca_get_stock_bars` | Official, real-time | Paper accounts: IEX only |
| CSV file | Direct `pd.read_csv` | Accurate, controlled | User must supply |

Default: Yahoo Finance via the installed `stocks` skill. Falls back to Alpaca if stocks skill unavailable.

## API Reference

### `fetch_price_history(tickers, days=60, source="yahoo")`
Returns `pd.DataFrame` with date index and ticker columns.

### `compute_returns(prices, return_type="log")`
Returns `pd.DataFrame` of returns. First row dropped (NaN from shift).

### `optimize_mean_variance(returns, risk_aversion=1.0, w_min=0.0, w_max=1.0)`
Markowitz mean-variance optimization using scipy SLSQP. Returns `pd.Series` of weights summing to 1.0.

### `optimize_cvar(returns, confidence=0.95, risk_aversion=1.0, w_min=0.0, w_max=1.0, num_scen=10000)`
CVaR optimization using bootstrapped scenarios with Gaussian kernel. Returns `pd.Series` of weights.

### `backtest_portfolio(returns, weights, benchmark_returns=None)`
Returns dict with: `total_return`, `sharpe`, `sortino`, `max_drawdown`, `volatility`, `cvar_95`, and optional benchmark comparisons.

### `efficient_frontier(returns, ra_min=0.1, ra_max=10.0, ra_num=25)`
Returns `pd.DataFrame` with `risk_aversion`, `expected_return`, `volatility`, `sharpe`, `weights` columns.

## Dashboard Integration

Backtesting is available on **two** dashboard servers:

| Server | Port | Endpoint | Setup |
|--------|------|----------|-------|
| Standalone backtest server | 8770 | `POST /api/backtest` | `python dashboard-server.py --port 8770` |
| Dashboard v3 (integrated) | 8767 | `POST /api/backtest` | `python dashboard-server-v3.py 8767` |

### Dashboard v3 Integration Pattern (Runtime Import)

Dashboard v3 (port 8767) imports `trading_backtest.py` at runtime via `importlib` inside the HTTP handler, NOT as a subprocess call. This avoids the serialization/deserialization overhead of the standalone server.

```python
# Inside the HTTP handler's do_POST, not at module import:
import sys, importlib.util
sys.path.insert(0, str(SCRIPTS_DIR))
spec = importlib.util.spec_from_file_location("trading_backtest",
    SCRIPTS_DIR / "trading_backtest.py")
bt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bt)

# Then call directly (no subprocess):
prices = bt.fetch_price_history(tickers, days)
returns = bt.compute_returns(prices)
weights = bt.optimize_mean_variance(returns)
metrics = bt.backtest_portfolio(returns, weights)
```

**Benefits over subprocess/CLI:**
- Returns real Python objects (dicts, floats), not JSON strings
- `import pandas as pd` is available inside the handler for post-processing
- No temp files or stdout parsing
- Full Python traceback on errors via `traceback.format_exc()`

### Standalone Server (Port 8770)

The original `dashboard-server.py` on port 8770 uses subprocess to call the CLI:
1. Serves the HTML dashboard at `GET /`
2. Exposes `POST /api/backtest` — runs the backtest CLI and returns JSON
3. The dashboard HTML has a Backtest tab with:
   - Ticker input (comma-separated)
   - Method selector (Mean-Variance / CVaR)
   - Days input
   - Run button
   - Results: allocation bars, 6-metric performance grid, benchmark comparison

Start the standalone server:
```bash
python3 /c/Users/germi/AppData/Local/hermes/scripts/dashboard-server.py --port 8770
```

## cuFOLIO GPU Fallback Pattern

When the user invokes cuFOLIO but no NVIDIA GPU + cuOpt is available:
1. Detect: `python3 -c "import cvxpy as cp; print(hasattr(cp, 'CUOPT'))"` → False
2. Report: "cuOpt GPU solver not available on this machine"
3. Offer: "Building CPU-based equivalent using numpy/scipy with same Mean-CVaR concepts"
4. Use: `optimize_mean_variance()` for Markowitz or `optimize_cvar()` for CVaR with bootstrapped scenarios

The bootstrapped CVaR approach replaces cuFOLIO's GPU KDE scenarios with a smoothed bootstrap (Gaussian kernel noise) — same conceptual approach, runs on CPU.

## Return Types

| Type | Formula | Use Case |
|------|---------|----------|
| LOG | `ln(P_t / P_{t-1})` | Default. Normal distribution assumption. |
| SIMPLE | `(P_t - P_{t-1}) / P_{t-1}` | Conservative. Direct percentage interpretation. |

## Output Metrics

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| Total Return | `(final_equity / initial_equity) - 1` | Raw portfolio return over the period |
| Sharpe | `sqrt(252) * mean(excess) / std(excess)` | Risk-adjusted return (>1 good, >2 great) |
| Sortino | `sqrt(252) * mean(excess) / std(negative_excess)` | Downside-risk-adjusted return |
| Max Drawdown | `min((equity - peak) / peak)` | Worst peak-to-trough loss (positive %) |
| Volatility | `std(returns) * sqrt(252)` | Annualized portfolio risk |
| CVaR (95%) | `mean(worst 5% of returns)` | Expected loss in worst 5% of scenarios |

## Benchmark Comparison

When a benchmark is provided (default: equal-weight portfolio), additional metrics are returned:
- `benchmark_total_return`
- `benchmark_sharpe`
- `benchmark_volatility`
- `excess_return` = portfolio_return - benchmark_return

## Performance

- 4 ticker Mean-Variance: ~4s per solve
- 3 ticker CVaR (10k scenarios): ~5s per solve
- Efficient frontier (25 points): ~100s
- CLI with Yahoo data fetch: ~20-30s total

## TDD Pattern

Every function was built with test-driven development:
1. **RED**: Write failing test in `tests/test_backtest.py`
2. **Verify RED**: `pytest tests/test_backtest.py::test_name -v` → FAIL
3. **GREEN**: Write minimal implementation
4. **Verify GREEN**: Same command → PASS

9 tests covering: data fetch, empty input handling, log returns, simple returns, mean-variance optimization, risk aversion scaling, CVaR optimization, backtest metrics, benchmark comparison.

## Pitfalls

| Pitfall | Resolution |
|---------|------------|
| **Long-only constraint enforced** | `w_min=0.0` by default. Passing `w_min < 0` raises `ValueError` — Alpaca free tier does not allow shorting. |
| **Concentrated allocation** | Mean-Variance at low risk_aversion often picks 1 best asset. Increase risk_aversion or set w_max < 1.0 to force diversification. |
| **Solver convergence** | scipy SLSQP may fail on ill-conditioned data. Retry with different `x0` or increase `maxiter`. |
| **Yahoo Finance rate limits** | Add 0.5s delay between ticker fetches. Fall back to Alpaca. |
| **venv Python ≠ system Python** | Use absolute path to `.venv/Scripts/python.exe` for pytest and imports. System `python3` lacks pandas/scipy. |
| **no_agent cron can't call hermes_tools** | The backtest script uses stdlib + subprocess only — safe for cron. |
| **Dashboard server auto-detection** | If the dashboard API fetch fails, the Backtest tab shows CLI instructions. Start `dashboard-server.py --port 8770` manually, or via Task Scheduler. |
| **Dashboard server HTTP/0.9 on Windows/MSYS** | Python's `http.server` sends HTTP/0.9 responses which curl rejects with `Received HTTP/0.9 when not allowed`. Fix: run with `nohup python3 dashboard-server.py --port 8770 > /tmp/dashboard.log 2>&1 &` and verify with `curl -v`. The server works for browser/SSE clients; curl just rejects the response format. |
| **cufolio GPU/cuOpt unavailable** | If `cvxpy` lacks `CUOPT` (no GPU, no cuOpt install), use CPU portfolio-backtester as drop-in equivalent. Same Mean-CVaR concepts: `optimize_mean_variance()` for Markowitz, `optimize_cvar()` with bootstrapped scenarios (Gaussian kernel) for CVaR. Document this fallback in any workflow that invokes cufolio. |
| **Crypto CVaR negative returns in bear periods** | Recent 60-day crypto windows show negative Sharpe. Use longer lookbacks (252d) or equity universes for validation. CVaR allocation still diversifies with w_max constraints. |

## References

- `references/session-2026-06-15-backtesting-framework.md` — Build session details: TDD cycle, API verification results, QQQ/SPY/AAPL backtest outputs