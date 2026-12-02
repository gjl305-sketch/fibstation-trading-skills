---
name: fib-station-tdd
category: trading
description: "TDD test suite for Fib Station — run after server changes."
---

# Fib Station TDD Test Suite

## Quick Run
```bash
cd C:/Users/germi/Desktop/trading-system-overhaul-2026-07-23/scripts/tests
python -m pytest test_fib_station_endpoints.py -v --tb=short
```

## What's Tested (109 tests, 18 test classes)

| Class | Count | Covers |
|-------|-------|--------|
| TestHealthEndpoint | 13 | /api/health — status, service name, port, project_root, hermes_root, timestamp, connections (frontend, honcho, copilotkit, brokers) |
| TestHermesAccount | 10 | /api/hermes/account — equity, cash, buying_power, portfolio_value, status, daytrade_count, pattern_day_trader, last_equity |
| TestHermesPositions | 3 | /api/hermes/positions — is list, entry shape |
| TestHermesStats | 10 | /api/hermes/stats — total_trades, wins, losses, win_rate, total_pnl, profit_factor, brokers, avg_hold_minutes |
| TestHermesTrades | 6 | /api/hermes/trades — shape, limit param, broker filter |
| TestHermesMovers | 5 | /api/hermes/movers — shape, sort order |
| TestHermesAgents | 7 | /api/hermes/agents — shape, brokers, model |
| TestHermesMemory | 4 | /api/hermes/memory — profileId, facts, provider |
| TestHermesLearning | 3 | /api/hermes/learning/status — available, namespaces |
| TestHermesGainers | 3 | /api/hermes/portfolio/gainers — shape |
| TestHermesDecisionLog | 2 | /api/hermes/decision-log |
| TestHermesScanner | 2 | /api/hermes/scanner |
| TestHermesSettings | 2 | /api/hermes/settings |
| TestHermesWsStatus | 1 | /api/hermes/ws/status |
| TestHermesCron | 1 | /api/hermes/cron |
| TestHermesMarket | 3 | /api/hermes/market/* |
| TestStreamsStatus | 8 | /api/streams/status — all broker streams, field validation |
| TestMarketClock | 1 | /api/market/clock |
| TestDiagnostics | 2 | /api/diagnostics/agents |
| TestLedger | 2 | /api/ledger, /api/ledger/health |
| TestConversations | 1 | /api/conversations |
| TestStaticFiles | 6 | /, /support.js, /moomoo-desk.html, 404 |
| TestCORS | 2 | CORS headers on health + hermes |
| TestCSRFProtection | 1 | POST without session → 403 |
| TestPerformance | 7 | Response times <15s for all major endpoints |
| TestErrorHandling | 3 | Unknown routes → 404/403 |

## Test baseline cleanup (2026-09-22, post-ae596d0)

- 32 obsolete/hanging modules archived to `scripts/tests/_archive_retired/` (renamed `archived_test_*.py` so pytest skips them; provenance per group in its README). Root cause of most pre-existing failures: the 2026-08-31 `cd54245 "agent ingress"` cull deleted the in-repo desk daemons + agent surfaces (desks moved to CF workers) without moving their tests.
- `test_trading_stack_launcher` was rewritten as a STATIC launcher-text guard: driving the real PowerShell launcher hangs because killed powershell's grandchildren inherit the stdout pipe (EOF never arrives, `subprocess.run(timeout=30)` can't fire on Windows).
- `test_overseer_ledger` line-limit guard now has a `LINE_LIMIT_ALLOWANCE` map — keep it updated when overseer modules grow or get split.
- pytest tmpdir cleanup crashes on Windows (`pytest-of-germi/pytest-current` PermissionError in `cleanup_dead_symlinks`) — always pass `--basetemp="$LOCALAPPDATA/Temp/<name>"`.

## Suite Baseline (verified 2026-09-22 @ cd09183/ae596d0, feat/ui-hardening-premium)

- Full `scripts/tests` run: 555 passed / 43 failed — ALL 43 failures pre-exist at pristine cd09183 (crypto_scalper, fib_cron_events, desk_line_limits, alpaca_audit_probe, fib_bootstrap_launcher etc). Verify new failures against a `git worktree` of the checkpoint before blaming your change.
- 18 `test_desk_*.py` modules fail COLLECTION (imports like `logger`, `staleness` — desk modules missing from the snapshot tree, not fixable by tests).
- `test_trading_stack_launcher.py::test_launcher_does_not_start_or_wait_for_legacy_daemons` HANGS (~7min, spawns launchers) — run suites with a per-module timeout or exclude it.
- `test_fills_supplement_deadline.py` targets `AlpacaAdapter._ssl_context` which lives in the fib-station (gjl305-sketch/fib-station) repo, NOT trading-system-overhaul — untracked WIP, do not commit here.
- Frame/cycle association contract lives in `scripts/tests/test_frame_cycle_association.py`: `_bind_frame_packet` stamps packet/cycle on the frame at serve time; `_finalize_desk_frame` resolves via packet binding or cycle_id; reason string is `cycle_event_has_no_packet_id` (older tests citing `cycle_event_has_no_identity` are stale).

## Restart/measurement procedure (initial data-wave)

1. Sampler hitting `/api/health` + `/api/data/desk-snapshots` (advisory token header) at 1s cadence, log first-200 + first-3-fresh (age_seconds<150).
2. Stop via `scripts/stop-fib-station.ps1`, start via direct `pythonw scripts/windows_fib_station_server.py` Start-Process (skips the launcher's own 30x1s wait loop).
3. Boot stages log to stderr as `[boot-timing] +Xs <stage>` (added 2026-09-22). Boot is 6-12s; the pre-fix data wave (86-127s) came from lazy account refresh + a 4s Influx timeout in the snapshots read path — fixed via boot warm thread + local-ingestion-first reads.

## Journal-wedge pattern (2026-09-23, fixed in 60b6387)

- `overseer/research_frame.py` day journals are per-UTC-day (`state/decision-frames/<desk>/<YYYY-MM-DD>.jsonl`, day ends 7PM CT). For weeks the ~220KB raw board was re-serialized on EVERY revision (collect + packet bind + cycle finalize), so journals hit ~200MB/desk and `record()`'s dedupe (`_has_content`) + markdown render re-scanned the whole day per record. 38 threads stacking inside those scans starved the GIL: health curl 000 while netstat still shows :5000 LISTEN, thread dump shows everything in `day_frames/_has_content`. Diagnose wedges with the server's thread dump before touching anything else.
- Fix contract: raw is journaled ONCE per frame (sha256-keyed); later revisions carry `__raw_omitted__:true`; `day_frames()` re-attaches raw on read; `latest.json` always carries raw; byte-identical re-records remain duplicates under both spellings. Regression test: `test_research_frame.py::StoreTests::test_revisions_store_raw_once_and_day_frames_reattaches_it`.
- If you find an oversized day journal again, compact in place with scratch `compact_frames.py <path> [keep_raw_frames]` (keeps latest revision per frame_id, gzips the original to `.precompact.jsonl.gz`) with the server STOPPED.
- Desk workers + bar streams are market-session-gated: overnight, stale frames and deck cards frozen at "2 BARS" are EXPECTED, not a wedge. Chart wheel/pan live tests need >=10 bars — only possible in sessions; a no_agent cron script (scratch/premarket_chart_live_test.py + cdp_live_test.py via CDP :9223) runs it premarket.

## Key Lessons (from TDD run)

1. **Stats endpoint is slow** (~12s) — parses large trade history JSONL. Use 15s timeout.
2. **Movers endpoint is slow** (yfinance calls) — separate performance test with generous timeout.
3. **Connection exhaustion** — ThreadingHTTPServer saturates after ~100 rapid requests. Use retries with backoff in test helper.
4. **Moomoo market stream can be "stale"** — add to valid states alongside live/error/offline/degraded.
5. **Ledger requires CSRF session** — `/api/ledger` returns 403 without session cookie. Test accepts 200 or 403.
6. **POST unknown routes return 403** — CSRF check runs before routing. Test accepts 403/404/405.
7. **Static files need direct urlopen** — JSON helper with `Accept: application/json` header can fail on static file routes under connection pressure. Use raw `urlopen` for static file tests.
