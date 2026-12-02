---
name: xai-voice-market-agent
description: xAI Realtime Voice Agent for market updates across all trading profiles. Integrates xAI Realtime WebSocket API, pipecat-ai framework, and Hugging Face speech-to-speech for voice delivery of Ross gappers, position alerts, and scanner results.
tags: [trading, voice, xai, pipecat, speech-to-speech, realtime, cron]
related_skills: [automated-trading-bot, momentum-scalping-strategy, crypto-trading-bot, cron-scripting-patterns]
---

# xAI Voice Agent for Market Updates

Cron-based voice agent that connects to xAI Realtime API (wss://api.x.ai/v1/realtime) to deliver market updates via voice across all Hermes trading profiles.

## System Architecture

### Components
1. **xAI Realtime WebSocket Client** - Connects to xAI Realtime API with agent_id
2. **Market Data Collector** - Runs live-ross-scan.py, multi-broker stream for positions
3. **Voice Synthesis** - xAI Realtime API handles STT → LLM → TTS pipeline
4. **Profile Integration** - Runs as no_agent cron job on all 5 trading profiles

### Trading Profiles & Schedules
| Profile | Schedule | Frequency | Use Case |
|---------|----------|-----------|----------|
| `default` | `*/5 4-20 * * 1-5` | Every 5 min | General market updates |
| `hermes-trading` | `*/5 4-20 * * 1-5` | Every 5 min | Alpaca bot updates |
| `moomoo` | `*/5 4-20 * * 1-5` | Every 5 min | Moomoo L2 + execution |
| `cloudforge` | `*/5 4-20 * * 1-5` | Every 5 min | Scheduler profile |
| `alpaca-crypto` | `*/15 * * * 6,0` | Every 15 min | Weekend crypto (24/7) |

## Configuration

### Environment Variables (per profile .env or main .env)
```bash
XAI_API_KEY=your_xai_api_key          # Required for xAI Realtime API
XAI_AGENT_ID=agent_Z61ZInyPZKnPXHb1   # Your xAI agent ID
```

### Scripts Created
- `scripts/xai_simple_voice_agent.py` - Lightweight standalone agent (tested working)
- `scripts/xai_voice_market_update.py` - Full cron-integrated version
- `scripts/pipecat_market_voice_agent.py` - Pipecat-ai framework integration
- `scripts/xai_cron_jobs.json` - Cron job configs for all profiles

## Usage

### Manual Test
```bash
# Set API key
export XAI_API_KEY=your_key
export XAI_AGENT_ID=agent_Z61ZInyPZKnPXHb1

# Run simple agent
python scripts/xai_simple_voice_agent.py
```

### Cron Deployment
```bash
# From xai_cron_jobs.json - create cron jobs in each profile
hermes cron create --profile default --name "xai-voice-market-update" --schedule "*/5 4-20 * * 1-5" --script "xai_simple_voice_agent.py" --workdir "C:/Users/germi/AppData/Local/hermes/scripts" --no-agent --deliver origin
# Repeat for hermes-trading, moomoo, cloudforge, alpaca-crypto
```

## Market Data Sources
1. **Ross Scanner** (`live-ross-scan.py`) - Pre-market gappers: gap≥30%, relvol≥5x, vol≥100K, price $0.50-$200
2. **Multi-Broker Stream** (`multi_broker_stream.py`) - Alpaca DataStream + Tradier SSE + Moomoo OpenD
3. **Position Monitor** - Alpaca REST for open positions across paper/live accounts

## Voice Message Format
```
"Market update. [session] session at [time]. Ross gappers: [SYM1], [SYM2]. [Position alerts if any]."
```

## Dependencies
- `websockets` (15.0.1+) - WebSocket client
- `pipecat-ai[all]` (1.5.0+) - Voice pipeline framework
- `speech-to-speech` (0.2.10+) - Hugging Face STT/TTS
- `transformers`, `torch`, `torchaudio` - ML backends

## Pitfalls & Fixes Applied

| Issue | Fix |
|-------|-----|
| Hardcoded symbols in `multi_broker_stream.py` | Replaced `"SPY,AAPL,QQQ"` fallback with empty string (dynamic only) |
| Hardcoded symbols in `live-data-feed.py` | `DEFAULT_SYMBOLS = []` + scanner-driven only |
| Hardcoded symbols in `insider_pulse_engine.py` | Replaced 12-symbol list with `get_dynamic_universe()` |
| News filter equity-only assumption | Removed `"/" not in s` filter |
| xAI API auth | Uses `Authorization: Bearer ${XAI_API_KEY}` header |
| Windows WebSocket SSL | Uses `ssl.create_default_context()` |

## Verification
```bash
# Test market data collection
python scripts/live-ross-scan.py

# Test xAI connection (with valid key)
python scripts/xai_simple_voice_agent.py

# Verify cron configs
cat scripts/xai_cron_jobs.json
```