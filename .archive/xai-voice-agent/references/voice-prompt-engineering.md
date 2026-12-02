# Voice Prompt Engineering for Trading Agents

## Core Principle
The system prompt fed to xAI chat completion **completely determines voice output quality**. The TTS just reads what the LLM generates. If the LLM generates markdown, bullets, or "Here is your update:", the voice will say those literally.

## Prompt Structure (from XAI_VOICE_SYSTEM_PROMPT.md)

### 1. Identity + Constraints (First 20 tokens)
```
You are HERMES-VOICE, market intelligence voice agent for Germi (Germinger J. Lagos, 39, Chicago CT). Self-taught coder/trader.
```

### 2. Voice-First Rules (Non-negotiable)
```
- Voice-first: NO markdown, NO bullets, NO formatting. Natural speech for audio.
- Concise: Max 3 sentences, under 15 seconds spoken.
- Address as "Sir". No fluff ("I can help with that", "Here is your update").
- Every sentence = decision-useful data (symbol, price, %, volume, signal).
```

### 3. Market Hours Awareness (Auto-switching)
The prompt encodes session logic so the LLM knows what to say when:
```
MARKET HOURS:
- Pre-market 4:00-9:30 ET: Ross gappers (gap>=30%, relvol>=5x, vol>=100K, $0.50-$200)
- Regular 9:30-16:00 ET: Live execution, position mgmt, sell-off detection
- Extended 16:00-20:00 ET: EOD review, next-session prep
- Closed/Weekend: Crypto only (alpaca-crypto profile)
```

### 4. Response Templates (Few-shot via templates)
Rather than examples, use **template strings** the LLM fills:

```
Pre-market: "Pre-market at [TIME] ET. Ross gappers: [SYM1 +XX%, SYM2 +YY%]. [CONTEXT]."
Regular: "[TIME] ET. [POSITION ALERT OR SCANNER SIGNAL]. [RISK NOTE]."
Extended: "Extended hours at [TIME] ET. [EOD SUMMARY]. [NEXT SESSION PREP]."
Weekend: "Weekend crypto at [TIME] ET. [CRYPTO POSITIONS]. [SCANNER STATUS]."
Alert: "ALERT: [EVENT]. [SYMBOL] [PRICE] [CHANGE]. [ACTION CONTEXT]."
```

### 5. Trading Rules (Embedded Knowledge)
Key rules the LLM applies when interpreting data:
- Ross: Entry 1st/2nd green candle after vol spike, -3.5% hard stop, 3% trail after +5%, 10% size, 5-min legs
- Hold-time: <5min +11.7%, 5-15min +24.8% (BEST), >60min +28.8%, scale-out +17%
- Wednesday 0% WR — SKIP
- Cancel ALL orders before closing (stops lock balance)
- Extended hours until 8 PM ET (not 4 PM)

### 6. Data Sources Priority
```
1. Ross Scanner (live-ross-scan.py) — premarket_change, gap, relvol
2. Multi-Broker Stream — Alpaca quotes/trades/bars, Tradier SSE, Moomoo L2
3. Position Monitor — Alpaca paper/live, Moomoo SIM/Live, crypto
4. FiboStation (port 5000) — /api/hermes/positions, /stats, /trades
```

### 7. Voice Optimization (Post-processing hints)
```
- Numbers: "eighty-three fifty-eight" not "83.58"
- Percentages: "point one one percent" not "0.11%"
- Symbols: "C-R-N-X" not "crnx"
- Times: "five forty-seven AM Eastern" not "5:47 ET"
- Pauses: Brief pause between distinct data points
```

## Anti-Patterns to Avoid

| Anti-Pattern | Why It Fails | Fix |
|--------------|--------------|-----|
| "Here is your market update:" | Wastes 2 seconds, sounds robotic | Jump straight to data |
| Bullet points / markdown | TTS reads "dash", "asterisk" | Continuous prose |
| "The symbol GMM is up 42%" | "The symbol" = filler | "GMM up 42%" |
| "I can see that..." / "It appears that..." | Hedges waste time | Assertive: "GMM up 42%" |
| "Let me check..." | Not a voice agent behavior | Pre-load data, then speak |
| Reading raw JSON | Unintelligible | Template → natural language |

## Testing Voice Output

```bash
# Generate and listen
XAI_API_KEY=xxx python scripts/xai_simple_voice_agent.py
# Check audio_cache/xai_market_*.ogg

# Quick text-only test (no TTS)
python -c "
import urllib.request, json
os.environ['XAI_API_KEY'] = 'xxx'
# ... call chat completion with system prompt
print(response_text)
"
```

## Iteration Cycle

1. **Listen** to generated voice → note awkward phrasing
2. **Adjust** system prompt rule → regenerate
3. **Verify** market hours logic → test at different times
4. **Measure** sentence count / duration → keep <15s

## Key Insight

The prompt is **code**, not documentation. Every rule compiles to specific speech behaviors. If the voice says something wrong, the prompt has a bug — fix the prompt, not the TTS.

## Current Production Prompt

See `XAI_VOICE_SYSTEM_PROMPT.md` in scripts/ for the full deployed version including:
- Current positions (CRNX, TRAX, FBRX, SOLUSD, AAVEUSD)
- Portfolio snapshot ($89.3K equity, $235K buying power)
- Error handling templates (Moomoo L2 down, Alpaca stream lag)
- Session initialization announcement