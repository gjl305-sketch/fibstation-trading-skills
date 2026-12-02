# Scripts Directory Audit — Detailed Checklist

## Pre-Audit State (2026-07-19)
- 165 files, 131 Python, ~1MB total
- 8 exact/near-duplicate pairs
- 8 scripts referencing removed Ruflo infrastructure
- 4 scripts referencing dead dashboard v3 (port 8767)
- 21 vision scan experiments (most <3KB stubs)
- 13 voice scripts (6 send_voice variants)

## Post-Audit State
- 95 Python files, ~1.3MB
- Zero active Ruflo dependencies
- Trade cron scripts consolidated in fib-station/scripts/

## Duplicate Pairs Found

| File A | File B | Type | Action |
|--------|--------|------|--------|
| hermes_clean_start.py | hermes-clean-start.py | EXACT (same md5) | Delete B |
| hermes_cleanup.py | hermes-cleanup.py | NEAR (pre-cooldown) | Delete B |
| hermes_startup.py | hermes-startup.py | NEAR (pre-cooldown) | Delete B |
| delta-overlay-run.py | delta_overlay_run.py | NEAR (only one exists) | N/A |

## Cron-Alive Scripts (protected)

| Script | Cron Job | Schedule |
|--------|----------|----------|
| profile-health-alpaca.py | profile-health-alpaca | */15 * * * * |
| profile-health-moomoo.py | profile-health-moomoo | */15 * * * * |
| profile-health-tradier.py | profile-health-tradier | */15 * * * * |
| profile-health-main-orchestrator.py | profile-health-main-orchestrator | */15 * * * * |
| profile-failure-gate.py | profile-failure-responder | every 2m |
| archive-profile-knowledge.py | profile-knowledge-archive | daily 20:30 ET |
| ledger-maintenance.py | ledger-minute-bar-maintenance | daily 02:15 ET |
| hermes-gateway-launcher.py | Task Scheduler | logon trigger |

## Dead Infrastructure References

### Ruflo (removed 2026-07-19)
Files that referenced Ruflo and were cleaned:
- generate-hermes-fib-audit-report.py — marked status as DISABLED
- hermes-self-scan.py — rewrote clean, removed check_ruflo()
- mcp_process_cleanup.py — removed from PROCESS_MAP
- self_improvement_loop.py — replaced refs with generic terms
- ruflo-pattern-learner.py — DELETED (pure ruflo)
- rag_ingest_trading.py — DELETED (ruflo RAG)
- memory-export.py, memory-export-mcp.py — DELETED (ruflo memory)

### Dashboard v3 (port 8767 dead)
- hermes-self-scan.py — rewrote check_dashboard() → check_fib_station() (port 5000)
- hermes-autostart.bat — refs removed
- start_fibo_dashboard.bat — DELETED
- boot-health-check.sh — refs removed

## Vision Scan Consolidation

Kept (production quality):
- vision_scan_macd.py (7KB) — main MACD scanner
- vision_scan_majors.py (6KB) — major indices
- vision_scan_positions.py — position checker
- vision_scan_alpaca_check.py — Alpaca account check
- vision_scan_analyze.py — analysis engine
- vision_scan_volume.py — volume scanner

Deleted (18 experiments):
vision_scan.py, vision_scan_bars.py, vision_scan_candidates.py,
vision_scan_candidates2.py, vision_scan_check.py, vision_scan_coingecko.py,
vision_scan_details.py, vision_scan_fetch.py, vision_scan_movers.py,
vision_scan_orders.py, vision_scan_tvparse.py, vision-scan-candidates.py,
vision-scan-filter.py, vision_acct_check.py, vision_market_state.py,
vision_tts.py, cg_vision_analyze.py, cg_vision_filter.py

## Trade Scripts Moved to Fib Station (20 files)

profile-health-alpaca.py, profile-health-moomoo.py, profile-health-tradier.py,
profile-health-main-orchestrator.py, profile-failure-gate.py,
archive-profile-knowledge.py, ledger-maintenance.py, profile-control-plane.py,
profile-event-learning.py, profile-cron-dispatcher.py, profile-cron-entry.py,
migrate-profile-cron-manifests.py, cron-outcome-control-plane.py,
group-performance-review.py, trade_outcomes.json, scanner_log.json,
scanner_log.jsonl, options-trading-rules.json, trading-rules.json,
tuned_thresholds.json
