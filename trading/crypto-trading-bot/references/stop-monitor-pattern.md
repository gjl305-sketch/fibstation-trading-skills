# Stop Monitor Pattern

## Execution Flow
1. Run `crypto-stop-monitor.py` every 1 minute via cron
2. Script checks positions against crypto-specific thresholds:
   - **Hard stop**: -8% from entry → auto-execute market sell order (Alpaca doesn't support stop_limit for crypto)
   - **Warning threshold**: -5% → generate alert, no action
   - **Risk exposure**: -2% to -5% with NO sell orders → proactive warning
   - **Volatility spike**: >12% swing from entry → alert
   - **Profit giveback**: Formerly positive, now within -1% to +1% → alert

## Crypto Thresholds (vs Equity)
| Threshold | Crypto | Equity |
|-----------|--------|--------|
| Hard stop | -8% | -3.5% |
| Warning | -5% | -5% |
| Risk zone | -2% to -5% (no stops) | N/A |

**Note**: Alpaca paper trading REJECTS `stop` and `stop_limit` order types for crypto (422 error). Use market orders for exits when P&L < -8%.

## Alert Prioritization

| Threshold | Action | Voice Alert |
|-----------|--------|-------------|
| P&L < -8% | Execute market sell (NOT stop_limit) | Yes - urgent message |
| P&L < -5% | Generate warning | No |
| P&L -2% to -5% (no stops) | Proactive warning | Optional (positions >3%) |
| No sell orders on -5%+ position | SYSTEM FAILURE | Yes - urgent |
| Profit giveback | Alert only | No |
| No issues | Silent | No |

## Voice Alert Format
For stop hits, use urgent tone:
```
Crypto stop alert! [SYMBOL] hit stop at [price]. Loss [X]%. Execute exit now.
```

## Output Format
```
🪙 CRYPTO STOP MONITOR — HH:MM UTC
   N positions checked

🔴 AUTO-SELL: SYMBOL — market sell @ $X (order:XXXXXX)
🟡 WARNING: SYMBOL qty entry=$X now=$Y P&L=Z% — no stop orders linked
🟢 PROACTIVE: SYMBOL P&L=Y% — consider stop placement
```
   N positions checked

🔴 AUTO-SELL: SYMBOL — stop_limit @ $X (order:XXXXXX)
🟡 WARNING: SYMBOL qty entry=$X now=$Y P&L=Z% — message
```

No output when all positions are within safe ranges (silent operation).

## Script: crypto-stop-monitor.py v2
Location: `./scripts/crypto-stop-monitor.py`
- Uses Alpaca Paper API for position data
- SSL context with hostname verification disabled for reliability
- Handles SIGTERM gracefully for cron cleanup
- Filters to crypto positions only (asset_class == "crypto")

## Session 2026-06-22 Verification
- DOTUSD: Entry $1.0153, Current $0.9708 = -4.38% (STOP TRIGGERED)
- Confirmed CoinGecko fallback works when Alpaca crypto endpoints return 401
- Voice alert generated via text_to_speech for stop-loss event