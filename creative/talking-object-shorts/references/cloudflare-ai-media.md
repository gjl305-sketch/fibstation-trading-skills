# Cloudflare Workers AI media for talking-object shorts

Request shapes verified against the live API. Credentials come from the project
`.env` (`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`) — load the file, never
hardcode the values into a script or transcript.

Base URL:
`https://api.cloudflare.com/client/v4/accounts/<ACCOUNT_ID>/ai/run/<MODEL>`

## Text-to-speech: `@cf/inworld/tts-2`

JSON body (not multipart). This exact shape works:

```json
{"model":"inworld/tts-2",
 "input":{"output_format":"mp3","temperature":1,
          "text":"<line>","timestamp_type":"none","voice_id":"Dennis"}}
```

Voice ids that returned audio: `Hank`, `Tessa`, `Marlene`, `Dennis`, `Clive`,
`Riley`, `Wendy`. Pick a voice the series has not used yet — repeat voices read
as the same character and kill the series' novelty. Generate one call per beat,
not one long call per episode, so a single failed line can be re-rolled.

Enumerate the catalog before assuming a voice exists:
`GET .../ai/models/search?search=tts` returns ids and task types. A 4xx on a
voice id usually means the id is wrong, not that TTS is down.

## Image: `@cf/black-forest-labs/flux-2-klein-9b`

MULTIPART form-data, not JSON — field `prompt`, plus `width`/`height`. Portrait
`768x1344` upscales cleanly into a 1080x1920 frame.

Expect occasional HTTP 500 on an ad-hoc probe while the same model succeeds
inside a real build. Treat a 500 as transient: retry the build once before
touching the prompt or switching models. Don't rewrite a prompt that already
produced a usable asset.

Art-prompt skeleton that yields a face readable at short-form size:

> 3D Pixar-style <object> with big expressive eyes and a <emotional> expression,
> <lighting detail>, near-black blurred background, full body centered,
> vertical portrait, ultra-detailed 3D render, cinematic studio lighting

Keep the character centered and the background near-black — captions sit over
the lower third and a busy background makes them unreadable on a phone.

## Music

Describe style + instrumentation + BPM + `no vocals` in the episode's music
prompt. Vocals under a spoken monologue make the dialogue unintelligible.

## Post-build verification

```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height \
  -of default=nw=1 renders/epN.mp4
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,channels,sample_rate \
  -of csv=p=0 renders/epN.mp4
stat -c '%y %s' build/epN/video.mp4 build/epN/index.html
md5sum build/epN/video.mp4 ~/Desktop/<series>/*EPN*.mp4
```

Target: 1080x1920, h264 + aac/48000/2, 25-33s. If `build/epN/video.mp4` is older
than `index.html`, the shipped file came from a previous HTML revision — rebuild
before delivering.

Scoping note: search specific project subdirectories. A recursive grep across the
whole hermes profile directory takes many minutes and returns nothing useful.
