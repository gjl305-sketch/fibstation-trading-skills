---
name: pipecat-voice-agents
description: Build and deploy real-time voice agents with Pipecat CLI.
version: 0.1.0
author: Hermes
platforms: [macos, linux, windows]
metadata:
  hermes.tags: [Pipecat, Voice, Agents, Claude-Code, Telephony]
---

# Pipecat Voice Agents

Build real-time voice and telephony AI agents using the `pc` CLI (pipecat-ai). Scaffold projects, configure STT→LLM→TTS pipelines or realtime speech-to-speech, and deploy to Pipecat Cloud. Does not manage agent runtime or conversation logic — that's the Pipecat framework itself.

## When to Use

- User wants to scaffold a voice/telephony bot project
- User asks to deploy an agent to Pipecat Cloud
- User wants to add STT, LLM, TTS, or realtime services to a pipeline
- User mentions Pipecat cloud build, secrets, or `pcc-deploy.toml`

## Prerequisites

Install Pipecat CLI (once, global):

```
uv tool install "pipecat-ai[cli]"
```

This provides two executables: `pc` (main CLI) and `pipecat` (entry point).

Verify: `pc --version` (pipecat-ai v1.4.0 as of 2026-06-29).

API keys needed per service chosen (Deepgram, OpenAI, Cartesia, ElevenLabs, etc.).

## How to Run

All commands invoked through the `terminal` tool. Use `timeout=600` for deploy/build steps.

## Quick Reference

| Goal | Command |
|------|---------|
| Scaffold project | `pc init --name NAME --bot-type web|telephony --transport X --mode cascade|realtime --stt S --llm L --tts T --output DIR` |
| List valid options | `pc init --list-options` |
| Deploy to Pipecat Cloud | `pc cloud deploy --force` |
| Build & push Docker | `pc cloud docker build-push --force` |
| Set secrets | `pc cloud secrets set SET_NAME --file .env --skip` |
| Check auth | `pc cloud auth whoami` |
| Login to Pipecat Cloud | `pc cloud auth login --headless` |
| View agent logs | `pc cloud agent logs AGENT_NAME` |
| View build logs | `pc cloud build logs BUILD_ID` |

## Procedure

### 1. Scaffolding a New Agent

Before asking the user any service questions, run `pc init --list-options` to get valid values for bot_type, transports, stt, lts, tts, realtime, and video. Use those values — do not hardcode service names.

Walk the user through these choices (use `clarify` tool for multiple-choice, text prompt for long lists):

1. **Project name** — becomes directory name
2. **Bot type**: `web` (browser/mobile) or `telephony` (phone)
3. **Client framework** (web only): `react`, `vanilla`, or `none`. If react: `vite` or `nextjs`.
4. **Transport**: show full list from `--list-options` filtered by bot type. Multiple `--transport` flags allowed (e.g. for local testing alongside telephony).
5. **Pipeline mode**: `cascade` (STT→LLM→TTS) or `realtime` (speech-to-speech)
6. **AI services** (cascade = STT + LLM + TTS; realtime = single model): show options as numbered list
7. **Features**: recording, transcription, video avatar, video input/output, observability (all default off)
8. **Deployment**: generate Pipecat Cloud files (Dockerfile, `pcc-deploy.toml`)? If yes, ask about Krisp noise cancellation.

After collecting answers, show summary and confirm. Then run:

```
pc init --name NAME --bot-type TYPE --transport T --mode MODE --stt S --llm L --tts T [--client-framework F] [--client-server S] [--deploy-to-cloud] [feature flags] --output DIR
```

On success: instruct user to `cd DIR/server`, copy `.env.example` to `.env`, add API keys, and run.

### 2. Deploying to Pipecat Cloud

Prerequisites:
- `pc --version` succeeds
- `pc cloud auth whoami` succeeds (otherwise `pc cloud auth login --headless` as background task, share URL + code with browser)
- `pcc-deploy.toml` exists (read with `read_file`, show config summary)

Ask deployment method: **Cloud Build** (recommended, no local Docker) or **Self-managed image**.

**Cloud Build path:**
1. Verify `Dockerfile` exists in build context. If it uses `uv`, check `uv.lock` exists — if missing/stale run `uv lock`.
2. Secrets: if user has `.env`, run `pc cloud secrets set SET_NAME --file ENV_PATH --skip`
3. Deploy from config dir: `pc cloud deploy --force` (timeout 10+ min)

**Self-managed image path:**
1. Docker daemon running (`docker info`) and `docker login` succeeds
2. Secrets same as above
3. `pc cloud docker build-push --force` (use `--force` to skip prompts, timeout 5+ min)
4. `pc cloud deploy --force` (timeout 5+ min)

On timeout without error: check status via `pc cloud build logs` or `pc cloud agent logs`.

### 3. Voice Conversation (Pipecat MCP Server)

For starting interactive voice sessions via Pipecat MCP server:

1. Print connection info to terminal (playground/Daily/phone options)
2. Initialize voice agent → greet user → listen
3. For tasks: `speak()` acknowledgment, work in steps with `speak()` progress updates, `speak()` result, then `listen()`
4. For simple chat: `speak()` + `listen()` immediately
5. On end: confirm with user, `speak()` goodbye, then `stop()`

Key rule: `listen()` means "ready for user input" — never call mid-task.

## Pitfalls

- `--list-options` is the source of truth for valid services — values change, do not hardcode.
- All `pc cloud` commands must run from the directory containing `pcc-deploy.toml`. Use `cd <dir> && pc cloud ...`.
- Interactive prompts block in non-terminal contexts — always use `--force` with deploy/build-push.
- Cloud build has 500MB context limit — use `.dockerignore` for large files.
- `uv.lock` must exist and be current for cloud builds (remote runner cannot generate it).
- First connection may be slow — models download on first user connect.

## Verification

After install: run `pc --version` through `terminal` — expect version output, exit 0.

After project scaffold: confirm generated directory contains `server/` folder and `Dockerfile`.

After deploy: run `pc cloud auth whoami` and check agent status.
