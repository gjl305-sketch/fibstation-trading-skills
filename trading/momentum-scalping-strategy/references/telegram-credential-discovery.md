# Telegram Credential Discovery

## Problem
When sending Telegram messages from cron jobs, `send_telegram.py` fails with "Missing Telegram env vars" because `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are not set in the shell environment.

## Investigation (2026-06-12)

### What Was Tried
1. **`send_telegram.py`** — requires `TEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` env vars → Missing
2. **`_find_tg.py`** — checks `auth.json` and `config.yaml` for Telegram credentials
3. **`auth.json`** — contains `version`, `providers`, `active_provider`, `updated_at`, `credential_pool` — no Telegram keys
4. **`config.yaml`** — Telegram section exists but only lists `spotify` under it (lines 586-587)
5. **Shell env vars** — `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` both return False

### Where Telegram Credentials Live
The Telegram credentials are stored in the Hermes gateway, not in shell environment variables. When running as a cron job:
- The gateway has access to Telegram credentials
- Shell scripts do NOT inherit these credentials
- `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` enables auto-delivery

### Correct Pattern for Cron Jobs
**Do NOT** try to send Telegram messages manually from cron scripts. Instead:
1. Produce the text report as stdout
2. The cron system auto-delivers to Telegram via platform config
3. For voice alerts, use `text_to_speech` tool (gateway delivers natively)

### Manual Telegram Sending (When Needed)
If you MUST send manually (e.g., to a different chat):
```bash
# Check if credentials are available
echo $TELEGRAM_BOT_TOKEN  # → may be empty in cron context
echo $TELEGRAM_HOME_CHANNEL  # → chat ID (not TELEGRAM_CHAT_ID)

# Use curl with Telegram Bot API
curl -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
  -H "Content-Type: application/json" \
  -d '{"chat_id": "CHAT_ID", "text": "Alert message"}'
```

## Key Takeaway
The `_find_tg.py` script is useful for debugging but won't find credentials that are gateway-managed. For cron jobs, rely on auto-delivery, not manual Telegram API calls.
