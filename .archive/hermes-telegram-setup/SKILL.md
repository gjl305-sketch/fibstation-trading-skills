---
name: hermes-telegram-setup
description: Connect Hermes Agent to Telegram — bot token configuration, gateway startup, channel discovery, and delivery verification. Covers both interactive and cron delivery patterns, bot token testing, and the MSYS path/colon pitfalls that break curl.
tags: [telegram, gateway, setup, delivery, cron, bot-token, msys-pitfall]
related_skills: [telegram-send, premarket-momentum-alerts, cron-scripting-patterns]
---

# Hermes Telegram Setup

## When to Use
- User says "connect telegram" or "set up telegram"
- `hermes send --list telegram` returns "No messaging platforms configured"
- Gateway is running but Telegram isn't delivering
- Bot token needs verification or rotation

## Prerequisites
- Hermes gateway running (`hermes gateway status`)
- Telegram bot token from @BotFather
- Your Telegram user ID (chat_id)

## Quick Setup (3 Steps)

### 1. Configure the bot token
```bash
cd /c/Users/germi/AppData/Local/hermes/hermes-agent
python hermes config set telegram.enabled true
python hermes config set telegram.token "YOUR_BOT_TOKEN_HERE"
```

### 2. Start/restart the gateway
```bash
python hermes gateway start
sleep 15  # wait for channel discovery
```

### 3. Verify
```bash
python hermes send --list telegram  # should show channels
python hermes send --to telegram:8219703246 "✅ Telegram connected!"
```

## Bot Token Verification

### Test a token (inline, NOT via ${VAR})
```bash
# ✅ CORRECT — inline the token (MSYS breaks ${VAR} with colons)
curl -s --max-time 10 "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/getMe"

# ❌ WRONG — ${VAR} expansion breaks on MSYS with colon-containing tokens
curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getMe"
```

### Known working bots (verified 2026-07-22)
| Token | Bot | Profile | Status |
|-------|-----|---------|--------|
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @windowhermes_bot | default | ✅ Alive |
| `REPLACE_WITH_TELEGRAM_BOT_TOKEN` | @Hermetrading_bot | hermes-trading | ✅ Alive |

### Dead tokens (verified 2026-07-22)
- `REPLACE_WITH_TELEGRAM_BOT_TOKEN` → @GermL_Bot (expired)
- `REPLACE_WITH_TELEGRAM_BOT_TOKEN` → @Hermesquantumnexusbot (expired)
- `REPLACE_WITH_TELEGRAM_BOT_TOKEN` → @jarvishermeshome_bot (expired)

**Chat ID:** `8219703246` (user @Germtime) — shared across all bots.

## Cron Delivery

### Text (try this first)
```bash
# Works in cron with explicit chat_id (verified 2026-07-22)
python hermes send --to telegram:8219703246 "Your alert text here"
```

### Voice (MEDIA syntax)
```bash
# Works interactively; may timeout in detached cron
python hermes send --to telegram:8219703246 "MEDIA:/c/Users/germi/audio_cache/alert.mp3 Caption text"
```

### Fallback: Python urllib (cron-safe, no gateway dependency)
When `hermes send` times out in cron, use direct Bot API via Python `urllib.request`. See `references/python-urllib-telegram-pattern.md` for the full template. Key points:
- Write the script to a temp `.py` file via `write_file`, execute with `terminal()`, then clean up
- Use `ssl.create_default_context()` with `check_hostname=False` to avoid SSL issues
- For sendAudio (MP3), use multipart/form-data with a manual boundary string
- Inline the bot token in the URL (no `${VAR}` — MSYS colon bug)

### Cron delivery priority
1. `hermes send --to telegram:CHAT_ID "message"` — try first (fast when gateway is healthy)
2. Python urllib direct Bot API — fallback when `hermes send` times out
3. Auto-delivery (if `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` is set) — text-only

## Common Issues

### "No messaging platforms configured"
- Telegram is disabled in config.yaml → run `hermes config set telegram.enabled true`
- Gateway not running → run `hermes gateway start`
- Bot token not set → run `hermes config set telegram.token "TOKEN"`

### `hermes send` times out in cron
- Gateway holds a lock on `agent.log`, causing `PermissionError` cascades
- Fix: use explicit chat_id (`--to telegram:8219703246`) instead of `--to telegram`
- If still timing out: fall back to direct Bot API via Python urllib

