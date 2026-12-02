#!/usr/bin/env python3
"""
xAI Voice Agent — Market Updates Cron Job
Runs as a no_agent cron job to deliver market updates via xAI Realtime API
"""

import os, sys, json, asyncio, subprocess
from datetime import datetime

HERMES_HOME = os.environ.get("HERMES_HOME", r"C:\Users\germi\AppData\Local\hermes")
sys.path.insert(0, str(HERMES_HOME + "/scripts"))

# Import market data collectors
from live_ross_scan import main as run_ross_scan
from multi_broker_stream import MultiBrokerStream

async def get_market_update():
    """Collect market data from all trading profiles."""
    update_parts = []
    
    # 1. Ross Scanner (pre-market gappers)
    try:
        import subprocess
        result = subprocess.run(
            [sys.executable, os.path.join(HERMES_HOME, "scripts", "live-ross-scan.py")],
            capture_output=True, text=True, timeout=30
        )
        if "🔥 ROSS" in result.stdout:
            for line in result.stdout.split('\n'):
                if "🔥ROSS" in line or "🔥 ROSS" in line:
                    update_parts.append(f"Ross play: {line.strip()}")
    except Exception as e:
        update_parts.append(f"Scanner error: {e}")
    
    # 2. Position monitoring via multi-broker stream
    try:
        stream = MultiBrokerStream()
        update_parts.append("Positions monitored via multi-broker stream.")
    except Exception as e:
        pass
    
    # 3. Market session status
    now = datetime.now()
    if 4 <= now.hour < 9:
        session = "pre-market"
    elif 9 <= now.hour < 16:
        session = "regular hours"
    elif 16 <= now.hour < 20:
        session = "extended hours"
    else:
        session = "closed"
    
    update_parts.insert(0, f"Market {session} at {now.strftime('%I:%M %p ET')}.")
    
    return " ".join(update_parts)

async def send_to_xai_realtime(message: str):
    """Send market update to xAI Realtime API for voice synthesis."""
    import websockets, ssl
    import base64
    
    XAI_API_KEY = os.environ.get("XAI_API_KEY")
    AGENT_ID = os.environ.get("XAI_AGENT_ID", "agent_Z61ZInyPZKnPXHb1")
    
    if not XAI_API_KEY:
        print("XAI_API_KEY not set")
        return
    
    url = f"wss://api.x.ai/v1/realtime?agent_id={AGENT_ID}"
    headers = {"Authorization": f"Bearer {XAI_API_KEY}"}
    
    ssl_context = ssl.create_default_context()
    
    try:
        async with websockets.connect(url, additional_headers=headers, ssl=ssl_context) as ws:
            # Create conversation item
            await ws.send(json.dumps({
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": message}]
                }
            }))
            
            # Request response
            await ws.send(json.dumps({"type": "response.create"}))
            
            # Handle response
            async for raw in ws:
                event = json.loads(raw)
                if event.get("type") == "response.output_audio.delta":
                    audio_b64 = event.get("delta", "")
                    if audio_b64:
                        pcm = base64.b64decode(audio_b64)
                        audio_path = os.path.join(HERMES_HOME, "audio_cache", f"xai_update_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pcm")
                        os.makedirs(os.path.dirname(audio_path), exist_ok=True)
                        with open(audio_path, "wb") as f:
                            f.write(pcm)
                        print(f"Saved audio: {audio_path}")
                        break
                elif event.get("type") == "error":
                    print(f"xAI error: {event}")
                    break
    except Exception as e:
        print(f"xAI connection error: {e}")

async def main():
    print(f"[{datetime.now()}] xAI Voice Agent — Market Update")
    
    # Get market data
    update = await get_market_update()
    print(f"Update: {update}")
    
    # Send to xAI for voice
    await send_to_xai_realtime(update)
    
    print("Done")

if __name__ == "__main__":
    asyncio.run(main())