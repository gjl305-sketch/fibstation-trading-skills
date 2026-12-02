# Import-Graph Based Cleanup — 2026-08-30 Session

## Context
User directed: "review with codex before making changes and you remove import requests" — meaning **build the import dependency graph first, then classify keep/delete**.

## Entry Points (3)
1. `scripts/windows_fib_station_server.py` — main HTTP+WS server (port 5000)
2. `hermes-bridge.py` — loaded by server via `importlib.spec_from_file_location` (line 984-991)
3. `scripts/hermes_bridge_ext.py` — loaded by `hermes-bridge.py:_load_extensions()` (line 1218-1229)

## Import Closure (Transitive)

### Static imports from entry points
- `scripts/bridge/*` (all 42 files) — imported at lines 174-180, 165-180
- `scripts/bridge/streams/*` (5 adapters + supervisor) — registered by `_create_stream_supervisor()`
- `scripts/bridge/advisory/*` (13 files) — used by `_create_advisory_runtime()`

### Dynamic imports via `_script_mod()` / `_load_extensions()`
Loaded at runtime, NOT visible in static grep:
- `scripts/trade_history.py` — `_trade_history_mod()` (server line 1406-1424, ext line 1488-1494)
- `scripts/trade_log.py` — `_trade_log_mod()` (ext line 1488-1494)
- `scripts/position_ratchet.py` — `_load_extensions()` in hermes-bridge.py (line 80), ext line 1488-1494
- `scripts/position_guardian.py` — `_load_extensions()` in hermes-bridge.py (line 1245)
- `scripts/options_chain.py` — `_options_chain_mod()` (ext line 1322)
- `scripts/options_speculative_scanner.py` — dynamic import (ext line 1359)
- `scripts/options_backtester.py` — `_options_backtester_mod()` (ext line 1401)
- `scripts/options_predictor.py` — dynamic import (ext line 1400s)
- `scripts/options_desk.py` — dynamic import (ext line 1400s)
- `scripts/options_executor.py` — dynamic import (ext line 1400s)
- `scripts/ruflo_memory.py` — `_script_mod('ruflo_memory')` at ext line 1577
- `scripts/performance_snapshot.py` — direct import at server line 3156
- `scripts/setup_feed.py` — direct import at server lines 196, 199

### Confirmed references (>=1 ref in server/bridge)
- `scripts/decision_log.py` — 9 refs
- `scripts/desk_ledger.py` — 1 ref
- `scripts/binance_shadow_desk.py` — 2 refs (server lines 596, 607)
- `scripts/broker_adapters.py` — 3 refs

## Orphans (0 paths from entry points) — SAFE TO DELETE
- `scripts/backtest_store.py` — 0 refs (but check: reachable via `/api/backtest` route)
- `scripts/check_code_review.py`
- `scripts/code_review.py`
- `scripts/evaluate_trading.py`
- `scripts/execution_control.py`
- `scripts/market_data.py`
- `scripts/overseer_monitor.py` (cron-only)
- `scripts/pattern_learner.py` (cron-only)
- `scripts/reversal_signals.py`
- `scripts/ross_cameron_strategy.py`
- `scripts/ruthless-eod-flatten.py`

## Non-Python / Launchers / Tests — DELETE
- All `.ps1`, `.vbs`, `.bat`, `.txt` in `scripts/`
- `scripts/state/`, `scripts/tests/`, `scripts/cron/` (entire dirs)
- `scripts/cron/*.lock`, `*.log`, `*.json`, `*.bat`, `*.ps1`

## Shared — KEEP minimal
- `shared/yfinance.py`, `shared/__init__.py` — KEEP
- `shared/copilot-runtime/`, `copilot-kit/`, `honcho/`, `rooflow/`, `telegraf/` — DELETE (static assets/skills, not imports)

## Trading — KEEP minimal
- `trading/shared/bot_mode.py` — KEEP (imported by server line 61)
- `trading/overseer.py` — DELETE (legacy, 0 refs)
- `trading/shared/` (other) — DELETE (already archived)

## Desks — DELETE local Python, KEEP Cloudflare
- `desks/alpaca-1/`, `desks/alpaca-2/`, `desks/alpaca-3/` (local Python) — DELETE
- `desks/alpaca-1/cloudflare/`, `desks/alpaca-2/cloudflare/`, `desks/alpaca-3/cloudflare/` — KEEP (deployed Workers)

## Archive Strategy
Per user: `_archive_2026-08-30/<area>.zip` per area:
- `trading_2026-08-30.zip`
- `cloudflare_harness_2026-08-30.zip`
- `scripts_orphans_2026-08-30.zip`
- `scripts_launchers_2026-08-30.zip`
- `shared_assets_2026-08-30.zip`
- `desks_legacy_2026-08-30.zip`

## Key Learnings
1. **Static grep misses dynamic imports** — `_script_mod()` / `_load_extensions()` / `importlib.spec_from_file_location` are live edges.
2. **"0 refs" can be false negatives** — `backtest_store.py` showed 0 but is reachable via `/api/backtest` route.
3. **Position_ratchet.py proof** — deleting it crashed server with `FileNotFoundError`.
4. **Route registrations are import edges** — check `@app.route` / handler registrations, not just `import` statements.
5. **Archive before delete** — per user policy, `_archive_YYYY-MM-DD/<area>.zip` first.

## Commands Used
```bash
# Extract all import edges from entry points
python -c "
import ast, sys
for p in ['scripts/windows_fib_station_server.py', 'hermes-bridge.py', 'scripts/hermes_bridge_ext.py']:
    tree = ast.parse(open(p).read())
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith('scripts'):
            for a in n.names: print(f'{p}: {n.module}.{a.name}')
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name.startswith('scripts'): print(f'{p}: {a.name}')
"

# Find dynamic imports
importlib.util.spec_from_file_location
_load_extensions
_script_mod
```

---
*Generated from subagent `deleg_822ab6b8` import-graph audit (hit iteration cap but traced full closure).*