### Channel directory empty
- Wait 15-30 seconds after gateway start for channel discovery to complete
- Check gateway logs: `tail -50 logs/gateway-stdio.log | grep -i telegram`
- If Telegram can't connect, check network/firewall (Telegram API may be blocked)
- **Gateway must be running for channel discovery**: `python hermes gateway status` — if it says "No gateway process detected", run `python hermes gateway start` and wait 15s
- **Gateway PID tracking is unreliable**: `hermes gateway status` may report a stale PID. Verify with `tasklist | grep pythonw` — the actual gateway process is the one with `hermes-agent` in its command line
- **Gateway startup via background process**: When launching via `terminal(background=true)`, the gateway spawns as a detached process. The background tool's PID may differ from the actual gateway PID. Always verify with `hermes gateway status` after startup

### Default profile token not visible to Fib Station bridge
The Fib Station dashboard (`http://127.0.0.1:5000/api/hermes/telegram-status`) shows the default profile's Telegram as `ok: false` with "HTTP Error 404" even though the token works via `hermes send`. This happens because the bridge's `_profile_telegram_token()` only reads the profile `.env` (`profiles/default/.env`), but the default profile's `TELEGRAM_BOT_TOKEN` lives in the root `.env` (`AppData/Local/hermes/.env`). The token works fine for direct `hermes send` delivery — this is a cosmetic issue in the dashboard status display only. To fix: add `TELEGRAM_BOT_TOKEN=...` to `profiles/default/.env`.

### "Not Found" (HTTP 404) when `hermes send --profile <profile>` fails but default profile works
**Symptom:** `hermes send --profile hermes-trading --to telegram:8219703246 "msg"` returns "Telegram send failed: Not Found" while the default profile sends fine.

**Root cause:** The profile has no `bot_token` in its `config.yaml` and no `TELEGRAM_BOT_TOKEN` in its profile `.env`. Without a token, the Telegram client can't resolve the bot → 404 on getMe.

**Resolution pattern (2026-08-16 fix):**

1. **Diagnose missing credentials per profile:**
   ```bash
   # Check config.yaml for bot_token
   grep -A5 'telegram:' profiles/<profile>/config.yaml
   
   # Check .env for token
   cat profiles/<profile>/.env | grep TELEGRAM
   
   # Test send
   hermes --profile <profile> send --to telegram:8219703246 "test"
   ```

2. **Add token to BOTH locations** — Hermes reads `config.yaml` first, then falls back to `.env`:
   ```bash
   # 1. Add bot_token to config.yaml telegram section:
   #    bot_token: REPLACE_WITH_TELEGRAM_BOT_TOKEN
   
   # 2. Add to profile .env (appended, not replacing existing vars):
   #    TELEGRAM_BOT_TOKEN=REPLACE_WITH_TELEGRAM_BOT_TOKEN
   #    TELEGRAM_ALLOWED_USERS=8219703246
   #    TELEGRAM_HOME_CHANNEL=8219703246
   ```

3. **Key name difference per profile:**
   - **Default profile** `config.yaml`: uses `token:` (e.g. `token: 7989152475:***`)
   - **hermes-trading profile** `config.yaml`: uses `bot_token:` (e.g. `bot_token: 8682442031:***`)
   
   Both work for `hermes send`, but the key name must match what the profile's config schema expects. When in doubt, use `bot_token` — it's the more widely supported key name.

4. **Verify:** `hermes --profile <profile> send --to telegram:8219703246 "✅ working"` → "sent"

### `bot_token`/`token` is a literal placeholder, not a real token
**Symptom:** `hermes config get telegram` shows `bot_token: TELEGR...AULT` — the
stored value is the literal string `TELEGRAM_BOT_DEFAULT`, not a token. The gateway
can't resolve the bot, so `hermes send` fails even though `.env` holds a valid
`TELEGRAM_BOT_TOKEN`.

**Root cause:** an earlier `hermes config set telegram.token "TELEGRAM_BOT_DEFAULT"`
wrote a placeholder *name* (meant as env-var indirection) as the actual token. A
real token is a numeric id + colon + secret (`7989152475:...`); any value that
*starts with* `TELEGRAM_BOT` is a placeholder, never a usable token.

