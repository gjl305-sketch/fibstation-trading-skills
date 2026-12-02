# Image backends for sketch / talking-object video

Character art is the single most quota-hungry step in the pipeline, and it is the
first thing to run out. Keep this ladder wired; probe each rung with ONE throwaway
prompt before you spend it on a series.

## Ladder, best first

| Rung | Model | Cost | Vertical output | Verdict |
|---|---|---|---|---|
| 1 | CF `@cf/black-forest-labs/flux-2-klein-9b` | free neurons (~800-1000/img, 10k/day account-wide) | 768x1344 via `width`/`height` | best consistency; dies after ~10 images |
| 2 | OpenRouter `google/gemini-3.1-flash-lite-image` | ~$0.0003/img | 768x1376 with `aspect_ratio` | the reliable finisher |
| 3 | Hermes `image_generate` plugin (fal.ai) | paid | honours `portrait` | works, then locks the account at zero balance |

## Cloudflare flux (multipart)

```bash
POST https://api.cloudflare.com/client/v4/accounts/<ACCT>/ai/run/@cf/black-forest-labs/flux-2-klein-9b
Authorization: Bearer <TOKEN>
Content-Type: multipart/form-data; boundary=<b>

fields: prompt, width, height
```

JSON instead of multipart is rejected. `flux-1-schnell` is a different contract:
JSON `prompt` only — `width`/`height` trigger
`400 "Additional or unevaluated properties '/width, /height' not allowed"`, and the
output is square anyway.

Exhaustion shows up as 429 on *every* image model at once, including the cheap
ones (`stable-diffusion-xl-lightning`, `dreamshaper-8-lcm`, `flux-1-schnell`):

```
AiError: you have used up your daily free allocation of 10,000 neurons
```

Switching to a cheaper CF model does NOT help — the budget is account-wide.

## OpenRouter image (the working fallback)

```bash
POST https://openrouter.ai/api/v1/chat/completions
Authorization: Bearer $OPENROUTER_API_KEY
Content-Type: application/json

{"model": "google/gemini-3.1-flash-lite-image",
 "messages": [{"role": "user", "content": "<art prompt>"}],
 "modalities": ["image", "text"],
 "image_config": {"aspect_ratio": "9:16"}}
```

Read the bytes from `choices[0].message.images[0].image_url.url` — it is a
`data:image/...;base64,` URL, so `split(",", 1)[1]` then b64decode; handle a plain
`http` URL too in case the provider switches to hosted files. `content` comes back
`null` when the model returns an image instead of prose — that is success, not an
empty response.

Aspect control: `image_config.aspect_ratio` (`9:16` vertical, `16:9` long-form,
`1:1` square) maps straight off the episode canvas.

Store the credential in the project `.env` as `OPENROUTER_API_KEY` (and
`OPENROUTER_IMAGE_MODEL` to override the model) rather than in the script, and fall
back inside the single art function so the cron-driven batch self-heals.

## Model ids that sound free but are not usable

- `recraft/recraft-v4.1-flash-v2:free` — endpoint resolves, then
  `404 "No endpoints found that support the requested output modalities: image, text"`.
  Text-to-image is not what that endpoint serves, whatever the `:free` suffix implies.
- `tbc/mischief-1`, `heygen/*`, `x-ai/grok-imagine-*` — absent from the key's model
  listing entirely; calling them is a routing miss, not a transient failure.

Check the account's own catalog before trusting a model name: a model that is not
in `GET /api/v1/models` for that key will not route, and a model that IS listed can
still refuse the `image` output modality.

## One-command probe before a batch

Run this and require a real byte count from the chosen rung — do not start a series
on an unproven backend:

```bash
curl -s -m 180 https://openrouter.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" -H 'Content-Type: application/json' \
  -d '{"model":"google/gemini-3.1-flash-lite-image","messages":[{"role":"user","content":"a red apple on a wooden table"}],"modalities":["image","text"],"image_config":{"aspect_ratio":"9:16"}}' \
  | python3 -c "import json,sys,base64;d=json.load(sys.stdin);u=d['choices'][0]['message']['images'][0]['image_url']['url'];print(len(base64.b64decode(u.split(',',1)[1])),'bytes')"
```

Then confirm the real pixel size — a model can accept `9:16` and still hand back a
square:

```bash
ffprobe -v error -show_entries stream=width,height -of csv=p=0 probe.png
```

## Prompt style that survives a backend swap

Write art prompts that name the medium, the camera, the light and the grade
(`"Cinematic medium shot, 35mm grain, teal-amber grade, photorealistic"`). They
transfer across flux and Gemini image alike. Prompts that lean on a specific
renderer's quirks (`"Pixar-style"`, `"UE5"`) drift in look between backends and
break cross-episode character consistency — and consistency across clips matters
more than any single frame looking amazing.
