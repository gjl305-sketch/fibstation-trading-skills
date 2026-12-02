# Working Telegram Delivery Pattern (Tested 2026-06-22)

## Inline Python for Cron Jobs

This exact pattern works in cron `no_agent=True` sessions where `execute_code` and `python -c` are blocked.

```python
#!/usr/bin/env python3
"""Send crypto momentum scanner results to Telegram."""
import subprocess, json, ssl, urllib.request

# Run the scanner and capture output
result = subprocess.run(['python', 'crypto-momentum-scanner.py'], capture_output=True, text=True)
output = result.stdout.strip()

if output:
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    
    msg = json.dumps({'chat_id': '8219703246', 'text': output}).encode()
    req = urllib.request.Request(
        'https://api.telegram.org/botREPLACE_WITH_TELEGRAM_BOT_TOKEN/sendMessage',
        data=msg, method='POST',
        headers={'Content-Type': 'application/json'}
    )
    with urllib.request.urlopen(req, timeout=15, context=ssl_ctx) as resp:
        r = json.loads(resp.read())
        print(f'Sent: {r.get("ok")}')
```

## Key Parameters

- **Bot Token**: `REPLACE_WITH_TELEGRAM_BOT_TOKEN` (from `_tg_send_crypto_momentum.py`)
- **Chat ID**: `8219703246` (from `_send_telegram.py`)
- **Timeout**: Use 15-30s for CoinGecko API calls, 15s for Telegram sends

## When to Send Voice

Check output for `🔥 HOT SIGNALS` before voice generation:

```python
has_hot_signals = "🔥 HOT SIGNALS" in output
if has_hot_signals:
    # Generate voice and send via sendVoice endpoint
```

Only generate voice when there's a tradeable Alpaca coin with score >= 50.