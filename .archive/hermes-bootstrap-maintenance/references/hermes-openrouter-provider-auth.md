# Hermes OpenRouter provider auth

Session: 2026-07-04. Symptom: user cannot switch to OpenRouter models; MoA/delegation fail.

## Root cause

- `provider: openai` is **not** registered in Hermes 3.x `resolve_provider` → `AuthError: Unknown provider 'openai'`.
- Legacy `config.yaml` used `provider: openai` with OpenRouter **model slugs** (`deepseek/deepseek-v4-flash`, `qwen/qwen3-coder:free`, `xiaomi/mimo-v2.5-pro`).
- **Not** the same as `openai-api` (OpenAI-compatible HTTP client) or `openai-codex`.

## Fix (config)

Use CLI — `patch` / `write_file` refuse `config.yaml`:

```bash
hermes config set model.provider openrouter
hermes config set model.default deepseek/deepseek-v4-flash
hermes config set model.base_url ''
hermes config set delegation.provider openrouter
```

MoA `reference_models` / `aggregator`: change each slot `provider: openai` → `openrouter`.

Fallbacks: remove dead ids — `openrouter/owl-alpha` returns HTTP 404 from OpenRouter API. Use `deepseek/deepseek-v4-flash` or `xiaomi/mimo-v2.5`.

## Fix (code, durable)

`hermes-agent/hermes_cli/auth.py` and `agent/auxiliary_client.py`: alias `"openai": "openrouter"` in provider alias maps (legacy YAML). **Restart gateway** after editing.

## Verify

```bash
hermes config check   # OPENROUTER_API_KEY: ✓
hermes-agent/venv/Scripts/python.exe skills/devops/hermes-bootstrap-maintenance/scripts/probe_openrouter_runtime.py
```

Expected: `openrouter` and `openai` (with alias) resolve to `https://openrouter.ai/api/v1` with key prefix `sk-or-v1`; chat smoke prints `OR_OK`.

## Routing modes

| Mode | model.provider | model.base_url | Key |
|------|----------------|----------------|-----|
| Direct OpenRouter | `openrouter` | `''` | `OPENROUTER_API_KEY` |
| Headroom proxy | `openai-api` | `http://localhost:8787/v1` | `OPENROUTER_API_KEY` (proxy + Hermes pool) |
| xAI OAuth (default) | `xai-oauth` | `https://api.x.ai/v1` | OAuth, not OR |

**Supersedes** old advice to use `provider: openai` + duplicate `OPENAI_API_KEY` for OpenRouter bypass.

## Headroom

Docker: `HEADROOM_BACKEND=openrouter`, `OPENROUTER_API_KEY` in container env. Hermes profile (e.g. cloudforge) uses `openai-api` + `localhost:8787` — not `provider: openai`.