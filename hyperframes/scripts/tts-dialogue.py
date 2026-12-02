#!/usr/bin/env python3
"""Build a measured multi-voice dialogue master WAV and timing manifest.

Input JSON:
{
  "lead": 4.0,
  "tail": 5.2,
  "lines": [
    {"id": "m1", "speaker": "JAMAL", "voice": "am_michael",
     "text": "Hello.", "gap": 0.5, "speed": 1.05, "scene": "morning"}
  ]
}

Usage: python tts-dialogue.py lines.json --out audio

Finds the CLI from HYPERFRAMES_CLI_ENTRY, a project install, or the global
npm install. Set HYPERFRAMES_PYTHON to the interpreter that has kokoro-onnx
and soundfile when pip is not the CLI's Python. Existing line WAVs are kept,
so a re-run after editing gaps or text is cheap.
"""
import argparse
import json
import os
import subprocess
import wave


def find_cli():
    appdata = os.environ.get("APPDATA", "")
    candidates = [os.environ.get("HYPERFRAMES_CLI_ENTRY", "")]
    candidates += [
        os.path.join(os.getcwd(), "node_modules", "hyperframes", "bin", "hyperframes.mjs"),
        os.path.join(appdata, "npm", "node_modules", "hyperframes", "bin", "hyperframes.mjs"),
        os.path.expanduser("~/.npm-global/lib/node_modules/hyperframes/bin/hyperframes.mjs"),
        "/usr/local/lib/node_modules/hyperframes/bin/hyperframes.mjs",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path.replace("\\", "/")
    raise SystemExit("Set HYPERFRAMES_CLI_ENTRY to hyperframes/bin/hyperframes.mjs")


def duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path], text=True)
    return float(out.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="audio")
    args = ap.parse_args()
    with open(args.input, encoding="utf-8") as fh:
        spec = json.load(fh)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    cli = find_cli()

    sr = None
    silence = []
    frames = []
    cursor = float(spec.get("lead", 0.0))
    timeline = []
    for i, line in enumerate(spec["lines"], 1):
        lid = line["id"]
        txt = os.path.join(out, lid + ".txt")
        wav = os.path.join(out, lid + ".wav")
        with open(txt, "w", encoding="utf-8") as fh:
            fh.write(line["text"])
        if not os.path.exists(wav):
            cmd = ["node", cli, "tts", "--text-file=" + txt,
                   "--voice=" + line["voice"],
                   "--speed=" + str(line.get("speed", 1.0)),
                   "--output=" + wav]
            print("[%02d/%d] %s ..." % (i, len(spec["lines"]), lid), flush=True)
            res = subprocess.run(cmd, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True)
            if res.returncode or not os.path.exists(wav):
                raise SystemExit("TTS failed for %s:\n%s" % (lid, res.stdout))
        dur = duration(wav)
        with wave.open(wav, "rb") as w:
            ch, sw, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
            audio = w.readframes(w.getnframes())
        if sr is None:
            sr, channels, width = rate, ch, sw
        assert (ch, sw, rate) == (channels, width, sr), "mixed WAV formats at " + lid
        gap = float(line.get("gap", 0.0))
        silence.append((gap, None))
        cursor += gap
        start = cursor
        frames.append(audio)
        cursor += dur
        entry = {"id": lid, "speaker": line["speaker"], "text": line["text"],
                 "start": round(start, 4), "end": round(cursor, 4)}
        if line.get("scene"):
            entry["scene"] = line["scene"]
        timeline.append(entry)
        print("  %7.2f -> %7.2f  %.2fs" % (start, cursor, dur), flush=True)

    tail = float(spec.get("tail", 0.0))
    total = cursor + tail
    master = os.path.join(out, "master.wav")
    with wave.open(master, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(sr)
        w.writeframes(b"\x00" * width * int(sr * float(spec.get("lead", 0.0))))
        for gap, audio in zip(silence, frames):
            w.writeframes(b"\x00" * width * int(sr * gap))
            w.writeframes(audio)
        w.writeframes(b"\x00" * width * int(sr * tail))

    scenes = []
    for line in timeline:
        sid = line.get("scene")
        if sid and sid not in [s["id"] for s in scenes]:
            scenes.append({"id": sid, "start": round(max(0.0, line["start"] - 0.5), 4),
                           "end": total})
    for i, scene in enumerate(scenes):
        if i + 1 < len(scenes):
            scene["end"] = scenes[i + 1]["start"]

    manifest = {"sampleRate": sr, "total": round(total, 4),
                "lines": timeline, "scenes": scenes}
    with open(os.path.join(os.path.dirname(out), "timeline.json"), "w",
              encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print("MASTER %s  %.2fs" % (master, total))


if __name__ == "__main__":
    main()
