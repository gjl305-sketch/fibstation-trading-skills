#!/usr/bin/env python3
"""
telegram_notifier.py - Simple Telegram notifier using stdlib (no external deps)
Usage: python telegram_notifier.py --text "Message" --voice /path/to/voice.mp3

Set TELEGRAM_BOT_TOKEN in the environment before running this script.
"""
import json
import urllib.request
import ssl
import argparse
import os
import datetime

# Telegram delivery settings
TG_BOT = os.environ["TELEGRAM_BOT_TOKEN"]
TG_CHAT = '8219703246'

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

def send_text(text):
    """Send text message to Telegram."""
    url = f'https://api.telegram.org/bot{TG_BOT}/sendMessage'
    data = json.dumps({"chat_id": TG_CHAT, "text": text, "parse_mode": "HTML"}).encode()
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
        return json.loads(resp.read()).get('ok', False)

def send_voice(voice_path, caption=None):
    """Send voice message to Telegram."""
    boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
    with open(voice_path, 'rb') as f:
        voice_data = f.read()

    body = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{TG_CHAT}\r\n'
    ).encode()

    if caption:
        body += (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'
        ).encode()

    body += (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="voice"; filename="alert.mp3"\r\n'
        f'Content-Type: audio/mpeg\r\n\r\n'
    ).encode() + voice_data + f'\r\n--{boundary}--\r\n'.encode()

    req = urllib.request.Request(
        f'https://api.telegram.org/bot{TG_BOT}/sendVoice',
        data=body, method='POST',
        headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}
    )
    with urllib.request.urlopen(req, timeout=30, context=ssl_ctx) as resp:
        return json.loads(resp.read()).get('ok', False)

def main():
    parser = argparse.ArgumentParser(description="Telegram notifier")
    parser.add_argument("--text", help="Text message to send")
    parser.add_argument("--voice", help="Path to voice file to send")
    parser.add_argument("--caption", help="Caption for voice message")
    args = parser.parse_args()

    if args.text:
        if send_text(args.text):
            print(f"✅ Text sent: OK")
        else:
            print("❌ Text send failed")

    if args.voice:
        if os.path.exists(args.voice):
            if send_voice(args.voice, args.caption):
                print(f"✅ Voice sent: OK")
            else:
                print("❌ Voice send failed")
        else:
            print(f"❌ Voice file not found: {args.voice}")

if __name__ == "__main__":
    main()