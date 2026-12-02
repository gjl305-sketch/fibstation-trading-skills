# Session 2026-06-23 — Stop Protection Warning Pattern

## Trigger Conditions
- Multiple positions in -2% to -5% range
- ZERO stop orders active on any position
- Hot signal detected (score ≥50 but with caveat)

## Positions at Risk
| Symbol | Entry | Current | P&L | Stop Orders |
|--------|-------|---------|-----|-------------|
| AAVEUSD | $74.61 | $72.59 | -2.71% | NONE |
| XRPUSD | $1.14 | $1.10 | -3.52% | NONE |
| UNIUSD | $2.92 | $2.90 | -0.44% | NONE |

## Hot Signal Resolution
BEAT was flagged with score=50 but vol/mcap=0.039 (below 0.05 threshold). Per updated rules, hot signals require BOTH:
1. 1h change ≥3.0%
2. vol/mcap ratio ≥0.05
3. score ≥50

BEAT failed criterion #2. Should be reported as warm signal (30-49) or candidate, not hot.

## Alert Delivered
- Voice alert generated via text_to_speech
- Text report with stop protection warning sent to Telegram
- MEDIA file: `tts_20260623_132353.mp3`

## Key Learning
When ANY position in -2% range has NO stop orders, escalate to warning even if market conditions are weak. The -8% hard stop will be breached before recovery can occur.