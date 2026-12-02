---
name: openmontage-video-production
description: Use when user mentions OpenMontage to create videos.
version: 1.0.0
metadata:
  hermes:
    tags: [creative, video, openmontage, hyperframes, gsap]
    category: creative
    requires_toolsets: [terminal]
---

# OpenMontage Video Production

OpenMontage is an instruction-driven video production system at `C:\Users\germi\OpenMontage`. The AI agent IS the intelligence — it reads pipeline manifests + stage director skills + meta skills, then drives the pipeline using Python tools.

## When to Use

- User says "use open montage", "create a video with openmontage", or references the OpenMontage repo
- User pastes a script/concept and wants it turned into a rendered video using OpenMontage
- User asks to produce, render, or compose a video and OpenMontage is available on the machine

## Architecture

```
Agent reads pipeline manifest (YAML) → reads stage director skill (MD)
→ uses tools (Python BaseTool subclasses) → self-reviews (meta skill)
→ checkpoints (Python utility) → presents to human for approval
```

**Python = tools + persistence.** No orchestration logic in Python code. The agent makes creative decisions guided by instructions.

## Key Paths

| Path | Purpose |
|------|---------|
| `C:\Users\germi\OpenMontage\AGENT_GUIDE.md` | Mandatory first read — routing rules, pipeline contract |
| `C:\Users\germi\OpenMontage\PROJECT_CONTEXT.md` | Architecture, key files, conventions |
| `C:\Users\germi\OpenMontage\pipeline_defs/` | All pipeline manifests (YAML) |
| `C:\Users\germi\OpenMontage\skills/` | Stage director + meta skills |
| `C:\Users\germi\OpenMontage\tools/` | Python BaseTool subclasses (tool registry) |
| `C:\Users\germi\OpenMontage\remotion-composer/src/components/` | Remotion scene components (TextCard, CalloutBox, etc.) |
| `C:\Users\germi\OpenMontage\remotion-composer/src/Explainer.tsx` | Main Explainer composition |
| `C:\Users\germi\OpenMontage\projects/<name>/` | Output projects (artifacts, assets, renders) |

## Available Pipelines

| Pipeline | YAML | Use When |
|----------|------|----------|
| animated-explainer | `animated-explainer.yaml` | Generated explainer from topic — research-first, narration, visuals, music |
| animation | `animation.yaml` | **Kinetic typography, motion graphics, character dialogue** — text-heavy videos with voiceover or dual-character dialogue. Supports `audio_architecture: character_dialogue` mode. Best for comedy sketches, conversations, debates. Routes naturally to HyperFrames. |
| cinematic | `cinematic.yaml` | Cinematic trailer with video gen |
| documentary-montage | `documentary-montage.yaml` | Stock footage montage (Adam Curtis style) |
| talking-head | `talking-head.yaml` | Avatar/lip-sync presenter |
| hybrid | `hybrid.yaml` | Mixed source + generated |
| clip-factory | `clip-factory.yaml` | Turn long video into short clips |

## Procedure

### 1. Read AGENT_GUIDE.md first

This is mandatory. It contains routing rules that determine your first action. Skipping it causes wrong actions.

### 2. Run Preflight Discovery

Before anything creative, discover what tools are available on THIS machine:

```python
from tools.tool_registry import registry
import json
registry.discover()
menu = registry.provider_menu()
for cat, data in menu.items():
    avail = [t['name'] for t in data.get('available', [])]
    unavail = [t['name'] for t in data.get('unavailable', [])]
    print(f'{cat}: available={avail}, unavailable={unavail}')
```

Run from the OpenMontage root. This tells you exactly which providers, tools, and runtimes are configured.

### 3. Survey ALL available tools before committing to a render path

**CRITICAL:** Do not assume a runtime is unavailable without checking. Before choosing HyperFrames vs Remotion vs FFmpeg:

1. Check `remotion-composer/node_modules/` — does it exist? If yes, Remotion is available.
2. Check `remotion-composer/src/components/` — what scene types already exist?
3. Check `tools/` — what tool categories exist? (`audio/`, `video/`, `graphics/`, etc.)
4. Run `npx hyperframes doctor` to verify HyperFrames runtime health.
5. Check `video_compose.get_info()["render_engines"]` for the runtime availability matrix.

The user may point you to tools you missed. Always survey the full inventory before committing.

### 4. Identify the Pipeline

Match the user's request to a pipeline in `pipeline_defs/`. If unclear, ask.

### 5. Read the Pipeline Manifest

