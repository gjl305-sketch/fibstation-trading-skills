# Scanner Inventory Reference

Canonical locations for this Hermes trading setup:

| Item | Path |
|---|---|
| Active scanner scripts | `C:/Users/germi/AppData/Local/hermes/scripts/` |
| Scanner run logs | `C:/Users/germi/AppData/Local/hermes/scripts/logs/` |
| Cron definitions | Hermes cron job list (`cronjob action=list`) |
| Top-level script copies | `C:/Users/germi/` may contain old copies; do not treat as source of truth |

Scanner scripts verified in the active Hermes scripts folder:

| Scanner | File |
|---|---|
| Low-float premarket | `low-float-scanner.py` |
| Premarket alert | `premarket-alert.py` |
| Fast peak scanner | `fast-peak-scanner.py` |
| Fast active scanner | `fast-active-scanner.py` |
| Fast quiet scanner | `fast-quiet-scanner.py` |
| Fast market scanner | `fast-market-scanner.py` |
| Top gainers realtime | `top-gainers-realtime.py` |
| Crypto movers | `crypto-movers-scanner.py` |
| Crypto momentum | `crypto-momentum-scanner.py` |
| Crypto trading bot scanner | `crypto-trading-bot-scanner.py` |
| Stock gapper trader | `stock-gapper-trader.py` |
| Options momentum | `options-momentum-scanner-v3.py` |
| Options speculative | `scan_options_cron.py` |
| Sell-off detector | `sell-off-detector.py` |
| Daily heatmap | `daily-heatmap-report.py` |
| Loop runner | `loop_runner.py` |
| Scanner optimizer | `scanner-auto-optimizer.py` |

Latest verified output observed on 2026-06-16 06:21 CT:

```text
crypto-movers-scanner_20260616_062147.log
No hot signals
Notable 1h movers:
  LAB   +5.9% | Vol: $33M   | Score: 37
  HYPE  +2.4% | Vol: $2417M | Score: 37
  UNI   +2.0% | Vol: $432M  | Score: 47
  BCH   -1.8% | Vol: $254M  | Score: 20
  TAO   -1.2% | Vol: $280M  | Score: 28
Scanned 50 coins. Found 0 hot signals, 5 notable movers.

stock-gapper-trader_20260616_062149.log
Exit: 0
STDOUT: (none)
STDERR: (none)
```

Cron status observed in the same pass:

- Most scanner cron jobs were disabled (`enabled: false`).
- The only enabled cron jobs observed were `script-loop-runner` and `scanner-auto-optimizer-daily`.
- Several disabled scanner jobs had `last_delivery_error: platform 'telegram' not configured/enabled`; treat this as delivery/profile configuration, not proof that the scanner logic failed.
- If a scanner log shows `STDOUT: (none)`, report it as silent/empty output, not as “no scan.”

Operational rule: when asked “where the scans,” combine three facts before answering: (1) cron job `workdir`/`script`, (2) file existence in `AppData/Local/hermes/scripts`, and (3) latest timestamped log in `AppData/Local/hermes/scripts/logs`.
