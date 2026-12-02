"""
Bulk TTS generation for OpenMontage dialogue videos via Cloudflare Workers AI.
Generates MP3 files for each dialogue line, timed to start timestamps.
"""
import json, os, urllib.request
from pathlib import Path

# ─── Config ───────────────────────────────────────────────────────────
CF_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
CF_ACCT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
API = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCT}/ai/run"
HEADERS = {"Authorization": f"Bearer {CF_TOKEN}", "Content-Type": "application/json"}

OUTPUT_DIR = Path("audio")
OUTPUT_DIR.mkdir(exist_ok=True)

# ─── Dialogue lines: (start_seconds, text, voice_id, character) ──────
DIALOGUE = [
    # Scene 1 — The Commute (5-20s)
    (5.2, "Aight, we gotta clock in by 9.", "Dennis", "driver"),
    (5.6, "Yo, I was watching the space station last night.", "Ethan", "passenger"),
    (6.4, "Don't need no detours today.", "Dennis", "driver"),
    (7.0, "I couldn't sleep. I been up since 4.", "Ethan", "passenger"),
    # Scene 2 — Aqua Net Paradox (20-40s)
    (20.2, "Here we go.", "Dennis", "driver"),
    (20.8, "You been smoking since 4am huh.", "Dennis", "driver"),
    (21.4, "Yo, you ever notice how them astronaut bitches' hair be looking mad suspect on the space station?", "Ethan", "passenger"),
    (22.6, "The shit be stiff like they hit it with a whole can of Aqua Net.", "Ethan", "passenger"),
    (23.6, "Like 1987 Janet Jackson hair. In space! Where there's supposed to be no gravity!", "Ethan", "passenger"),
    # Scene 3 — Six-Second Logic Leap (40-58s)
    (40.2, "It's zero gravity, man. Hair floats.", "Dennis", "driver"),
    (40.6, "Nah, LISTEN. The hair proves the footage is suspect.", "Ethan", "passenger"),
    (41.4, "If the footage is suspect, the Moon Landing was faked.", "Ethan", "passenger"),
    (42.0, "Hollywood blew up same time. They needed the best storytellers.", "Ethan", "passenger"),
    (42.6, "Same era: Antarctic Treaty locks down the bottom of the world.", "Ethan", "passenger"),
    (43.4, "CIA. MKUltra. Same tech. Keep everybody's head spinning.", "Ethan", "passenger"),
    (44.0, "You're reaching.", "Dennis", "driver"),
    (50.0, "You just went from astronaut hair to the Antarctic Treaty in six seconds, my nigga.", "Dennis", "driver"),
    # Scene 4 — Frequency Control (58-75s)
    (58.2, "Bro, you're bugging.", "Dennis", "driver"),
    (58.8, "We literally just trying to get to work.", "Dennis", "driver"),
    (59.4, "It's all connected, bro!", "Ethan", "passenger"),
    (60.2, "They been controlling what we see and what we believe since the 60s, dog!", "Ethan", "passenger"),
    (61.2, "NASA, Hollywood, the news, the music — all that shit is frequency control!", "Ethan", "passenger"),
    # Scene 5 — Reality Check (75-85s)
    (75.2, "Nigga what the fuck is you talking about?", "Dennis", "driver"),
    (76.0, "We gotta go to work, bro.", "Dennis", "driver"),
    (76.6, "Stop smoking that dumb shit.", "Dennis", "driver"),
    (77.2, "Bro I'm telling you—", "Ethan", "passenger"),
    (77.8, "The hair. The HAIR.", "Ethan", "passenger"),
]

# ─── EPISODE 2: "THE MOON IS A HARD DRIVE" ───────────────────────────
# Characters: Derrick (Dennis), Tyrone (Tristan). Car, morning commute.
# Uncomment + adjust timestamps when producing Ep. 2:
# DIALOGUE = [
#     (5.2, "Here we go.", "Dennis", "derrick"),
#     (5.8, "Yo Derrick, you ever really thought about this shit? The moon landing, my nigga?", "Tristan", "tyrone"),
#     (7.0, "How the fuck they get to the moon sixty years ago, no wireless phones, no satellites, and they calling the President from the other side of the moon?", "Tristan", "tyrone"),
#     (22.2, "They had radio, Tyrone. That's basic science.", "Dennis", "derrick"),
#     (23.4, "Radio? Nigga, that's a blackout zone!", "Tristan", "tyrone"),
#     (24.6, "How you got a direct line to the moon but I can't get bars in my basement?", "Tristan", "tyrone"),
#     (38.2, "Bro, chill the fuck out, we gotta go to work.", "Dennis", "derrick"),
#     (38.8, "And that tidal lock bullshit!? How every person on Earth sees the same side of the moon?", "Tristan", "tyrone"),
#     (40.2, "Like, we all looking at the same shit, dog!", "Tristan", "tyrone"),
#     (41.0, "That's how orbits work. Tidal lock.", "Dennis", "derrick"),
#     (42.0, "Orbits? Nigga, that moon be up in broad daylight, halfway lit, looking at all of us like 'what's good?' That don't make no sense!", "Tristan", "tyrone"),
#     (55.2, "We are literally two blocks from the job.", "Dennis", "derrick"),
#     (55.8, "And another thing — how the flag was waving like it had wind? ON THE MOON?", "Tristan", "tyrone"),
#     (57.2, "Where the fuck the wind come from in a vacuum, my nigga?", "Tristan", "tyrone"),
#     (70.2, "It was the pole. It had a horizontal bar.", "Dennis", "derrick"),
#     (70.8, "Horizontal bar? Nigga, that was the moon telling us 'I got secrets.'", "Tristan", "tyrone"),
#     (71.6, "Tyrone, I swear to God, I'm walking the rest of the way.", "Dennis", "derrick"),
#     (72.4, "I'm just saying, something ain't right with that moon, my nigga!", "Tristan", "tyrone"),
# ]

