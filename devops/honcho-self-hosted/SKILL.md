---
name: honcho-self-hosted
description: Deploy and operate a self-hosted Honcho instance with Docker Compose. Covers config.toml + .env setup, OpenRouter LLM provider integration, tiktoken cache fix, deriver queue debugging, and common pitfalls.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [honcho, memory, self-hosted, docker, openrouter, deriver]
    related_skills: [docker-management, hermes-agent]
---

# Self-Hosted Honcho Deployment

Honcho is an AI memory infrastructure layer. Self-hosted deployment with Docker Compose + OpenRouter.

## Architecture

- **API server** — FastAPI, handles HTTP + Dialectic agent
- **Deriver worker** — queue consumer, processes messages into observations
- **Database** — PostgreSQL with pgvector
- **Cache** — Redis

## Quick Start

```bash
cd ~/honcho  # monorepo root (DO NOT use ~/honcho-self-hosted/ - missing Dockerfile)
docker compose up -d
docker compose logs -f api deriver
```

## Critical .env for OpenRouter

Every model config section needs **both** `OVERRIDES__BASE_URL` and `OVERRIDES__API_KEY`:

```env
LLM_OPENAI_API_KEY=sk-xxx
LLM_OPENAI_BASE_URL=https://openrouter.ai/api/v1

DERIVER_FLUSH_ENABLED=true
DERIVER_MODEL_CONFIG__OVERRIDES__BASE_URL=https://openrouter.ai/api/v1
DERIVER_MODEL_CONFIG__OVERRIDES__API_KEY=sk-xxx

# Repeat for all DIALECTIC_LEVELS (minimal/low/medium/high/max)
DIALECTIC_LEVELS__minimal__MODEL_CONFIG__OVERRIDES__BASE_URL=https://openrouter.ai/api/v1
DIALECTIC_LEVELS__minimal__MODEL_CONFIG__OVERRIDES__API_KEY=sk-xxx

EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL=https://openrouter.ai/api/v1
EMBEDDING_MODEL_CONFIG__OVERRIDES__API_KEY=sk-xxx
SUMMARY_MODEL_CONFIG__OVERRIDES__BASE_URL=https://openrouter.ai/api/v1
SUMMARY_MODEL_CONFIG__OVERRIDES__API_KEY=sk-xxx
DREAM_DEDUCTION_MODEL_CONFIG__OVERRIDES__BASE_URL=https://openrouter.ai/api/v1
DREAM_DEDUCTION_MODEL_CONFIG__OVERRIDES__API_KEY=sk-xxx
DREAM_INDUCTION_MODEL_CONFIG__OVERRIDES__BASE_URL=https://openrouter.ai/api/v1
DREAM_INDUCTION_MODEL_CONFIG__OVERRIDES__API_KEY=sk-xxx
```

## Pitfalls

### 1. Deriver crashes on startup (tiktoken)
Copy cached tokenizer from API container to host, mount writable:
```bash
docker cp honcho-api-1:/tmp/data-gym-cache/<hash> ~/.cache/tiktoken/<hash>
chmod 777 ~/.cache/tiktoken
# Mount in docker-compose: - ~/.cache/tiktoken:/data-gym-cache
# Env: TIKTOKEN_CACHE_DIR=*** DATA_GYM_CACHE_DIR=/data-gym-cache
```

### 2. Deriver not processing (FLUSH_ENABLED)
Set `DERIVER_FLUSH_ENABLED=true` to bypass batch threshold.

### 3. Port 8000 not accessible from WSL
Use `0.0.0.0:8000:8000` port binding. Recreate with `docker compose down && docker compose up -d`.

### 4. 401 from embedding client
Set `EMBEDDING_MODEL_CONFIG__OVERRIDES__BASE_URL` and `__API_KEY` explicitly.

### 5. Named volume with bind driver breaks on WSL
Use direct bind mounts instead.

### 6. Queue items stuck
Check `active_queue_sessions` table for orphaned locks: `TRUNCATE active_queue_sessions;`

## Verification

```bash
curl http://localhost:8000/health
curl http://localhost:8000/v3/workspaces/hermes/queue/status
docker logs honcho-deriver-1 --tail 30
docker exec honcho-database-1 psql -U honcho -d honcho -c "SELECT count(*) FROM collections;"
```

## File Locations

| File | Path |
|------|------|
| Monorepo | `~/honcho/` |
| Config | `~/honcho/config.toml` |
| Env | `~/honcho/.env` |
| Tiktoken cache | `~/.cache/tiktoken/` |
| Hermes config | `~/.hermes/honcho.json` |
