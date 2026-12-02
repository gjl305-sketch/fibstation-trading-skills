# xAI Voice Agent Integration for Weekend Crypto Mode

## Overview
The xAI voice agent now covers **weekend crypto trading** on the `alpaca-crypto` profile, providing voice alerts for:
- Crypto momentum signals (score ≥50 from CoinGecko/Alpaca scanner)
- Stop protection warnings (positions -2% to -5% without stops)
- Hard stop violations (-8% with emergency sell)
- Weekend scanner status (even when no signals)

## Integration Points

### 1. Weekend Cron Schedule
```json
{
  "profile": "alpaca-crypto",
  "schedule": "*/15 * * * 6,0",  // Every 15 min Sat-Sun
  "script": "xai_simple_voice_agent.py",
  "workdir": "C:/Users/germi/AppData/Local/hermes/scripts"
}
```

### 2. Crypto-Specific System Prompt Additions
The `XAI_VOICE_SYSTEM_PROMPT.md` includes:
- **Crypto Positions**: SOLUSD (+195%), AAVEUSD (+211%) with entry prices
- **Crypto Stop Rules**: -8% hard stop (market sell), -5% warning
- **Crypto Scanners**: 15-min CoinGecko scan, 3-stage Alpaca filter
- **Weekend Rules**: Full sizing Sat-Sun, reduced Mon-Fri

### 3. Crypto Alert Templates

**Hot Signal (Score ≥50)**:
```
Weekend crypto at [TIME] ET. [SYMBOL] hot signal at plus [X] point [Y] percent one hour, score [Z]. Momentum play detected.
```

**Stop Protection Failure (-2% to -5%, no stops)**:
```
Crypto stop alert! [SYMBOL] at negative [X] point [Y] percent loss, approaching negative eight percent hard stop. No stop order currently active. Position unprotected.
```

**Hard Stop Violation (-8%+, emergency sell)**:
```
Crypto stop alert! [SYMBOL] at negative [X] point [Y] percent loss, exceeding negative eight percent hard stop. Emergency market sell order placed for [QTY] [SYMBOL]. Position closed. No stop order was active. Stop protection failure confirmed.
```

**Quiet Market (No signals, positions healthy)**:
```
Weekend crypto at [TIME] ET. No Ross-qualified gappers currently. [POSITION COUNT] positions monitored. All positions within thresholds.
```

## Data Sources for Crypto Voice Updates

### Primary (Cron Job - Every 15 min)
1. **CoinGecko Scanner** (`cron_crypto_scan.py`) — Top 250 coins, momentum score ≥50
2. **Alpaca 3-Stage Filter** (`crypto-trading-bot-scanner.py`) — Volume → Momentum → MACD
3. **Position Check** — REST API `GET /v2/positions` + stop order verification

### Voice Agent Integration
The `xai_simple_voice_agent.py` imports and calls:
```python
from cron_crypto_scan import scan_crypto_momentum
from crypto_stop_monitor import check_stop_protection

# In get_market_update():
crypto_signals = scan_crypto_momentum()
stop_warnings = check_stop_protection()
# Format into voice message → xAI chat → edge-tts → Telegram voice
```

## Weekend-Specific Logic

### Volume Dip Handling
**Problem**: Weekend volume drops → Stage 1 volume filter blocks all signals
**Fix**: Fallback to CoinGecko broad scanner (`cron_crypto_scan.py`) which uses lower thresholds (vol/mcap ratio)

### Moomoo Limitation
**Moomoo OpenD does NOT support crypto pairs**. All crypto data/trading via Alpaca only.

### 15-min Cycle Position Check
Even with **zero hot signals**, the voice agent checks positions in -2% to -5% range without stops:
```python
if -0.05 <= pl_pct <= -0.02 and sell_orders_count == 0:
    # GENERATE VOICE WARNING — position unprotected
```

## Deployment

### Alpaca-Crypto Profile Setup
```bash
# In alpaca-crypto profile .env
XAI_API_KEY=REPLACE_WITH_XAI_API_KEY
XAI_AGENT_ID=agent_M3cMZQUvsmvs5nm8
PHONE_NUMBER=+16509552539
TG_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
TG_CHAT_ID=8219703246
```

### Cron Job Creation
```bash
hermes cron create \
  --profile alpaca-crypto \
  --name "xai-voice-crypto-weekend" \
  --schedule "*/15 * * * 6,0" \
  --script "xai_simple_voice_agent.py" \
  --workdir "C:/Users/germi/AppData/Local/hermes/scripts" \
  --no-agent \
  --deliver origin
```

## Verification Commands

```bash
# Test crypto scan
python scripts/cron_crypto_scan.py

# Check stop protection
python scripts/verify_stop_protection.py

# Test voice agent (needs XAI_API_KEY)
XAI_API_KEY=xxx python scripts/xai_simple_voice_agent.py

# Check generated audio
ls -la audio_cache/xai_market_*.ogg
```

## Related References
- `references/session-2026-06-27-saturday-crypto-mode.md` — Saturday execution pattern
- `references/three-stage-crypto-scanner-logic.md` — Volume → Momentum → MACD filter
- `references/crypto-stop-thresholds.md` — -8% hard / -5% warning
- `references/quiet-market-stop-protection-failure.md` — Silent market ≠ safe positions
- `references/crypto-stop-monitor-fix-2026-06-23.md` — Market sell (not stop_limit) for crypto