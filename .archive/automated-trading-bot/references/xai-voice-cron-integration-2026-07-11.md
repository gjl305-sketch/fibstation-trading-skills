# xAI Voice Agent Cron Integration (2026-07-11)

## Cron Jobs for xAI Voice Market Updates

All 4 Hermes profiles now have xAI voice agent cron jobs for market updates every 5 minutes during market hours (4AM-8PM ET Mon-Fri) and every 15 minutes on weekends for crypto.

## Cron Configurations

### Equity Market Hours (Mon-Fri 4AM-8PM ET)
```
*/5 4-20 * * 1-5
```
Runs on all 4 profiles:
- `default` → `xai-voice-market-update-default`
- `hermes-trading` → `xai-voice-market-update-hermes-trading`
- `moomoo` → `xai-voice-market-update-moomoo`
- `tradier` → `xai-voice-market-update-tradier`

### Weekend Crypto (Sat-Sun 24/7)
```
*/15 * * * 6,0
```
Runs on `default` profile only (covers all profiles since they share Alpaca crypto)

## Script
All cron jobs use: `scripts/xai_simple_voice_agent.py`

## Environment Variables Required
```bash
XAI_API_KEY=REPLACE_WITH_XAI_API_KEY
XAI_AGENT_ID=agent_M3cMZQUvsmvs5nm8
PHONE_NUMBER=+16509552539
```

## Delivery
- **Primary**: Telegram voice (OGG Opus via Edge-TTS + FFmpeg)
- **Secondary**: SMS via Twilio (when configured)
- **Audio cache**: `scripts/audio_cache/xai_market_YYYYMMDD_HHMMSS.ogg`

## Integration with Momentum Scalping
Voice agent reads from:
1. Ross Scanner (`live-ross-scan.py`) — top Ross-qualified gappers
2. Multi-broker stream — live positions across Alpaca/Tradier/Moomoo
3. FiboStation API — portfolio snapshot, P&L, trade stats
4. System prompt — Ross Cameron rules, current positions, trading hours

## System Prompt
See `scripts/XAI_VOICE_SYSTEM_PROMPT.md` — includes 4-profile architecture, Ross rules, current positions, trading hours, data sources, voice optimization.

## Test Result (2026-07-11)
```
[xAI] Response: Sir, extended hours at five thirty-eight PM Eastern. Portfolio eighty-nine point three K equity, two hundred thirty-five K buying power. Crypto SOL up one hundred ninety-five percent, AAVE up two hundred eleven percent. Ross scan armed for four AM.
[TTS] Saved: ...xai_market_20260711_173806.ogg
[SMS] To +16509552539: HERMES-VOICE: Market update...
```

## Deployment
1. Copy `scripts/xai_cron_jobs.json` configs
2. Create cron jobs in each profile via `cronjob action=create`
3. Restart Hermes gateway in each profile to pick up new jobs
4. Verify with `cronjob action=list` and check `last_status=ok`