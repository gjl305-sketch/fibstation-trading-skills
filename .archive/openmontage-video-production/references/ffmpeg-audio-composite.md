# FFmpeg Multi-Track Audio Composite

Pattern for compositing N+ TTS audio clips at different timestamps onto a silent video. Uses FFmpeg's `adelay` + `amix` filters.

## Problem

You have a rendered video (no audio track) and 10-30 TTS `.mp3` files, each representing a dialogue line that starts at a specific second. You need them all synced and mixed into a single audio track.

## Solution: adelay + amix

Each audio input gets:
1. `adelay={delay_ms}|{delay_ms}` — silences the stream for `delay_ms` before the audio plays
2. `apad` — pads the stream so FFmpeg doesn't drop it early
3. All streams are mixed with `amix` into one output

## Building the Filter Complex

```bash
# Video input: [0]
# TTS inputs:  [1], [2], [3], ... [N]
# Music input (optional): [N+1]

# Per TTS file:
[1:a]adelay=5200|5200,apad[t0]
[2:a]adelay=5600|5600,apad[t1]
[3:a]adelay=6400|6400,apad[t2]
...

# Music (looped, lower volume):
[N+1:a]volume=0.15,aloop=loop=-1:size=0[music]

# Mix everything:
[t0][t1][t2]...[tN][music]amix=inputs=N+1:duration=first:dropout_transition=2[aout]

# FFmpeg command:
ffmpeg -y \
  -i video.mp4 \
  -i tts_01.mp3 -i tts_02.mp3 -i tts_03.mp3 ... -i tts_N.mp3 \
  -i music.mp3 \
  -filter_complex "[1:a]adelay=5200|5200,apad[t0];[2:a]adelay=5600|5600,apad[t1];...;[N+1:a]volume=0.15,aloop=loop=-1:size=0[music];[t0][t1]...[tN][music]amix=inputs=N+2:duration=first:dropout_transition=2[aout]" \
  -map 0:v -map "[aout]" \
  -c:v libx264 -preset medium -crf 18 \
  -c:a aac -b:a 192k \
  -shortest \
  output.mp4
```

**IMPORTANT:** When using a filter_complex, you CANNOT use `-c:v copy` because the video stream goes through mapping, not a filter. Use `-c:v libx264` (or `-c:v libx265`) with re-encode. For high-quality output use `-crf 18`.

## Python Script Template

```python
import subprocess

DIALOGUE = [
    (5.2, "01_driver_5s.mp3"),
    (5.6, "02_passenger_6s.mp3"),
    # ...
]

filters = []
audio_labels = []
for i, (start, fname) in enumerate(DIALOGUE):
    delay_ms = int(start * 1000)
    label = f"t{i}"
    audio_labels.append(f"[{label}_d]")
    filters.append(f"[{i+1}:a]adelay={delay_ms}|{delay_ms},apad[{label}_d]")

# Music (optional)
music_idx = len(DIALOGUE) + 1
filters.append(f"[{music_idx}:a]volume=0.15,aloop=loop=-1:size=0[music]")

all_audio = "".join(audio_labels) + "[music]"
filters.append(f"{all_audio}amix=inputs={len(DIALOGUE)+1}:duration=first:dropout_transition=2[aout]")

filter_complex = ";".join(filters)

inputs = ["-i", "video.mp4"]
for _, f in DIALOGUE:
    inputs.extend(["-i", f"audio/{f}"])
inputs.extend(["-i", "audio/music.mp3"])

cmd = ["ffmpeg", "-y"] + inputs + [
    "-filter_complex", filter_complex,
    "-map", "0:v", "-map", "[aout]",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
    "-c:a", "aac", "-b:a", "192k",
    "-shortest", "output.mp4",
]
subprocess.run(cmd)
```

## Verifying the Output

```bash
ffprobe -v error -show_format -show_streams output.mp4
```

Check:
- `codec_type=video` with `codec_name=h264`
- `codec_type=audio` with `codec_name=aac`
- `duration=90.000000` (matches original video)

## Pitfalls

- **`-c:v copy` fails with filter_complex** — if you map `0:v` from a filtergraph, copy mode refuses. Always re-encode.
- **adelay needs BOTH channels** — `adelay=5200|5200` delays left AND right. Mono → 2-channel uses `adelay=5200` (single value maps to both).
- **apad prevents truncation** — without it, FFmpeg may end the stream when the shortest clip ends.
- **amix `duration=first`** — uses the first audio stream's duration. If the first input is short, the output will be short. The video is always the first input for the duration source.
- **Shortest flag** — `-shortest` ensures the output ends when the video does (not when the longest audio trail ends).
- **amix dropout_transition** — `dropout_transition=2` prevents clicks/pops when new audio streams enter.
