# Cloud TTS provider quirks

## Discovering speech models on OpenRouter

`GET https://openrouter.ai/api/v1/models` omits TTS models. Filter the list:

```bash
curl -s "https://openrouter.ai/api/v1/models?output_modalities=speech" \
  | jq '.data[] | {id, supported_voices, pricing}'
```

A model ID absent from the plain list is not proof it does not exist. `supported_voices`
on each speech model is the authoritative voice-ID set — never guess `default`.

## Calling TTS-only models

- Endpoint: `POST /api/v1/audio/speech` with `model`, `input`, `voice`, `response_format`.
- `/chat/completions` rejects TTS-only models with "cannot be used with the
  chat/completions endpoint" — that is a routing hint, not a missing model.
- Success returns raw audio bytes; do not parse JSON.

Provider quirks:

- **HeyGen Voice / Turbo**: `response_format` must be `pcm` (44.1 kHz mono, signed 16-bit
  LE); mp3/opus requests return "only supports response_format pcm". Voices: `nadine`,
  `tabitha`, `bram`, `gareth`, `noelle`, `meredith`, `sabrina`, `lucian`, `weston`,
  `vincent`.
- **fish-audio**: needs a `reference` voice ("Reference not found" without one); accepts
  mp3 and pcm.
- Free variants are rate-limited and may be time-bounded — check the model page before
  depending on one for a durable setup.

## PCM delivery in Hermes

The OpenAI TTS backend derives `response_format` from the output file extension (`.ogg` →
opus, else mp3), so a pcm-only backend needs an override. Stable seam in
`tools/tts_tool_openai.py`: read `tts.openai.response_format` from config when present, then
wrap `response.content` with `tools.tts_tool_delivery._wrap_pcm_as_wav(...)` and write it via
`_write_wav_bytes_as(...)`. Import both helpers alongside `_origin, _section` from the
delivery module.

```bash
hermes config set tts.provider openai
hermes config set tts.openai.base_url https://openrouter.ai/api/v1
hermes config set tts.openai.model <speech-model-id>
hermes config set tts.openai.voice <id-from-supported_voices>
hermes config set tts.openai.response_format pcm --force
hermes config set tts.openai.api_key <provider-key> --force
```

`--force` only silences the "unrecognized key" notice; the value is still saved and read.
Never let the key itself enter a transcript or skill file.

Verify any config or source change in a fresh subprocess that imports the module directly —
the running gateway holds the old module. Restart the gateway after the current turn ends.

## Hardware gate for local voice stacks

| Stack | Needs | Skip when |
|-------|-------|-----------|
| speech-to-speech (HF) | ~24 GB VRAM on Windows/Linux, CUDA | integrated graphics |
| CosyVoice | PyTorch + GPU for usable latency | integrated graphics |
| VoiceStudio | local GPU for generation | integrated graphics |

On integrated graphics, cloud TTS + local faster-whisper STT is the working combination.
Direct writes to `config.yaml` are refused by the tool layer — use `hermes config set`.
