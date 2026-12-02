# Voice / speech setup (TTS + STT)

Use when enabling or repairing voice chat, auto-TTS on gateway platforms, or
routing TTS through an OpenAI-compatible endpoint.

## Verify before changing config

Most "voice not working" reports are missing credentials, not missing features.
The gateway already transcribes voice notes and auto-replies in voice when
`voice.auto_tts: true` (default `auto_tts_mode: all` means text messages get voice
replies too). Check before writing anything:

- STT: `stt.enabled`, an installed local backend (`faster-whisper`), or a cloud key.
- TTS: call `text_to_speech` with a short sentence.
- Gateway: `hermes gateway status` (a restart shows a new PID).

**Never claim a TTS/STT path works from config alone.** Generate a clip, then
transcribe that same clip back — a round trip proves both paths. On a machine
with no ML GPU, local Whisper (`base`) is the correct STT choice; it needs no key.

## Free OpenRouter speech models (TTS-only)

The default `/api/v1/models` list omits speech models. Discover with:

```
GET https://openrouter.ai/api/v1/models?output_modalities=speech
Authorization: Bearer $OPENROUTER_API_KEY
```

Each result carries `supported_voices` and `pricing`. A `:free` suffix means zero
price with rate limits.

Call the speech endpoint, not chat/completions:

```
POST https://openrouter.ai/api/v1/audio/speech
{"model":"<free-tts-model-id>",
 "input":"...","voice":"<voice-id>","response_format":"pcm"}
```

Rules learned the hard way:
- Passing a TTS model to `/chat/completions` returns an explicit error naming the
  correct endpoint — follow it.
- `voice` is required unless `input_references` carries a reference recording;
  `"default"` is not a valid voice. Use an ID from `supported_voices`.
- Provider format constraints are strict (HeyGen free: `pcm` only, 44.1 kHz mono
  16-bit). Requesting an unsupported format gets a 400.
- Raw PCM must be wrapped in a WAV header before the gateway can deliver it as an
  Ogg/Opus voice bubble.

## Wiring it into Hermes

Use the CLI — `config.yaml` is protected and the file tools refuse to write it:

```bash
hermes config set tts.provider openai
hermes config set tts.openai.base_url https://openrouter.ai/api/v1
hermes config set tts.openai.model   <free-tts-model-id>
hermes config set tts.openai.voice   <voice-id>
hermes config set tts.openai.api_key <OPENROUTER_API_KEY>
hermes config set tts.openai.response_format pcm --force
```

The OpenAI TTS backend reads `tts.openai.base_url` / `api_key` from config and
uses the OpenAI SDK, so any OpenAI-compatible speech endpoint works. Unknown keys
save with a warning; `--force` silences it. `hermes config get tts.openai` confirms
the resolved values.

### PCM-only backends need a source patch

The stock OpenAI TTS path chooses `response_format` from the output extension
(`.ogg` -> opus, else mp3) and streams bytes straight to file — it cannot serve a
pcm-only backend. Minimal fix in `tools/tts_tool_openai.py`:

1. Import `_wrap_pcm_as_wav` and `_write_wav_bytes_as` from
   `tools.tts_tool_delivery` (both already exist there).
2. Let config override the requested format:
   `fmt = oai_config.get("response_format") or _tts_response_format_from_path(output_path)`.
3. When `fmt == "pcm"`, wrap the response bytes with
   `_wrap_pcm_as_wav(response.content, 44100)` and pass through
   `_write_wav_bytes_as(..., output_path)`; otherwise keep `stream_to_file`.

`_write_wav_bytes_as` already ffmpeg-converts WAV to Ogg/Opus for Telegram.

## Restart discipline

The gateway caches imported Python modules for its lifetime. A source patch is not
live until the gateway restarts — verify in a fresh `python -c` subprocess first
so you know the patch itself is good, then restart. Config-only changes also need
a restart for the running gateway.

Restarting from inside the gateway is refused (SIGTERM propagates to the child
process and kills the command). Launch a separate OS process:

```bash
# Windows
powershell -NoProfile -Command "Start-Process -FilePath 'hermes' -ArgumentList 'gateway','restart','--yes' -WindowStyle Hidden -PassThru"
```

`--yes` is required when the CLI reports live sessions that would be interrupted.
Treat a restart as the LAST action of a turn: it kills the in-flight turn and its
tool calls. Stage everything first.
