---
name: premarket-alert-voice-delivery
description: Premarket alert scanner with Telegram text+voice delivery — runs Ross Cameron momentum scan every 5min 4-9AM ET, generates formatted alerts with entry plans, delivers via hermes send with edge-tts Aria Neural voice attachment, syncs memory per boot protocol
tags: [trading, premarket, alert, telegram, voice, tts, cron, ross-cameron, momentum]
related_skills: [automated-trading-bot, momentum-scalping-strategy, cron-scripting-patterns, self-improving-agent]
---

# Premarket Alert Scanner & Telegram Voice Delivery

## Cron Job: `premarket-momentum-alerts`

- **Schedule**: `*/5 4-9 * * 1-5` (every 5 min, 4-9 AM ET, Mon-Fri)
- **Script**: `premarket-alert.py` — runs TradingView scanner for Ross Cameron criteria:
  - Gap >= 30%
  - Relative volume >= 5x
  - Dollar volume >= $500K
  - Hard stop: -3.5%
  - Trail stop: +3%
  - Position size: 10%
  - 5-minute legs
  - L2 confirmation via Moomoo OpenD → Alpaca execution
- **Output**: Formatted alert with entry plan (entry, stop, T1/T2/T3 targets) per setup

## Telegram Delivery (Text + Voice)

**Correct `hermes send` Syntax** (verified 2026-07-13):

```bash
# For single-line message + media (piped via stdin)
echo "MESSAGE_TEXT MEDIA:/path/to/voice.mp3" | hermes send --to telegram "@Hermetrading_bot"

# For multi-line formatted message (from file)
cat alert_file.txt | hermes send --to telegram "@Hermetrading_bot"

# For media-only
echo "MEDIA:/path/to/voice.mp3" | hermes send --to telegram "@Hermetrading_bot"
```

**Key Fix**: `hermes send` does NOT accept message text as positional arguments after flags. It reads from stdin when `--file` is not provided. The MEDIA: prefix works when piped via stdin.

**Voice generation**: `text_to_speech` tool with edge-tts Aria Neural
  - Concise script: "Alert! Found [N] quality setups. [Symbol] at [price], [float] float, [vol] volume. Entry [price], stop [stop], target [target]. Be fast, be decisive."
**Delivery**: Piped `hermes send` call with MEDIA attachment delivers both text and voice to @Hermetrading_bot (chat_id: 8219703246)
**Reliability**: Verified working — piped `hermes send` handles both text and voice attachment in one call

## Pitfall: `hermes send` Argument Parsing

The command treats everything after `--to telegram` as flags/options, not positional message text. **Always pipe message via stdin** (echo/cat) rather than passing as positional args.

## Memory Sync Protocol (Post-Cron)

Per boot protocol (prefill_boot.md §14), after every cron execution update:
1. `shared-notes.md` — cross-agent session log with timestamp
2. `agents/<self>/personal.md` — own identity + session summary
3. `memories/MEMORY.md` — universal personal memory (injected into system prompt)
4. `context-notes.md` — local bootstrap contract state
All entries include timestamp (YYYY-MM-DD HH:MM CT)

## Ross Cameron Entry Plan Template

Per setup, alert includes:
- **Entry**: Current price (calculated shares for 10% portfolio)
- **Stop**: -3.5% from entry (hard stop, NEVER widen)
- **T1**: +8% — sell 50%
- **T2**: +10% — trail stop at +3%
- **T3**: +15% — exit remainder

## Verified Working Components (2026-07-13)

- Cron job `premarket-momentum-alerts` fires correctly every 5 min
- `premarket-alert.py` outputs formatted markdown with all setups
- `text_to_speech` generates edge-tts Aria Neural MP3
- `hermes send --to telegram "text MEDIA:path"` delivers both
- Memory files updated per boot protocol
- Infrastructure: Dashboard v3 (8767), Moomoo OpenD (11111), Alpaca MCP, Chrome DevTools MCP, Ruflo MCP, CopilotKit MCP, Time MCP all healthy