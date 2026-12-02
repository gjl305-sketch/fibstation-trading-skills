#!/usr/bin/env python3
"""Send crypto momentum scanner results to Telegram (text + voice if hot signals)."""
import subprocess, json, ssl, urllib.request, os
from datetime import datetime

TG_BOT = os.environ["TELEGRAM_BOT_TOKEN"]
TG_CHAT = '8219703246'

# Run the scanner
result = subprocess.run(['python', 'crypto-momentum-scanner.py'], capture_output=True, text=True, cwd='/c/Users/germi/AppData/Local/hermes/scripts')
output = result.stdout.strip()

if not output:
    print("No scan results to send")
    exit(0)

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

# Send text report
msg = json.dumps({'chat_id': TG_CHAT, 'text': output}).encode()
req = urllib.request.Request(
    f'https://api.telegram.org/bot{TG_BOT}/sendMessage',
    data=msg, method='POST',
    headers={'Content-Type': 'application/json'}
)
try:
    with urllib.request.urlopen(req, timeout=15, context=ssl_ctx) as resp:
        r = json.loads(resp.read())
        print(f'Text sent: {r.get("ok")}')
except Exception as e:
    print(f'Text send error: {e}')

# Voice alert for hot signals (score 50+) - only if hot signals exist
if "🔥 HOT SIGNALS" in output or "🔥 HOT SIGNAL" in output:
    # Generate voice summary
    voice_text = f"Crypto movers alert! {output.split()[2] if len(output.split()) > 2 else 'Signals'} momentum detected."
    
    # Find latest voice file in audio cache
    audio_dir = '/c/Users/germi/AppData/Local/hermes/audio_cache'
    voice_files = sorted([f for f in os.listdir(audio_dir) if f.startswith('tts_') and f.endswith('.mp3')], reverse=True)
    
    if voice_files:
        voice_path = os.path.join(audio_dir, voice_files[0])
        with open(voice_path, 'rb') as f:
            voice_data = f.read()
        
        boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
        body = (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
            f'{TG_CHAT}\r\n'
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="voice"; filename="crypto_movers_alert.mp3"\r\n'
            f'Content-Type: audio/mpeg\r\n\r\n'
        ).encode() + voice_data + f'\r\n--{boundary}--\r\n'.encode()
        
        req = urllib.request.Request(
            f'https://api.telegram.org/bot{TG_BOT}/sendVoice',
            data=body, method='POST',
            headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}
        )
        try:
            with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
                r = json.loads(resp.read())
                print(f'Voice sent: {r.get("ok")}')
        except Exception as e:
            print(f'Voice send error: {e}')
    else:
        print('No voice file found to send')