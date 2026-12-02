#!/usr/bin/env python3
"""
telegram-voice-bubble.py — Convert TTS MP3 to OGG Opus and deliver as Telegram voice bubble.

Hermes text_to_speech generates MP3. Telegram requires OGG Opus for native voice bubbles
(audio file → sent as attachment; voice bubble → sent as a voice message that plays inline).
This script bridges the two.

Usage:
    python telegram-voice-bubble.py "BTC at 68k, MACD bullish"
    echo "alert text" | python telegram-voice-bubble.py

Requires: ffmpeg on PATH
"""
import subprocess
import sys
import tempfile
import os
import asyncio

def text_to_mp3(text: str, voice: str = "en-US-AriaNeural") -> str:
    """Generate MP3 from text via edge-tts. Returns file path."""
    import edge_tts
    fd, path = tempfile.mkstemp(suffix=".mp3", prefix="tts_")
    os.close(fd)
    async def _gen():
        comm = edge_tts.Communicate(text, voice, rate="+10%")
        await comm.save(path)
    asyncio.run(_gen())
    return path

def mp3_to_ogg_opus(mp3_path: str) -> str:
    """Convert MP3 → OGG Opus (Telegram voice format). Returns new path."""
    ogg_path = mp3_path.replace(".mp3", ".ogg")
    cmd = [
        "ffmpeg", "-y", "-i", mp3_path,
        "-c:a", "libopus", "-b:a", "32k",
        "-ac", "1", "-application", "voip",
        ogg_path,
    ]
    subprocess.run(cmd, capture_output=True, check=True)
    return ogg_path

def chunk_for_telegram(ogg_path: str, max_seconds: int = 28) -> list:
    """Split OGG into chunks if > 30s (Telegram voice limit)."""
    # Get duration via ffprobe
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", ogg_path],
        capture_output=True, text=True,
    )
    duration = float(probe.stdout.strip() or 0)
    if duration <= max_seconds:
        return [ogg_path]

    # Split into chunks
    out_paths = []
    chunk_idx = 0
    start = 0
    while start < duration:
        chunk_path = ogg_path.replace(".ogg", f"_part{chunk_idx}.ogg")
        subprocess.run([
            "ffmpeg", "-y", "-i", ogg_path,
            "-ss", str(start), "-t", str(max_seconds),
            "-c", "copy", chunk_path,
        ], capture_output=True, check=True)
        out_paths.append(chunk_path)
        start += max_seconds
        chunk_idx += 1
    return out_paths

def deliver_to_telegram(ogg_paths: list, caption: str = ""):
    """Send each OGG chunk to Telegram home channel as voice bubble."""
    for p in ogg_paths:
        # In Hermes: send_message action=send target=telegram message="<caption> MEDIA:<path>"
        # The send_message tool auto-detects MEDIA: prefix and attaches the file
        msg = f"{caption} MEDIA:{p}" if caption else f"MEDIA:{p}"
        print(f"Would send: {msg}")

def main():
    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
    else:
        text = sys.stdin.read().strip()

    if not text:
        print("Usage: telegram-voice-bubble.py 'text'", file=sys.stderr)
        sys.exit(1)

    # Step 1: text → MP3
    mp3 = text_to_mp3(text)
    # Step 2: MP3 → OGG Opus
    ogg = mp3_to_ogg_opus(mp3)
    # Step 3: chunk if needed
    chunks = chunk_for_telegram(ogg)
    # Step 4: deliver
    deliver_to_telegram(chunks, caption=text)

    # Cleanup
    try: os.unlink(mp3)
    except: pass
    try: os.unlink(ogg)
    except: pass
    for c in chunks:
        try: os.unlink(c)
        except: pass

if __name__ == "__main__":
    main()