Read `pipeline_defs/<pipeline>.yaml` — know the stages, tools, and quality gates.

### 6. Execute Stage by Stage

For EACH stage:
1. Read the stage director skill (`skills/pipelines/<pipeline>/<stage>-director.md`) BEFORE doing any work.
2. Read Layer 3 skills before calling tools (`.agents/skills/` for provider-specific guidance).
3. Present decisions before executing paid/consequential calls.
4. Checkpoint after each stage.

### 7. Choose Composition Runtime

When both Remotion and HyperFrames are available, PRESENT BOTH to the user:
- **Remotion**: React-based, good for text cards, stat cards, charts, captions, TalkingHead avatar
- **HyperFrames**: HTML/CSS/GSAP, good for kinetic typography, product promos, motion graphics

If only one is available, proceed but say so explicitly.

### 8. Author the Composition (HyperFrames path)

When `render_runtime = "hyperframes"`:

1. Create workspace: `projects/<name>/hyperframes/index.html`
2. Follow the HyperFrames composition contract (see [references/hyperframes-authoring.md](references/hyperframes-authoring.md))
3. Lint: `npx hyperframes lint .`
4. Validate: `npx hyperframes check .` (or `npx hyperframes validate .` in older versions)
5. Render: `npx hyperframes render . -o ../renders/<name>.mp4 -q standard`

### 9. Author the Composition (Remotion path)

When `render_runtime = "remotion"`:

1. Install deps if needed: `cd remotion-composer && npm install`
2. Compose using existing components from `src/components/`
3. Build: `npx remotion render src/index.tsx Explainer out/video.mp4`

### 10. Verify the Output

```bash
ffprobe -v error -show_format -show_streams "C:/Users/germi/OpenMontage/projects/<name>/renders/<name>.mp4"
ls -la "C:/Users/germi/OpenMontage/projects/<name>/renders/<name>.mp4"
```

### 11. Add Audio — TTS + Music

After rendering the silent video, add TTS narration and background music. The animation pipeline's `audio_architecture: character_dialogue` mode supports two-character dialogue.

**Two approaches:**

#### A. Cloudflare Workers AI TTS (free, no API key setup)

If you have Cloudflare credentials in the Hermes `.env`, source them into the OpenMontage `.env`:

```bash
python -c "
import shutil
src = r'C:\Users\germi\AppData\Local\hermes\.env'
dst = r'C:\Users\germi\OpenMontage\.env'
wanted = {'FAL_KEY','OPENAI_API_KEY','ELEVENLABS_API_KEY','GOOGLE_API_KEY',
          'GOOGLE_AI_STUDIO_API_KEY','CLOUDFLARE_API_TOKEN','CLOUDFLARE_ACCOUNT_ID',
          'CLOUDFLARE_AI_BASE_URL'}
with open(src, 'r') as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith('#'): continue
        if '=' in line:
            k, v = line.split('=', 1)
            if k.strip() in wanted and v.strip():
                lines_out.append(f'{k.strip()}={v.strip().strip(chr(34)).strip(chr(39))}')
with open(dst, 'w') as f:
    f.write('\n'.join(lines_out) + '\n')
"
```

Then use `inworld/tts-2` via Cloudflare Workers AI (see [references/cloudflare-tts.md](references/cloudflare-tts.md) for the full workflow — API format, voice list, Python download pattern). A re-runnable script is at [scripts/generate-tts-audio.py](scripts/generate-tts-audio.py) — edit the `DIALOGUE` array and run it to generate all TTS files in batch.

**Character dialogue workflow:**
1. Assign a voice to each character (e.g. Driver = `Dennis`, Passenger = `Ethan`)
2. Generate separate TTS for each dialogue line timed to its timestamp
3. Download all files to `audio/` directory
4. Composite onto the video using FFmpeg (see [references/ffmpeg-audio-composite.md](references/ffmpeg-audio-composite.md))

#### B. OpenMontage TTS tools (OpenAI, ElevenLabs, Google)

If you have the corresponding API keys set, the `tts_selector` tool auto-discovers available TTS providers. Run preflight to see what's available, then use the `tts_selector` tool.

### 12. Composite Audio with FFmpeg

Use the `adelay` + `amix` pattern to sync multiple TTS clips at their timestamps:

