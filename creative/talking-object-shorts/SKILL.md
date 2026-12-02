---
name: talking-object-shorts
description: Use when making AI comedy or monologue video shorts.
version: 1.0.0
author: Hermes Agent
license: Apache-2.0
metadata:
  hermes:
    tags: [creative, video, social, short-form, hyperframes, cloudflare]
    related_skills: [hyperframes, brandkit, imagegen-frontend-mobile]
    category: creative
    requires_toolsets: [terminal]
---

# Talking-Object Shorts

## When to Use

- User wants viral / funny / educational short-form social media content (TikTok, Reels, Shorts).
- User asks to "ride a trend" with video, or mentions MoneyPrinterTurbo / faceless AI video.
- Building a recurring AI character series (objects, foods, appliances) with a voice.
- Producing a multi-episode COMEDY SKETCH series with named characters and dialogue
  (see *Dialogue sketches* below) — same engine, cast map instead of one voice.
- "Deploy / upload / publish to YouTube" once the episodes are rendered.

Builds funny+educational AI talking-object videos (1080x1920) on the user's existing
OpenMontage stack. Working implementation: `~/OpenMontage/projects/talking-objects/`.

## Step 0 — probe the stack before building

The user names a tool ("use MoneyPrinterTurbo"); on this machine that tool may be an
empty stub. Check what it actually is BEFORE designing around it:

```bash
ls -d ~/MoneyPrinterTurbo && find ~/MoneyPrinterTurbo -maxdepth 2 -type f | head
```

If it is a stub, find the user's PROVEN working stack instead of installing anything
new — look for a sibling project that already shipped finished videos and reuse its
engine, its credential location, and its asset conventions. Prove the stack works
with a throwaway draft render BEFORE writing scripts, art prompts, or content.

Credentials: never hardcode a secret into a new file when a working one already
exists in a sibling project. Copy it into the new project's own `.env` and flag the
stale one for rotation in the final report.

## The format (researched 2026-10-20 — re-verify before scaling)

Talking-object monologue is at **late-peak**: 3M-9M view examples on TikTok/Reels/Shorts.
Peak lifecycle stage, so only fresh object + fresh line combos still break through.

Format contract (5 independent sources agree):
1. Hook in the first 1-2s. First person. Never "hey guys".
2. Object the viewer already has an opinion about (toaster, mug, microwave).
3. The real fact lands LAST — that earns the save + share.
4. Button/punchline last, written to loop back into frame 1.
5. Under ~30s, 40-70 words total.
6. Burned-in captions — most viewers are muted. Key words colored.

Why this beats other AI video: comedy 155K median views / challenges 182K vs
tutorials 62K; faceless 114K vs on-camera 67K; under 40 chars of speech 123K.
So: no face, huge on-screen text, one idea per clip.

