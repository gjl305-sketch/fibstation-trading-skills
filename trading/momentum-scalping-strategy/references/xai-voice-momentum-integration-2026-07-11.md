# xAI Voice Agent Integration with Momentum Scalping (2026-07-11)

## Overview
xAI Voice Agent deployed across all 4 Hermes profiles for market updates via voice delivery.

## Architecture
- **LLM**: xAI Chat Completions (grok-4.3) — NOT Realtime WebSocket (separate key required)
- **TTS**: Edge-TTS (Aria Neural) → FFmpeg OGG Opus (Telegram voice compatible)
- **Agent ID**: `agent_M3cMZQUvsmvs5nm8`
- **Phone**: `+16509552539` (SMS delivery via Twilio when configured)

## Profile Coverage
| Profile | Equity Schedule | Crypto Schedule |
|---------|-----------------|-----------------|
| `default` | `*/5 4-20 * * 1-5` | `*/15 * * * 6,0` |
| `hermes-trading` | `*/5 4-20 * * 1-5` | Covered by default |
| `moomoo` | `*/5 4-20 * * 1-5` | Covered by default |
| `tradier` | `*/5 4-20 * * 1-5` | Covered by default |

## Integration with Momentum Scalping
Voice agent pulls from same data sources:
1. **Ross Scanner** (`live-ross-scan.py`) — Gap ≥30%, RelVol ≥5x, Vol ≥100K, $0.50-$200
2. **Multi-Broker Stream** — Alpaca quotes/trades/bars, Tradier SSE, Moomoo L2
3. **Position Monitor** — Alpaca positions (paper + live), Moomoo SIM/Live, crypto
4. **FiboStation** (port 5000) — Dashboard data, trade stats, P&L

## Voice Optimization Rules (from system prompt)
- Numbers: "eighty-three fifty-eight" not "83.58"
- Percentages: "point one one percent" not "0.11%"
- Symbols: "C-R-N-X" not "crnx"
- Times: "five forty-seven AM Eastern" not "5:47 ET"
- Address as "Sir" always
- Max 3 sentences, under 15 seconds spoken

## System Prompt
See `scripts/XAI_VOICE_SYSTEM_PROMPT.md` — includes 4-profile architecture, Ross rules, current positions, trading hours, data sources.

## Test Result
```
[xAI] Response: Sir, extended hours at five thirty-eight PM Eastern. Portfolio eighty-nine point three K equity, two hundred thirty-five K buying power. Crypto SOL up one hundred ninety-five percent, AAVE up two hundred eleven percent. Ross scan armed for four AM.
[TTS] Saved: ...xai_market_20260711_173806.ogg
[SMS] To +16509552539: HERMES-VOICE: Market update...
```

## Cron Jobs
Config: `scripts/xai_cron_jobs.json` — ready for `cronjob action=create` in each profile

## Environment Required
```bash
XAI_API_KEY=REPLACE_WITH_XAI_API_KEY
XAI_AGENT_ID=agent_M3cMZQUvsmvs5nm8
PHONE_NUMBER=+16509552539
# Optional for real SMS:
TWILIO_ACCOUNT_SID=xxx
TWILIO_AUTH_TOKEN=xxx
TWILIO_FROM_NUMBER=xxx
```