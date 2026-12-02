# Working Telegram Bots (Discovered 2026-06-29)

## Credential Format
- Token variable names vary: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_TOKEN_CLOUDFLARE_OWNED`
- Chat ID: `8219703246` (user @Germtime) — consistent across ALL profiles
- All tokens are stored in profile `.env` files under `C:\Users\germi\AppData\Local\hermes\profiles/<name>/.env`

## Verified Working Bots

| Token | Bot | Profile(s) | Status |
|-------|-----|------------|--------|
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @GermL_Bot | alpaca-crypto, moomoo | ✅ Verified Jun 29 |
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @Hermesquantumnexusbot | cloudforge | ✅ Verified Jun 29 |
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @Hermetrading_bot | hermes-trading | ✅ Verified Jun 29 |
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @jarvishermeshome_bot | jarvis | ✅ Verified Jun 29 |

## Expired / Dead Tokens

*(None currently — all previously dead tokens have been reconciled.)*

## Quick Test Command
```bash
# Inline the token directly (no ${VAR} — MSYS bug with colons)
curl -s "https://api.telegram.org/botTOKEN_HERE/getMe"
```