# ─── EPISODE 3: "MICROWAVES IN THE WALL" ─────────────────────────────
# Characters: Derrick (Dennis), Tyrone (Tristan). Gas station.
# Uncomment + adjust timestamps when producing Ep. 3:
# DIALOGUE = [
#     (4.2, "Morning, bro.", "Dennis", "derrick"),
#     (4.8, "Nah, dog. I don't use no microwave.", "Tristan", "tyrone"),
#     (6.0, "That's radiation, nigga. Teflon and shit. These motherfuckers trying to poison you every single day.", "Tristan", "tyrone"),
#     (16.2, "Bro.", "Dennis", "derrick"),
#     (16.8, "Tuskegee, nigga. You know what happened in Tuskegee?", "Tristan", "tyrone"),
#     (18.2, "Tyrone, I'm just trying to eat my fucking sandwich, my man.", "Dennis", "derrick"),
#     (19.2, "I'm looking out for you, dog!", "Tristan", "tyrone"),
#     (26.2, "Nigga, shut up. Pass me a soda.", "Dennis", "derrick"),
#     (26.8, "You drink soda too?", "Tristan", "tyrone"),
#     (28.0, "That shit got high fructose corn syrup, aspartame, all types of chemicals they put in there to keep you hooked.", "Tristan", "tyrone"),
#     (29.5, "Goddamn. This motherfucker can't let me enjoy shit.", "Dennis", "derrick"),
#     (30.5, "I'm protecting your temple, my nigga!", "Tristan", "tyrone"),
#     (31.5, "Tyrone, if you don't pass me the damn soda...", "Dennis", "derrick"),
#     (37.2, "Tyrone, I swear to God...", "Dennis", "derrick"),
#     (37.8, "Like my nigga, you gotta open up your eye. Open up your third eye, nigga.", "Tristan", "tyrone"),
#     (39.2, "Poke something in the middle of the forehead. I bet you drink water out the tap too, huh?", "Tristan", "tyrone"),
#     (40.5, "Bro, I'm just trying to get my sandwich and go to work.", "Dennis", "derrick"),
#     (41.5, "That shit full of fluoride, chlorine, all types of chemicals they put in the water to keep you docile, my nigga. They don't want you woke!", "Tristan", "tyrone"),
#     (50.2, "I'm trying to save your life, dog!", "Tristan", "tyrone"),
# ]

def call_tts(text, voice_id):
    """Call CF Workers AI inworld/tts-2, return audio URL."""
    payload = {
        "model": "inworld/tts-2",
        "input": {
            "output_format": "mp3",
            "temperature": 1,
            "text": text,
            "timestamp_type": "none",
            "voice_id": voice_id,
        }
    }
    req = urllib.request.Request(API, data=json.dumps(payload).encode(), headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode())
    url = data.get("result", {}).get("result", {}).get("audio")
    if not url:
        raise RuntimeError(f"TTS failed: {data.get('errors', data)}")
    return url

def main():
    if not CF_TOKEN or not CF_ACCT:
        print("ERROR: Set CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID env vars")
        return

    for i, (start, text, voice, char) in enumerate(DIALOGUE):
        label = f"{i+1:02d}_{char}_{int(start)}s"
        path = OUTPUT_DIR / f"{label}.mp3"

        if path.exists():
            print(f"[{label}] EXISTS, skipping")
            continue

        print(f"[{label}] Generating TTS: \"{text[:50]}...\"")
        try:
            url = call_tts(text, voice)
            print(f"  Downloading...")
            urllib.request.urlretrieve(url, path)
            print(f"  Saved: {path}")
        except Exception as e:
            print(f"  ERROR: {e}")

    print(f"\nDone. {len(list(OUTPUT_DIR.glob('*.mp3')))} files in {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()