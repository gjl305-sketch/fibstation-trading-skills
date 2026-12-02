# Dashboard v3 Backtest Integration — 2026-06-27

## What Was Done

Integrated the `trading_backtest.py` portfolio optimization engine into `dashboard-server-v3.py` (port 8767) as an in-process handler, replacing the subprocess-based standalone server (port 8770) for the primary dashboard.

## Architecture

```
POST /api/backtest {"tickers":["QQQ","SPY"], "method":"mean_variance", "days":60}
         │
         ▼
  Handler._backtest(body)
         │
         ▼
  run_backtest(tickers, method, days)
    │  importlib.import_module("trading_backtest")
    │  bt.fetch_price_history(tickers, days)  ← Yahoo Finance
    │  bt.compute_returns(prices)
    │  bt.optimize_mean_variance(returns) or bt.optimize_cvar(returns)
    │  bt.backtest_portfolio(returns, weights)  ← metrics computation
    │  bt.efficient_frontier(returns, ra_num=10)  ← 10-point frontier
    │
    ▼
  Returns JSON: {allocation, metrics, frontier, tickers, method, prices_from, prices_to, n_observations}
```

## Key Code Pattern — importlib Runtime Import

The `trading_backtest.py` module must be imported at runtime inside the handler, NOT at module load time, to avoid startup latency and import-order issues:

```python
def run_backtest(tickers, method="mean_variance", days=252):
    sys.path.insert(0, str(SCRIPTS))
    import importlib.util
    import pandas as pd
    spec = importlib.util.spec_from_file_location("trading_backtest",
        SCRIPTS / "trading_backtest.py")
    bt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bt)
    # ... call bt functions directly ...
```

**Critical: import pandas in the handler** — the `trading_backtest` module has pandas as a top-level import, but the handler code also needs it for `pd.Series()` when building equal-weight benchmarks.

## Test Suite

Tests at `scripts/tests/test_dashboard_v3.py`. Cover:

| Test Class | Tests | What It Checks |
|------------|-------|----------------|
| TestDashboardHealth | 3 | health endpoint, agent list, root HTML |
| TestBacktestEndpoint | 4 | tickers required, mean-variance returns, CVaR works, frontier included |
| TestProfileAudit | 6 | all 4 profiles have correct MCP, prefill, Headroom config |
| TestMCPConnectivity | 4 | Headroom (8787), Dashboard (8767), Moomoo (11111) ports, module imports |

Run: `python -m unittest tests/test_dashboard_v3.py -v`

## Verification (22 Point Checklist)

1. Config files exist: moomoo, alpaca-crypto
2. Each has ruflo MCP server
3. Each has prefill_messages_file
4. cloudforge routes via Headroom (localhost:8787)
5. Dashboard source has `import trading_backtest`
6. Dashboard has `run_backtest()` function
7. Dashboard has `_backtest()` handler
8. Dashboard routes `POST /api/backtest`
9. Test file covers backtest endpoint class
10. Test file covers profile audit class
11. Test file covers MCP connectivity class
12. Dashboard port 8767 listening
13. Headroom port 8787 listening
14. Health endpoint returns `status: ok`
15. Alpaca credentials present
16. Backtest returns allocation weights
17. Backtest computes Sharpe ratio
18. Backtest returns efficient frontier points
19. Backtest has total_return metric
20-22. Python3 venv path test (not system python3 stub)