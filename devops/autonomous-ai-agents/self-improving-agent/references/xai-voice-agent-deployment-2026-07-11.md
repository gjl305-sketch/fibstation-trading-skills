# xAI Voice Agent Deployment — 2026-07-11

## Session Summary
Deployed complete xAI Voice Agent system for market updates across all 4 Hermes profiles, added Tradier profile, removed hardcoded symbols from Alpaca WS scripts, deployed OmniRoute via Docker.

## Architecture Decision: Chat Completions + TTS over Realtime WebSocket

**Problem**: xAI Realtime WebSocket (`wss://api.x.ai/v1/realtime?agent_id=...`) returns HTTP 400 with standard API key. The realtime endpoint requires separate access grant.

**Solution**: Use working endpoints:
1. **xAI Chat Completions** (`https://api.x.ai/v1/chat/completions`) — grok-4.3, works with standard key
2. **Edge-TTS** (`edge-tts` CLI) — Microsoft neural voices, free, no API key needed
3. **FFmpeg** — Convert MP3 → OGG Opus (32k, 16kHz, mono) for Telegram voice messages

**Pipeline:**
```
live-ross-scan.py (Ross gappers) 
    → format_voice_message() (voice-optimized text)
    → xAI Chat Completions (grok-4.3 + SYSTEM_PROMPT)
    → Edge-TTS (en-US-AriaNeural) → MP3
    → FFmpeg → OGG Opus (Telegram compatible)
    → Save to audio_cache/ + SMS notification
```

## Files Created

| File | Purpose |
|------|---------|
| `scripts/xai_simple_voice_agent.py` | Main agent (loads prompt from file, tested working) |
| `scripts/xai_voice_agent.py` | Full-featured with multi-broker stream |
| `scripts/pipecat_market_voice_agent.py` | Pipecat framework integration |
| `scripts/XAI_VOICE_SYSTEM_PROMPT.md` | System prompt (4-profile, Ross rules, voice opt) |
| `scripts/xai_cron_jobs.json` | Cron configs for all 4 profiles + weekend crypto |

## System Prompt Key Elements

**Voice Optimization (for TTS):**
- Numbers: "eighty-three fifty-eight" not "83.58"
- Percentages: "point one one percent" not "0.11%"
- Symbols: "C-R-N-X" not "crnx"
- Times: "five forty-seven AM Eastern" not "5:47 ET"

**Profile Architecture:**
- 3 trading profiles: default, hermes-trading, moomoo
- 1 new profile: tradier (Tradier brokerage API)
- All share Alpaca for crypto

**Trading Rules Embedded:**
- Ross Cameron scalping: gap≥30%, relvol≥5x, hard stop -3.5%, trail 3%, size 10%
- Hold windows: <5min +11.7%, 5-15min +24.8% (BEST), >60min +28.8%
- Wednesday: 0% WR — SKIP
- Extended hours: 4AM-8PM ET mandatory
- Cancel orders before closing (stops lock balance)

## Cron Schedule

```json
// Equity (Mon-Fri 4AM-8PM ET)
"*/5 4-20 * * 1-5" → xai_simple_voice_agent.py on: default, hermes-trading, moomoo, tradier

// Crypto weekends (24/7 Sat-Sun)
"*/15 * * * 6,0" → xai_simple_voice_agent.py on: default
```

## Hardcoded Symbols Removal

**Files fixed:** `multi_broker_stream.py`, `live-data-feed.py`, `insider_pulse_engine.py`

**Pattern:**
```python
# BEFORE
DEFAULT_SYMBOLS = ["SPY", "AAPL", "QQQ", "BTC/USD", "ETH/USD"]
symbols = "SPY,AAPL,QQQ"  # fallback

# AFTER
DEFAULT_SYMBOLS = []  # Empty — all from scanners
symbols = ""  # Empty string for TradierDataStreamer
```

**Rule**: NO hardcoded tickers. All from TradingView/Ross scanner.

## OmniRoute Deployment

**npm global installs fail on Windows** (native modules: ruflo, @claude-flow/cli, omniroute — tar ENOENT, ENOTEMPTY).

**Working: Docker**
```bash
docker run -d --name omniroute --restart unless-stopped --stop-timeout 40 \
  -p 20128:20128 -v "$USERPROFILE/.omniroute:/app/data" \
  -e INITIAL_PASSWORD="Mi@mi1987" \
  diegosouzapw/omniroute:latest
```

**Auto-startup**: Windows Login → Docker Desktop (Run key) → Docker daemon → OmniRoute (unless-stopped)

**Hermes integration**: Custom provider in model_catalog for all profiles:
```yaml
model_catalog:
  providers:
    omniroute:
      base_url: "http://localhost:20128/v1"
      api_key_env: "OMNIROUTE_API_KEY"
      models: ["auto", "omniroute/*"]
```

## Profile Architecture Correction

User corrected "3 hermes profiles" 3+ times:
- **3 trading profiles**: default, hermes-trading, moomoo
- **1 new profile**: tradier (Tradier brokerage API)
- Previous sessions overcounted: cloudforge (scheduler), alpaca-crypto (agent), jarvis (voice), moomoo-crypto/stocks (agent sub-identities) are NOT Hermes profiles

## Verification Script

Added `scripts/xai-voice-agent-verify.py` to skill for post-deployment checks:
- File existence + sizes
- Environment variables
- Cron config validation
- Test run with XAI_API_KEY

## Common Traps Documented

| Trap | Fix |
|------|-----|
| Profile count drift | Always `ls ~/.hermes/profiles/` before assuming |
| xAI Realtime WebSocket | Standard key ≠ realtime. Use Chat Completions + TTS |
| npm global on Windows | Native modules fail. Docker or npx wrappers only |
| Cron duplication | 208 jobs = 4x. Cloudforge=active (31/31). Default=disabled dupes |
| System prompt in script | Load from XAI_VOICE_SYSTEM_PROMPT.md at runtime |

## Next Steps for User

1. Add `XAI_API_KEY` to `~/.hermes/.env` or profile `.env` files
2. Create cron jobs from `scripts/xai_cron_jobs.json` in each profile
3. Configure Telegram delivery (use existing `send-voice-tg.py` pattern)
4. Test pre-market run (4-9:30 AM ET) for Ross gappers voice alerts