```bash
ffmpeg -y -i video.mp4 -i tts_01.mp3 -i tts_02.mp3 ... \
  -filter_complex "[1:a]adelay=5200|5200,apad[t0];[2:a]adelay=5600|5600,apad[t1];...;[t0][t1]...[tN]amix=inputs=N:duration=first:dropout_transition=2[aout]" \
  -map 0:v -map "[aout]" -c:v libx264 -preset medium -crf 18 -c:a aac -b:a 192k -shortest output.mp4
```

See [references/ffmpeg-audio-composite.md](references/ffmpeg-audio-composite.md) for the full Python template and pitfalls.

## Pitfalls

- **Don't skip AGENT_GUIDE.md** — it has routing rules that determine your first action. Skipping it causes wrong actions.
- **Don't write ad-hoc Python to call tools directly** — the intelligence is in the skills, not in improvised code. Read the stage director skill before using any tool.
- **Don't assume no API keys = no video** — zero-key tier can still produce videos via HyperFrames (HTML/CSS/GSAP) or FFmpeg. No image gen or TTS, but kinetic typography and motion graphics work fine.
- **Don't commit to a render path before surveying all tools** — check `remotion-composer/src/components/`, `tools/`, and run `registry.discover()` first. The user may know about tools you haven't checked. This was a user correction: the user pointed out that `remotion-composer` and `tools/` directories have plenty of tools that were initially overlooked.
- **Remotion node_modules not installed** — common state. Run `cd remotion-composer && npm install` to enable Remotion. Until then, HyperFrames or FFmpeg are the only options.
- **HyperFrames lint errors** — see [references/hyperframes-authoring.md](references/hyperframes-authoring.md) for the four most common lint errors and their fixes (root missing data-start, gsap exit missing hard kill, overlapping tweens, and gsap.from opacity noop).
- **WCAG contrast warnings** — decorative text (timestamps, muted labels) often fails 4.5:1 minimum. Bump low-contrast grays (`#484f58` → `#6e7681`). See [references/hyperframes-authoring.md](references/hyperframes-authoring.md) → "WCAG Contrast Warnings".
- **Low-memory render kills** — when `hyperframes doctor` shows <2GB available RAM, long renders (90s+ = 2700+ frames) may get SIGTERM'd. Retry with `--quiet`, close apps, or use `-q draft` for iteration. See [references/hyperframes-authoring.md](references/hyperframes-authoring.md) → "Low-Memory Render Issues".
- **`npx hyperframes validate` is deprecated** — use `npx hyperframes check` in HyperFrames 0.7.72+.
- **Low memory warning from `hyperframes doctor`** — renders may fail if available RAM < 2GB. Close other apps. The doctor reports total vs available memory.
- **Google Fonts `@import` lint warning** — acceptable. The producer resolves Google Fonts during compile/render. No action needed.

## Zero-Key Tier Capabilities

Even with no API keys configured (no `.env` file), OpenMontage can produce:
- Kinetic typography videos (HTML/CSS/GSAP via HyperFrames)
- Motion graphics (GSAP animations, text reveals, thought bubbles)
- FFmpeg concat/trim/stitch
- Pixabay music search (free)
- Subtitle generation
- Diagram generation
- Screen capture
- HyperFrames composition (HTML to MP4)

Cannot do without keys:
- AI image generation (needs FAL/Google/OpenAI/etc.)
- AI video generation (needs Veo/Kling/etc.)
- TTS narration (needs ElevenLabs/OpenAI/Google/etc.)
- Music generation (needs Suno/Google/etc.)

## Templates

- [split-screen-dialogue.html](templates/split-screen-dialogue.html) — Two-character kinetic typography composition with split-screen panels, thought bubbles, particles, scene flashes, and GSAP entrance animations. Copy and modify for any dialogue-driven video (comedy sketches, conversations, debates). Includes the `overwrite: "auto"` pattern and `data-start="0"` root attribute that lint requires.

## References

- [hyperframes-authoring.md](references/hyperframes-authoring.md) — HyperFrames composition contract, data attributes, GSAP timeline rules, and the 4 most common lint errors with fixes
- [cloudflare-tts.md](references/cloudflare-tts.md) — Cloudflare Workers AI TTS workflow: `inworld/tts-2` API format, available voices, character dialogue setup, Python download pattern
- [ffmpeg-audio-composite.md](references/ffmpeg-audio-composite.md) — Multi-track audio compositing with FFmpeg: `adelay` + `amix` pattern for syncing N dialogue clips at different timestamps
- [pixabay-music.md](references/pixabay-music.md) — Free background music via Pixabay: API key setup, using the OpenMontage `pixabay_music` tool, and fallback patterns