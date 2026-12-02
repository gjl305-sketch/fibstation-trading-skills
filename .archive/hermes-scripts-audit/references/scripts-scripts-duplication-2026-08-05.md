# scripts/scripts/ Duplication Audit — 2026-08-05

## Summary
The `scripts/scripts/` directory is a near-exact mirror of `scripts/` with ~11 identical files and ~60+ files that exist only in `scripts/scripts/`. The entire `scripts/scripts/` tree is a candidate for archival.

## Files in BOTH scripts/ and scripts/scripts/ (identical content)
- crypto-ruthless-scalper.py
- eod-flatten-extended.py
- health_watchdog.py
- moomoo-ruthless-scalper.py
- pattern_learner.py
- performance-review.py
- position-alert-cycle.py
- ruthless-eod-flatten.py
- ruthless-momentum-scalper.py (DIFFERENT — scripts/ is newer)
- strategy_core.py
- trading_watchdog.py

## Files ONLY in scripts/scripts/ (not in cron, not wired to Fib Station)
- alpaca_market_stream.py, alpaca_snapshots.py, alpaca_ws_client.py
- analyze_patterns.py, archive-profile-knowledge.py, audit_fresh.py
- backtest_scale_out.py, cancel_qure_buys.py, caveman_compress.py
- check_flatten.py, cron-voice-deliver.py, crypto_scan_cycle.py
- daily-heatmap-report.py, dry_run_all.py, final_filter.py
- forward_test_ross.py, generate-hermes-fib-audit-report.py, germ_backtest.py
- hermes_clean_start.py, hermes_cleanup.py, hermes_process_guard.py
- hermes-clean-start.py, hermes-cleanup.py, hermes-self-scan.py, hermes-startup.py
- holiday_scan.py, honcho-trade-recorder.py, inspect_long_dte.py
- ledger-maintenance.py, live-data-feed.py, mcp_process_cleanup.py
- pipecat_market_voice_agent.py, position_macd.py, positions_check.py
- premarket_catalyst_scanner.py, premarket_scanner_moomoo.py
- profile_credentials.py, profile-control-plane.py, profile-failure-gate.py
- profile-health-*.py, quick-cg-scan.py, refresh-daily-universe.py
- run_15min_check.py, run_self_improvement_loop_once.py
- scalp_status_routine.py, scanner_debug.py, self_improvement_loop.py
- sell-off-detector.py, send_voice*.py, send-tg-crypto.py, send-voice-tg.py
- stock-eod.py, stock-gapper-trader.py, stock-monitor.py
- stop_analysis.py, telegram_send.py, telegram_update.py
- token_usage_log.py, top-gainers-realtime.py, trade_mode.py
- trading_bootstrap.py, update_gateway_fib.py, verify_bots.py
- verify_candidates.py, wolf_fill_monitor.py, wolf_session.py
- xai_voice_agent.py, xai_voice_market_update.py

## Key Finding
The `scripts/scripts/` tree is NOT wired to any cron job or Fib Station server route. All cron jobs reference scripts from the root `scripts/` directory. The `scripts/scripts/` copies are dead code from a prior refactor.

## Recommended Action
Move the entire `scripts/scripts/` directory to an external archive folder and zip it. The 11 shared files can be verified as identical (or updated) before archival.