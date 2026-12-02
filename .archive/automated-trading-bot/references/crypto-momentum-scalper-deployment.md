# Crypto Momentum Scalper Deployment (2026-06-27)

## Overview
Autonomous 24/7 crypto trading infrastructure deployed mirroring equity momentum-scalping strategy (ross-scalper.py rules) for Alpaca crypto pairs. Integrated into the existing cron-based automated trading bot architecture.

## Strategy Rules (Mirrored from Equity)
| Parameter | Value | Source |
|-----------|-------|--------|
| Min 24h Gap | 30% | ross-scalper.py |
| Min Relative Volume | 5x | ross-scalper.py |
| Min Dollar Volume | $500K | ross-scalper.py |
| Hard Stop | 6% | ross-scalper.py |
| Trailing Stop | 3% | ross-scalper.py |
| Position Size | 10% portfolio | ross-scalper.py |
| Max Hold Time | 5 minutes | ross-scalper.py |
| Scale-out 1 | 50% @ +8% | momentum-scalping-strategy |
| Scale-out 2 | 30% @ +15% | momentum-scalping-strategy |
| Trail Remainder | 3% | momentum-scalping-strategy |

## New Scripts Deployed
| Script | Purpose | Schedule |
|--------|---------|----------|
| `crypto-momentum-scalper.py` | All-in-one scanner + executor + monitor | `*/3 * * * *` (every 3 min) |
| `crypto-stop-monitor.py` | Position stop/trail/scale-out enforcement | `*/1 * * * *` (every 1 min) |
| `crypto-momentum-scanner.py` | Broad 15-min momentum scan for Telegram | `*/15 * * * *` |

## Cron Jobs (cloudforge profile)
```json
{
  "crypto-momentum-scalper": "*/3 * * * *",
  "crypto-stop-monitor-1min": "*/1 * * * *",
  "crypto-momentum-scanner": "*/15 * * * *"
}
```
All enabled, `no_agent=True`, `deliver="origin"`, workdir=`C:\Users\germi\AppData\Local\hermes`

## Key Implementation Details
- **Dynamic symbol discovery**: Alpaca `/v2/assets?asset_class=crypto&status=active` → filters tradable FTXU pairs
- **Bars with current data**: Both `start` AND `end` parameters required (fix from 2026-06-24)
- **Decision logging**: JSONL at `logs/crypto_decision_log_YYYY-MM-DD.jsonl` + stop logs
- **Stop monitor**: Silent when clear, voice alert on violations via text_to_speech + Telegram sendVoice
- **Long-only**: Alpaca paper tier restriction enforced
- **No hardcoded symbols**: All pairs discovered at runtime

## Verification (2026-06-27)
- All 3 scripts syntax OK (py_compile)
- All 3 cron jobs enabled in cloudforge
- prefill_boot.md Section 8b added
- Ruflo autopilot goals set for continuous optimization

## Related References
- `momentum-scalping-strategy/references/parameter-alignment-audit-2026-06-26.md` — equity parameter audit
- `automated-trading-bot/references/trading-bot-parameter-alignment-2026-06-26.md` — bot parameter alignment