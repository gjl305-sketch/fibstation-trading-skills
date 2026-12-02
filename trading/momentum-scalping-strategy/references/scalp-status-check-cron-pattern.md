# Scalp Practice Status-Check Cron Pattern

Session: 2026-06-13 (updated 2026-06-25)
Script: `momentum-scalp-practice.py`
Location: `C:/Users/germi/AppData/Local/hermes/scripts/momentum-scalp-practice.py`

## What the cron job does

Checks all open practice scalp trades for exit signals by running:

```bash
python momentum-scalp-practice.py --action status
```

For detailed check on specific trade IDs:
```bash
python momentum-scalp-practice.py --action check --trade-id 1
```

## Possible outputs

| Output | Meaning | Agent action |
|--------|---------|--------------|
| `📊 No open trades` | No positions, therefore no exit signals. | Produce a brief text update as the final response. No voice. |
| Stop-loss or target-reached message | Exit signal fired. | Generate urgent voice via `text_to_speech`, then produce text report. |

## Telegram delivery mechanism

The cron context has these env vars:

```bash
HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram
HERMES_CRON_AUTO_DELIVER_CHAT_ID=8219703246
HERMES_CRON_AUTO_DELIVER_THREAD_ID=4395
HERMES_CRON_SESSION=1
```

Because `HERMES_CRON_AUTO_DELIVER_PLATFORM=telegram` was set, the agent's final response is auto-delivered to Telegram. There is no need to call the Telegram Bot API manually, and no `TELEGRAM_BOT_TOKEN` is available in the shell env (it lives in the Hermes gateway).

## Voice alert template

User-specified wording for exit signals:

```text
Trade alert! [Symbol] hit [stop/target] at [price]. [Action needed]. Execute now.
```

Generate with `text_to_speech` and include the resulting `MEDIA:<path>` reference in the final response if the gateway supports media delivery. On routine no-signal checks, omit voice.

## Pitfall: don't try manual Telegram calls from cron

Scripts like `_scalp_notify.py` or `send_telegram.py` expect `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` env vars. In this cron context they are empty, so direct API calls would fail. Rely on cron auto-delivery instead.

## Pitfall: ALPACA_SECRET environment variable mismatch (2026-06-25)

The script expects `ALPACA_API_SECRET` but the shell provides `ALPACA_SECRET_KEY`. Fix the script at line 27:

```python
# BEFORE (broken)
ALPACA_SECRET = os.environ.get("ALPACA_API_SECRET", "")

# AFTER (fixed)
ALPACA_SECRET = os.environ.get("ALPACA_API_SECRET") or os.environ.get("ALPACA_SECRET_KEY", "")
```

This allows the script to work in cron context where only `ALPACA_SECRET_KEY` is set.

## Verified command outputs

### Status check (no open trades):
```text
📊 No open trades
```

### Check specific trade (exit signal):
```text
📊 Trade #1 — MSW
  Entry: $2.82 → Current: $1.06
  P&L: -62.41%
  Action: STOP_LOSS

⚠️ STOP_LOSS triggered!
  Exit at $1.06 — respect the stop!
```

### Voice alerts generated (exit signals):
- `msw_stop_alert.mp3` — "Trade alert! MSW hit stop loss at $1.06 hit stop. Stop loss triggered. Execute now."
- `cctg_stop_alert.mp3` — "Trade alert! CCTG at $0.70 hit stop. Stop loss triggered. Execute now."

Result: Exit signals triggered for MSW (-62.41%) and CCTG (-60.64%). Both paper trades closed at catastrophic loss demonstrating the critical importance of the hard -3.5% stop. Voice alerts generated. Text report delivered via cron auto-delivery.