# Working Telegram Bots (Verified 2026-07-22)

## Credential Format
- Token variable names vary: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_TOKEN_CLOUDFLARE_OWNED`
- Chat ID: `8219703246` (user @Germtime) — consistent across ALL profiles
- All tokens are stored in profile `.env` files under `C:\Users\germi\AppData\Local\hermes\profiles/<name>/.env`
- The main gateway token is in the root `.env` at `C:\Users\germi\AppData\Local\hermes\.env`

## Verified Working Bots (2026-07-22)

| Token | Bot | Profile | Status |
|-------|-----|---------|--------|
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @windowhermes_bot | default | ✅ Alive (getMe returns ok:true) |
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @Hermetrading_bot | hermes-trading | ✅ Alive (getMe returns ok:true) |

## Dead / Expired Tokens (verified 2026-07-22)

| Token | Bot | Profile | Status |
|-------|-----|---------|--------|
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @GermL_Bot | alpaca-crypto, moomoo | ❌ Dead (getMe returns ok:false) |
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @Hermesquantumnexusbot | cloudforge | ❌ Dead (getMe returns ok:false) |
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @jarvishermeshome_bot | jarvis | ❌ Dead (getMe returns ok:false) |

## Quick Test Command

```bash
# Inline the token directly (no ${VAR} — MSYS bug with colons)
curl -s --max-time 10 "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/getMe"
```

## Important Notes

- The `telegram-send` skill's "Known working bots (as of June 2026)" section listed 4 bots, but 3 of those 4 were dead by 2026-07-22. Only @Hermetrading_bot survived.
- @windowhermes_bot (the actual working default-profile bot) was NOT listed in the skill file at all — it lives in the root `.env` as `TELEGRAM_BOT_TOKEN`.
- Always verify tokens with `getMe` before use. Tokens expire without warning.

## Per-Profile Token Mapping (verified 2026-08-16)

| Profile | Bot | Bot Token Var | Config Key | .env Location |
|---------|-----|:-------------:|:----------:|---------------|
| default | @windowhermes_bot | `TELEGRAM_BOT_TOKEN` | `token:` in config.yaml | `profiles/default/.env` (root `.env` also reads) |
| hermes-trading | @Hermetrading_bot | `TELEGRAM_BOT_TOKEN` | `bot_token:` in config.yaml | `profiles/hermes-trading/.env` only |

**Critical:** Each profile MUST have `TELEGRAM_BOT_TOKEN` in its own `.env` AND the corresponding key (`token:` or `bot_token:`) in its `config.yaml`. A missing `.env` token causes `hermes send --profile <name>` to return "Telegram send failed: Not Found" (HTTP 404 on getMe).

**Diagnosis command:**
```bash
grep -A5 'telegram:' profiles/<name>/config.yaml
cat profiles/<name>/.env | grep TELEGRAM
hermes --profile <name> send --to telegram:8219703246 "test"
```