**Diagnosis:** the redacted display is the giveaway — first 6 chars `TELEGR`, last 4
`AULT` ⇒ `TELEGRAM_BOT_DEFAULT`. A real token would redact as `798915...` (numeric
prefix). Don't trust the `.env` comment (`# TELEGRAM_BOT_TOKEN=`) either — grep the
*uncommented* `TELEGRAM_BOT_TOKEN=` line for the live value.

**Fix:** set the real token from `.env` (inline it — MSYS breaks `${VAR}` with the
colon) and restart the gateway:
```bash
hermes config set telegram.bot_token "REPLACE_WITH_TELEGRAM_BOT_TOKEN"
hermes gateway restart
curl -s "https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/getMe"  # {"ok":true,...}
hermes send --to telegram:8219703246 "test"   # → sent
```

### `sendAudio` title must be ASCII-only
Non-ASCII characters in the `title` field (em-dash `—`, emoji, accented letters) cause `400: audio title must be encoded in UTF-8`. Use plain ASCII only.

### Gateway died / Telegram silently not syncing (exit code -1073741510)
Symptom: user asks to sync session outputs/chats to Telegram but nothing arrives, and `hermes gateway status` shows a scheduled task whose `Last Run Result` is **-1073741510**.

`-1073741510 == 0xC000013A == STATUS_CONTROL_C_EXIT` — the previous gateway process was **terminated** (Ctrl+C or killed), it did not exit cleanly. The scheduled task registered status but no live gateway process exists (`tasklist` shows no hermes/python gateway, `hermes gateway status` returns "No gateway process detected").

Fix — launch a fresh gateway as a background process:
```bash
# from hermes-agent dir (or with hermes on PATH)
export PATH="$(cygpath -u "$APPDATA")/npm:$PATH"
hermes gateway run   # run in background; it blocks (Press Ctrl+C to stop)
```
Verify in `logs/gateway.log` for `✓ telegram connected` and `Channel directory built: N target(s)`, then confirm end-to-end delivery:
```bash
hermes send --to telegram:8219703246 "gateway online"
# → "sent"
```

Notes:
- **Do not assume the scheduled task means the gateway is running.** The task registers/relaunches at logon, but if the last run was killed it can sit in "Ready" state with zero live processes.
- **Watch for duplicate gateways.** If you start one yourself and an older one (or the scheduled task) is also alive, polling-mode Telegram allows only one — kill the stale one before starting fresh.
- **Telegram connect is slow on this network** (fallback IP discovery via DNS-over-HTTPS). "Connecting to Telegram (attempt 1/8)..." can take 10–45s. Wait for `✓ telegram connected`, don't assume failure from the first "attempt" line.

### Secret redaction guardrail BEFORE syncing chat to Telegram
When the gateway's log prints `Secret redaction: DISABLED (HERMES_REDACT_SECRETS=false)`, API keys/tokens WILL appear verbatim in chat output, session JSONs, and logs — i.e. they would be delivered to Telegram if session outputs are being mirrored.

Check + enable before syncing anything sensitive to a messenger:
```bash
hermes config get security.redact_secrets       # if false:
hermes config set security.redact_secrets true  #   enable
```
Confirmed in `logs/gateway.log` as:
`Secret redaction: ENABLED (tool output, logs, and chat responses are scrubbed before delivery)`

Note: `security.redact_secrets` is snapshotted at process import time — a running gateway does NOT pick up a config change until restarted. The canonical gateway warning reads `HERMES_REDACT_SECRETS=false`; this env var is read at import, so set the config AND restart the gateway for it to take effect (set in config.yaml only is not enough for an already-running process).

## References
- `references/gateway-exit-1073741510-and-redaction.md` — gateway killed with exit -1073741510 (STATUS_CONTROL_C_EXIT) → restart recipe + secret-redaction guardrail before syncing chat to Telegram
- `references/working-bots.md` — bot token inventory (verify before use)
- `references/python-urllib-telegram-pattern.md` — cron-safe Python delivery script
- `references/cron-hermes-send-timeout.md` — root cause analysis of cron timeouts
- `references/cron-send-verification-20260630.md` — evidence that `hermes send` works in cron
