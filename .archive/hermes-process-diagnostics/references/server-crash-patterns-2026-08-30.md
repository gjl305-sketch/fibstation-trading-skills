# Server Crash Patterns & Recovery — 2026-08-30 Session

## Context
Fib Station server (`scripts/windows_fib_station_server.py`) crashed twice in this session due to missing load-bearing modules removed during cleanup:

1. **Crash 1** — `position_ratchet.py` deleted → `FileNotFoundError` in `hermes_bridge_ext.py:_load_extensions()`
2. **Crash 2** — `cloudflare_harness.py` deleted (was in `scripts/bridge/streams/`) but still referenced

Both crashes were prevented by the `restart_failed()` patch in `BrokerStreamSupervisor` (added 2026-08-30), but the root cause was **import-graph-blind cleanup**.

## Crash Signature
- Port 5000 stops LISTENING
- No python/pythonw process found
- `logs/fib-station-server.err.log` shows the traceback
- `logs/fib-station-server.log` ends abruptly
- Supervisor state: `{"fib-station":{"restarts":N,"parked":true,"lastRestartAt":...}}`

## Recovery Sequence (Validated)
```bash
# 1. Clear supervisor parked state
echo '{"fib-station":{"restarts":0,"parked":false,"lastRestartAt":null}}' > logs/fib-supervisor.state.json

# 2. Rotate err log (preserve evidence)
mv logs/fib-station-server.err.log logs/fib-station-server.err.$(date +%Y%m%d-%H%M%S).log

# 3. Restore missing load-bearing files (git checkout or re-create)
git checkout -- scripts/position_ratchet.py
# python -m py_compile scripts/position_ratchet.py scripts/windows_fib_station_server.py  # verify

# 4. Restart via canonical launcher
powershell.exe -ExecutionPolicy Bypass -NoProfile -File scripts/start-fib-station.ps1

# 5. Verify health
curl -s -m 4 http://127.0.0.1:5000/api/health | python -c "import sys,json; d=json.load(sys.stdin); print('status:', d['status']); print('bridge_ws:', d['bridge_ws']['server_ready'])"
```

## Prevention Rule (Class-Level)
**Never classify a file as "safe to delete" without building the import closure from the three entry points.**

### Entry Points (3)
1. `scripts/windows_fib_station_server.py`
2. `hermes-bridge.py` (loaded via `importlib.spec_from_file_location`)
3. `scripts/hermes_bridge_ext.py` (loaded via `_load_extensions()`)

### Live Edge Types
- **Static**: `import X`, `from Y import Z`
- **Dynamic**: `importlib.spec_from_file_location`, `_load_extensions()`, `_script_mod(name)`, `_trade_history_mod()`, etc.
- **Route registration**: `/api/backtest` → loads `backtest_store.py` dynamically

### Load-Bearing Files NOT in Cron (Must Keep)
| File | Loaded Via | Evidence |
|------|------------|----------|
| `position_ratchet.py` | `_load_extensions()` → `_script_mod()` | Crash proof: deleted → server died |
| `trade_history.py` | `_trade_history_mod()` + `_script_mod()` | Server line 1406-1424 |
| `trade_log.py` | `_trade_log_mod()` | ext line 1488-1494 |
| `position_guardian.py` | `_load_extensions()` | hermes-bridge.py line 1245 |
| `performance_snapshot.py` | Direct import | Server line 3156 |
| `setup_feed.py` | Direct import | Server lines 196, 199 |
| `options_chain.py` | `_options_chain_mod()` | ext line 1322 |
| `options_speculative_scanner.py` | Dynamic import | ext line 1359 |
| `options_backtester.py` | `_options_backtester_mod()` | ext line 1401 |
| `ruflo_memory.py` | `_script_mod('ruflo_memory')` | ext line 1577 |

## Key Learning
**"0 refs from static grep" ≠ "not imported at runtime".** The `_script_mod()` pattern in `hermes_bridge_ext.py` loads `scripts/{name}.py` at first request. These files are invisible to `grep -r "from scripts"` but are live dependencies.

## Diagnostic Checklist Before Any Cleanup
- [ ] Build import graph from 3 entry points using AST
- [ ] Walk transitive closure including dynamic imports
- [ ] Cross-check route registrations (handler → module)
- [ ] Classify: keep if ≥1 path from entry point, delete if 0
- [ ] Archive before delete: `_archive_YYYY-MM-DD/<area>.zip`
- [ ] Test compile + health check after each batch delete

---
*Generated from 2026-08-30 session: Fib Station crashed twice due to import-graph-blind cleanup. Subagent `deleg_822ab6b8` traced full import closure.*