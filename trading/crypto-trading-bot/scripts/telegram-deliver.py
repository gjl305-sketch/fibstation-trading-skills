#!/usr/bin/env python3
"""
Reusable Telegram delivery script for crypto stop monitor alerts.
Usage:
  python telegram-deliver.py --text "message text"
  python telegram-deliver.py --text "message text" --voice /path/to/audio.mp3
  python telegram-deliver.py --text "message text" --voice-caption "voice caption"

Reads TELEGRAM_BOT_TOKEN and TELEGRAM_HOME_CHANNEL from Hermes .env file.
"""
import json, os, sys, urllib.request, ssl, argparse

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

ENV_PATH = r"C:\Users\germi\AppData\Local\hermes\.env"

def load_telegram_creds():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_HOME_CHANNEL")
    if token and chat_id:
        return token.strip(), chat_id.strip()
    # Fallback: read from .env file
    try:
        with open(ENV_PATH) as f:
            for line in f:
                line = line.strip()
                if line.startswith("TELEGRAM_BOT_TOKEN="):
                    token = line.split("=", 1)[1].strip().strip('"').strip("'")
                elif line.startswith("TELEGRAM_HOME_CHANNEL="):
                    chat_id = line.split("=", 1)[1].strip().strip('"').strip("'")
    except Exception:
        pass
    return (token or "").strip(), (chat_id or "").strip()

def send_text(token, chat_id, text):
    body = json.dumps({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=10, context=SSL_CTX) as resp:
        result = json.loads(resp.read())
    if result.get("ok"):
        print(f"TEXT SENT OK (msg_id: {result['result']['message_id']})")
        return True
    else:
        print(f"TEXT FAILED: {result}")
        return False

def send_voice(token, chat_id, audio_path, caption=""):
    boundary = "----FormBoundary7MA4YWxkTrZu0gW"
    body = b"--" + boundary.encode() + b"\r\n"
    body += f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'.encode()
    body += f"--{boundary}\r\n".encode()
    if caption:
        body += f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'.encode()
        body += f"--{boundary}\r\n".encode()
    body += f'Content-Disposition: form-data; name="voice"; filename="alert.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode()
    with open(audio_path, "rb") as f:
        body += f.read()
    body += f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendVoice",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    with urllib.request.urlopen(req, timeout=15, context=SSL_CTX) as resp:
        result = json.loads(resp.read())
    if result.get("ok"):
        print(f"VOICE SENT OK (msg_id: {result['result']['message_id']})")
        return True
    else:
        print(f"VOICE FAILED: {result}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Deliver alerts to Telegram")
    parser.add_argument("--text", required=True, help="Text message to send")
    parser.add_argument("--voice", help="Path to MP3 audio file for voice delivery")
    parser.add_argument("--voice-caption", default="", help="Caption for voice message")
    args = parser.parse_args()

    token, chat_id = load_telegram_creds()
    if not token or not chat_id:
        print("ERROR: Missing Telegram credentials. Set TELEGRAM_BOT_TOKEN and TELEGRAM_HOME_CHANNEL in .env or environment.")
        sys.exit(1)

    ok = send_text(token, chat_id, args.text)
    if args.voice and os.path.exists(args.voice):
        caption = args.voice_caption or args.text[:100]
        send_voice(token, chat_id, args.voice, caption)
    elif args.voice:
        print(f"WARNING: Voice file not found: {args.voice}")

    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