Ride the seasonal wave (Oct 2026 = #halloween fastest riser, +77% w/w).

## Toolchain (all verified working)

| Need | Tool | Notes |
|---|---|---|
| Character art | CF `@cf/black-forest-labs/flux-2-klein-9b`, fallback OpenRouter image model | multipart POST, `width`/`height` → 768x1344 vertical; see *Art when the quota is gone* |
| Voice | CF `inworld/tts-2` | 96 voices (probe with an invalid voice_id — the error lists them all) |
| Music | CF `minimax/music-2.6` | instrumental |
| Motion | hyperframes (npx) | HTML+GSAP → mp4 |
| Verify | ffprobe + frame grabs | |

Probe the account before assuming a model exists — the catalog is per-account:
`GET /accounts/{acct}/ai/models/search` lists what is actually callable. Model
contracts differ too, not just availability:

- `flux-2-*` needs a **multipart/form-data** POST (fields `prompt`, `width`,
  `height`). Sending JSON returns `required properties at '/' are 'multipart'`.
- `flux-1-schnell` takes JSON **`prompt` only** — adding `width`/`height` is a hard
  `400 "Additional or unevaluated properties '/width, /height' not allowed"`, and it
  returns square regardless. Do not reach for it as the "cheap vertical" model.
- `flux-1-dev` is not in this account's catalog.

`scripts/probe_cf_media.py` in this skill runs the whole probe (catalog, voice list,
vertical image, TTS, music) in one command. Run it before writing content.

## Dialogue sketches (multi-character, not a monologue)

Comedy sketches with two or more speakers use the same engine with three changes:

1. **Cast map, not a single voice.** Each character gets its own `voice` id and a
   `color` used for the name chip and emphasis — the chip is what tells the viewer
   who is talking when both speakers share a visual frame.
2. **One TTS call per LINE, never per episode.** Measure each line with ffprobe and
   let shot length = speech + a fixed pad. That keeps lip-agnostic timing honest and
   lets a single bad line be re-rolled without touching the rest.
3. **A silent beat renders NO text element at all.** Emitting `"…"` (or any beat
   placeholder) at display size reads as a loading spinner and kills the punchline.
   The beat exists to hold the frame, so emit the art only.

Give the reversal the shortest possible shot. A one-word line ("*No.*") padded like a
normal sentence loses the laugh; keep its pad small and let the pause that precedes
it carry the weight.

**Runtime check before promising a length.** Summed per-line TTS durations routinely
land well under a written target — a "thirty second" five-clip series measured
12.5-17.7s per clip. Either write more beats or state the real duration up front;
do not report the target as the delivered length.

## Caption timing without ASR

Measure each beat's TTS duration with ffprobe, then split the line into word groups
(5 words / 26 chars max — see the chunking rules below) and distribute the duration
proportionally to character count. Deterministic, exact for scripted lines, and one
fewer model dependency than an ASR round-trip.

## hyperframes gotchas that cost real time

- **Never put a CSS `transform` on the same element GSAP animates.** `scaleX(-1)`
  on a Ken-Burns div gets decomposed by GSAP into a 180° rotation and the art renders
  UPSIDE DOWN while the caption stays upright — looks like a renderer bug, isn't.
  Mirror a WRAPPER element instead and let GSAP own the inner one.
- **A fade tween must not borrow the clip's duration.**
  `fromTo(el, {opacity:0, scale:s0}, {opacity:1, scale:s1, duration: clipLength})`
  leaves a 17s shot at ~10% opacity for its first second (looks black). Split it:
  opacity over 0.35s, scale/pan over the full clip.
- `.clip { inset: 0 }` sets `bottom: 0`** → an absolutely-positioned child with
  `bottom: 70px` still stretches full height. Progress bars render at the TOP.
  Always set `top:auto; bottom:Npx; height:Npx` explicitly.
- Root composition must NOT be wrapped in `<template>`.
- No `repeat: -1`, no async timeline construction, no `<br>` in content text.
- `gsap.set()` only inside the timeline, at/after the clip's `data-start`.
- Same `data-track-index` clips may not overlap.
- Lint **errors** on `../` asset paths (parent traversal) → vendor assets locally.
- Lint warns `duplicate_media_discovery_risk` for repeated `<img src>` → use a CSS
  `background-image` on a div instead.
- **`<audio>` elements render natively into the mp4** — no ffmpeg mix pass needed.
  Probe the output for an audio stream before reaching for ffmpeg.
- `npx` is a `.cmd` shim on Windows → `shutil.which("npx")` in subprocess.
- Rendering is RAM-hungry: `--workers 1` on a 8GB box.

## Caption chunking (the part that keeps breaking)

Split on PUNCTUATION first, never on size alone — size-only splitting produces
mid-sentence breaks like "my fault. I" that read as broken subtitles.

Rules that work:
- Clause boundaries = `.` `!` `?` `,` `;` `:` end a group.
- Inside a clause, cap at ~5 words / 26 chars.
- Merge any 1-word orphan group into its neighbour (across clause boundaries).
- Emphasis markup must wrap the punctuation too: write `*timer.*`, not `*timer*.`
  — otherwise the period detaches and renders as "timer .".
- Cap font-size so the longest group fits ONE line: 48px Inter 800 in a 980px
  panel fits ~38 chars. Add `white-space:nowrap` so overflow is visible in a
  frame grab instead of silently wrapping.

## Emphasis marking

`*word*` in the script marks emphasis. `text.split('*')` yields ALTERNATING
plain/emphasised parts, so **odd indices are the marked ones**. Getting this wrong
colours the word AFTER the mark, or everything.

## QA loop that actually catches things

Render → extract frames → READ the frames:

```bash
ffmpeg -v error -ss 12.5 -i out.mp4 -vframes 1 -y frame.png
```

Do this at 4-5 timestamps per episode. Vision review catches what lint cannot:
a progress bar in the wrong corner, type covering the character's face, a caption
group wrapping to two lines with an orphan word.

Also assert the pure logic in a `selftest.py` (tokenize / chunk / plan) — the
emphasis off-by-one and the mid-sentence chunk break both surfaced there, not in
the renderer.

### Proving the audio actually mixed

Never assume the `<audio>` elements rendered — measure:

```bash
ffmpeg -v info -ss 11.1 -t 3 -i out.mp4 -af volumedetect -f null NUL 2>&1 | grep mean_volume
```

Compare a speech window against a gap window. If a gap window looks silent,
compare against the SOURCE track's own loudness at the same offset before
concluding the mix is broken — a generated music bed often fades in from silence,
so a quiet gap is the track, not a bug.

## Quota is the real constraint, not the API

Workers AI's free tier is **10,000 neurons/day for the whole account, shared across
every model** — flux image, inworld TTS, music. One 768x1344 flux-2 image costs
roughly 800–1000 neurons, so a series dies after ~10 images. The failure mode is
ugly: the quota manifests as intermittent `500`, then `400`, then a hard
`429 "you have used up your daily free allocation of 10,000 neurons"`.

Consequences that matter when planning:
- **Generate every art key once, into a per-series cache, before rendering anything.**
  A `pregen_art.py` pass surfaces bad prompts and quota death in one place instead of
  killing episode 4 of a batch.
- **Design the pipeline idempotent** (`skip if renders/<ep>.mp4 exists`, `--force` to
  redo) and drive it from a one-episode-per-tick watchdog. A blocked tick costs 30s
  instead of an hour.
- **Don't plan to swap in `edge-tts` as the free TTS fallback** without testing it: the
  installed version 403s on the Microsoft WSS handshake (stale `Sec-MS-GEC` token).
- The reset did **not** happen at the advertised UTC-midnight boundary when tested at
  00:11 UTC. Never promise the owner a time — schedule a retry instead.

## Art when the quota is gone (the real escape hatch)

The free neuron tier WILL run out mid-series — assume it and keep a second image
backend wired BEFORE the batch starts. Put the fallback inside the one function all
callers use, so every episode and re-run heals itself:

```python
def cf_image_b64(prompt, w, h):
    try:
        ...  # CF flux multipart
    except Exception as e:
        print(f"flux unavailable ({e}) -> openrouter")
        return or_image_b64(prompt, w, h)   # verified working fallback
```

Verified ladder, best first (full request shapes in
`references/image-backends.md`):

1. **CF flux-2-klein-9b** — free tier, best character consistency, dies at ~10 images.
2. **OpenRouter `google/gemini-3.1-flash-lite-image`** — `modalities: ["image","text"]`
   plus `image_config: {"aspect_ratio": "9:16"}` returns a real 768x1376 portrait for
   roughly $0.0003/image. This is what finishes a batch when CF is 429.
3. **Nothing else on this box.** The Hermes `image_generate` plugin is fal.ai and
   locks the account with `User is locked. Reason: Exhausted balance` once the
   balance empties — it is a paid path, not a free fallback, so do not count it.

Verify any candidate with ONE throwaway prompt before spending it on a series: an
endpoint can exist and still refuse image output (`recraft/…:free` answers
`404 "No endpoints found that support the requested output modalities: image, text"`).
A model id being *listed* is not the same as it returning a picture.

### Hand-placing art into the cache

The cache dir is `assets/art/<series_slug>/` where `series_slug` LOWERCASES the
episode's `series` string and turns SPACES into DASHES — `"AGENT COCAINA"` becomes
`agent-cocaina`, not `agent`. Files must be `<art-key>.jpg` and larger than 10KB.
Get the slug wrong and the pipeline silently misses the cache, re-calls the image
model, and dies on the 429 loop with art sitting on disk under the wrong path.
Print the resolved path from the same expression the pipeline uses
(`series_slug(ep)`) instead of retyping the directory by hand.

### Combined cut from finished clips

Once the individual clips exist and share codec/dimensions/fps, one concat pass:

```bash
printf "file 'renders/coc-1.mp4'\nfile 'renders/coc-2.mp4'\n" > _list.txt
ffmpeg -v error -y -f concat -safe 0 -i _list.txt -c copy renders/coc-all.mp4
```

`-c copy` is safe only because the per-episode renders come off the same
composition settings; re-encode if any source differs in fps, canvas, or audio rate.

## Building a batch without wasting time

Build ONE episode per invocation: `python scripts/build.py --ep ep4 --quality high`.
`--ep all` rebuilds every cached episode's art and voice — minutes of paid CF calls
for assets that already shipped — and a multi-episode run blows past a 420s shell
timeout mid-episode, leaving an episode with art+voice but no render.

A build can stall silently after the voice tracks with no process left running.
Before reporting anything as done, prove the render exists and is fresh:

```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height \
  -of default=nw=1 renders/epN.mp4
stat -c '%y %s' build/epN/video.mp4 build/epN/index.html   # video MUST be newer
```

- Retry a stalled episode as-is before changing model or prompt — an intermittent
  provider 5xx is the usual cause, and the same request succeeds on the second run.
  A failed throwaway probe does NOT mean the model is down when the build's own art
  came back fine; judge by the build, not the probe.
- Verify the deliverable against the source with `md5sum build/epN/video.mp4
  ~/Desktop/<series>/*EPN*.mp4` — equal hashes prove the copied file is the render.
- Caption ids in `build/epN/index.html` are `sc<N>-cap<N>` (scene index first), not
  `epN-capN`; grepping the wrong pattern reads as "captions vanished".
- Every render must carry audio: `ffprobe -select_streams a:0 -show_entries
  stream=codec_name,channels,sample_rate` should show aac/48000/2 per episode.

## Deliverables

Per episode: `renders/<ep>.mp4` + a posting kit (caption, 3-4 hashtags, alt-text,
full script) as a markdown file. TikTok data: 3-4 hashtags performed best, 9+ worst.

Copy finals to a folder the user can actually find (`~/Desktop/<series>/`), and
report duration / size / streams from ffprobe as measured evidence, not assumption.

Deliver the kit with the video, not after it: copy the posting kit into the same
folder and `md5sum` both the kit and every mp4 against its source. A final that
exists only in `renders/` is not delivered, and a kit left behind in the project
dir means the user has to go hunting for captions.

## Deploying to YouTube

The project ships its own uploader — use it before reaching for browser automation:

```bash
cd ~/OpenMontage/projects/talking-objects
python scripts/youtube_upload.py --dry-run        # validates all payloads, uploads nothing
python scripts/youtube_upload.py --client-secret ~/client_secret.json --privacy unlisted
```

Auth contract: a Google OAuth **desktop app** client secret JSON; refresh token is
cached at `~/.hermes/youtube_token.json`, scope is `youtube.upload` only. Quota is
1600 units per upload against 10,000/day → **6 uploads max per run**; a 7th waits
for the quota reset. `--dry-run` needs no credentials at all and is the fastest way
to prove titles/descriptions/tags are within limits.

Before an automated run, confirm BOTH halves exist — a valid payload set and a
client secret. Absent credentials the script exits 2 with instructions; that is a
setup gap for the user to fill (create the OAuth client in Google Cloud Console
with YouTube Data API v3 enabled), not a bug to work around.

Platform limits to assert per episode before upload: title ≤100 chars, description
≤5000, tag text ≤500 chars total. Vertical 1080x1920 under 60s is auto-classified
as a Short; the `#Shorts` title suffix is belt-and-braces, not the mechanism.

Do NOT try to drive the user's logged-in Chrome via CDP as a fallback: Chrome 136+
refuses to open a DevTools port on the default profile (the `--remote-debugging-port`
flag is present but the port refuses connections), and the Hermes-managed profile is
signed out of Google. Either upload manually from the generated sheet or supply the
OAuth secret.

## Support files

- `scripts/verify_renders.sh` — one-pass audit of a whole series: duration/size/
  dimensions/fps, audio stream present, `build/<ep>/video.mp4` newer than its
  `index.html`, md5 match vs the Desktop copy, and 60s Shorts-limit compliance.
  Run it instead of hand-typing ffprobe loops per episode.
- The project's own `scripts/youtube_upload.py` performs the real upload; this skill
documents its contract. Extend that script rather than writing a second uploader.
- `references/image-backends.md` — the art fallback ladder with request shapes and
  what each candidate actually returns (CF flux, OpenRouter Gemini image, recraft,
  flux-1-schnell), plus a one-command probe to re-verify before a batch.
- `references/cloudflare-ai-media.md` — verified CF request shapes (multipart vs JSON),
  the inworld TTS body, confirmed voice ids, and the batch build/verify loop.
  Episode spec structure lives in the repo's `episodes.json` — copy an existing
  episode rather than trusting a template that drifts from the real schema.
