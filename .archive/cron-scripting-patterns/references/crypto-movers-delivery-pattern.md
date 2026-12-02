# Crypto Movers Scanner Delivery Pattern

Session: 2026-06-14  
Profile: default (Hermes desktop GUI, Windows)

## Goal

Run `crypto-movers-scanner.py` from a cron job and deliver results so that:

- **If hot signals found:** send text report AND a concise voice summary to Telegram.
- **If no hot signals:** send text report only.

## Scanner output

The script writes `crypto-movers-result.json` with fields:

```json
{
  "hot_signals": [...],
  "all_movers": [...],
  "total_scanned": 50,
  "has_hot": true,
  "report": "text report"
}
```

Hot signal threshold: `abs(1h change) >= 2.5%` AND `vol/mcap >= 0.05`.

## Voice script template

When `has_hot` is true, read the top hot signal(s) into this shape:

```
Crypto movers alert! [SYMBOL] moving [X]%, volume [Y]. [SYMBOL2] moving [X2]%, volume [Y2]. Momentum detected.
```

Concise is important — voice must be under a few seconds.

## Telegram credential locations verified

Env vars `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are **not exported** in this cron environment. Read the `.env` file to get credentials.

| What                | Env var name in `.env`        | Value type        |
|---------------------|-------------------------------|-------------------|
| Bot token           | `TELEGRAM_BOT_TOKEN`          | token string      |
| Destination chat ID | `TELEGRAM_HOME_CHANNEL`       | numeric chat ID   |

Paths to check per profile:

- **Default profile:** `C:\Users\germi\AppData\Local\hermes\.env`
- **Trading profile:** `C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\.env`

Check quickly:

```bash
grep -i "TELEGRAM" /c/Users/germi/AppData/Local/hermes/.env
grep -i "TELEGRAM" /c/Users/germi/AppData/Local/hermes/profiles/hermes-trading/.env
```

## Delivery strategy

1. Run the scanner.
2. If `has_hot`:
   - Generate voice via `text_to_speech`.
   - Send voice to Telegram with Bot API `sendVoice` (multipart/form-data).
   - Print the text report to stdout — let cron auto-delivery send it to Telegram.
3. If not `has_hot`:
   - Print the text report only.

**Do not manually call `sendMessage` for the same text** when cron auto-delivery is active; it duplicates the message.

## Example cron job config

```yaml
name: crypto-movers-scanner
schedule: "*/15 * * * *"
no_agent: true
deliver: telegram
workdir: "C:\\Users\\germi\\AppData\\Local\\hermes\\scripts"
script: crypto-movers-scanner.py
prompt: >
  Run the crypto movers scanner.
  If hot signals are found, also generate a concise voice alert and send it
  to Telegram using the bot token and TELEGRAM_HOME_CHANNEL from the default
  profile .env file.
```

## Session transcript

On 2026-06-14 at 22:04 UTC, the scanner returned 2 hot signals:

- **WLD** +4.5% 1h, +13.9% 24h, $0.5788, Vol $0.7B, ratio 0.36
- **ZEC** +3.3% 1h, +14.5% 24h, $485.00, Vol $0.5B, ratio 0.06

Voice generated: `C:\Users\germi\AppData\Local\hermes\audio_cache\tts_20260614_220408.mp3`

Telegram delivery was blocked at runtime because env vars were missing; credentials were later located in `.env` files.
