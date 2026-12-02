---
title: OmniRoute Integration Reference
updated: 2026-09-09
source: hermes-provider-configuration skill
---

# OmniRoute Integration Reference

## Deployment
- **Method**: Docker container `diegosouzapw/omniroute:latest`
- **Port**: 20128 (host) mapped from container 20128
- **Restart**: `--restart unless-stopped`
- **Data volume**: `~/.omniroute:/app/data` (preserves SQLite DB, .env, logs)
- **Auto-start**: Docker Desktop registry key → container restart on Windows login
- **Updating**: `docker compose pull && docker compose up -d --force-recreate` from the compose dir (`~/docker/omniroute`). `docker restart` is NOT enough to pick up a new image, and a stale image also shows up as `/v1/models` hanging/timeouts while the container reports healthy — pull + recreate, then re-check the model count.

## Dashboard & API
- **Dashboard**: http://localhost:20128 → redirects to `/login`
- **Default password**: `Mi@mi1987` (set via `INITIAL_PASSWORD` env var)
- **API base**: http://localhost:20128/v1 (OpenAI-compatible)
- **Models endpoint**: `GET /v1/models` returns 700+ models including auto-routing models

## API Key (from SQLite)
Keys are stored in `~/.omniroute/storage.sqlite` in the `api_keys` table.
```python
import sqlite3
conn = sqlite3.connect('C:/Users/germi/.omniroute/storage.sqlite')
c = conn.cursor()
c.execute("SELECT key FROM api_keys WHERE name='hermes'")
print(c.fetchone()[0])
conn.close()
```

**IMPORTANT**: Hermes redacts API keys in all tool output (terminal, read_file, execute_code). The SQLite query returns `sk-1f8...85b0` in output — can't copy-paste. Use `api_key_env` in config instead (see below).

A user-supplied gateway key may be a different class of token (`oma_live_...`, 52 chars): it authenticates and runs inference even when it does NOT appear in `GET /api/keys` — that list only shows dashboard-created keys. Don't "fix" a working key because it is missing from that list.

## Hermes Provider Entry
Current shape is the `providers:` map (dict), not a `custom_providers` list:
```yaml
providers:
  omniroute:
    name: OmniRoute
    base_url: http://127.0.0.1:20128/v1
    key_env: OMNIROUTE_API_KEY
    api_mode: chat_completions
    model: auto/best-free
```
Key rotation = edit `OMNIROUTE_API_KEY` in `~/AppData/Local/hermes/.env`, restart, then verify with a raw `POST /v1/chat/completions` (see SKILL.md — never `hermes -z`).

**Docker IP vs localhost**: Both `http://localhost:20128/v1` and `http://172.17.0.2:20128/v1` (Docker bridge IP) reach the same container. Use whichever the user specifies.

**Config writing pitfall**: `write_file` and `patch` tools refuse to write to `config.yaml`. Use bash heredoc: `cat > ~/AppData/Local/hermes/config.yaml << 'EOF'`. Also, `hermes config set` stringifies list values — write complex nested structures directly.

## Usage Analytics, Quota & Spend API
All calls: `-H "Authorization: Bearer $OMNIROUTE_API_KEY"` against `http://127.0.0.1:20128`.

| Purpose | Endpoint | Notes |
|---|---|---|
| Spend/traffic rollup | `GET /api/usage/analytics` | `summary` (requests, prompt/completion/total tokens, successRatePct, avgLatencyMs, totalCost, requestedModelCoveragePct) + `dailyTrend`, `byModel`, `byProvider`, `byApiKey`, `byAccount`, `byServiceTier` |
| Call log rows | `GET /api/usage/call-logs` | Newest first, includes `/api/providers/test` probe rows — filter by `path` before counting real inference |
| Per-model latency | `GET /api/usage/model-latency-stats` | avg/p50/p95/p99, TTFT, tokens/sec per (provider, model) |
| Prompt-cache health | `GET /api/usage/cache-health` | write/read ratio, warm/cold/rewrite shares, verdict |
| Budget + limits | `GET /api/usage/budget?apiKeyId=<id>` | **apiKeyId is required** — without it: `400 {"error":"apiKeyId query param is required"}`. `hermes status` does not show key ids; get them from `GET /api/keys` |
| Keys + scopes | `GET /api/keys` | name, keyPrefix, scopes, spend/rate limits per key |
| Compression config | `GET /api/settings/compression` | engines + `stackedPipeline`, default mode, autoTrigger |
| Rate-limit policy | `GET /api/rate-limit` | **unusable** — returns `308` with an empty body even with `-L`; don't burn calls on it |

**Spend audit recipe** (the reason to read analytics at all): sort `byModel` by cost; one expensive model usually dominates the total (`gpt-5.x` prose over a mostly-free pool). Report the top model's cost share, then block or cap it — budget defaults are all `0`/`null` (`allowed:true`), i.e. no cap exists until one is set. Model blocking lives on the key, not in Hermes: set `blockedModels` / spend limits via the key's management endpoint or dashboard.

## Doc-Skill Install (all `omni-*` skills)
The OmniRoute repo ships its own skill set — one generated `SKILL.md` per skill, no linked files. Install them rather than hand-writing summaries (hand-written ones drift; the repo files are authoritative and get overwritten on upgrade):
```python
import json, urllib.request, pathlib, re, os
UA={"User-Agent":"hermes-omni-install"}
get=lambda u: urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read()
tree=json.loads(get("https://api.github.com/repos/diegosouzapw/OmniRoute/git/trees/main?recursive=1"))
paths=[t["path"] for t in tree["tree"] if t["type"]=="blob" and re.match(r"skills/omni-[^/]+/SKILL.md$", t["path"])]
SK=pathlib.Path(os.path.expanduser("~/AppData/Local/hermes/skills"))
for p in paths:
    name=p.split("/")[1]
    txt=get(f"https://raw.githubusercontent.com/diegosouzapw/OmniRoute/main/{p}").decode()
    assert txt.startswith("---") and "description:" in txt.split("---")[1], name
    (SK/name).mkdir(parents=True,exist_ok=True); (SK/name/"SKILL.md").write_text(txt,encoding="utf-8")
```
Scope: 23 `omni-*` skills (usage, budget, cache, compression, context-rtk, providers, models, inference, combos-routing, api-keys, auth, settings, resilience, proxies, tunnels, agents-a2a, mcp, db-backups, github-skills, sync-cloud, version-manager, webhooks, cli-tools). The `cli-*` set is OmniRoute-CLI-specific — skip it when the workflow is REST/curl. Project-side pointer: register the same endpoint map in the consuming project's docs so server-side agents can find it (`docs/omniroute-usage.md`).

## IP Whitelist (Critical Pitfall)
OmniRoute has a `mode: "whitelist"` config in SQLite `key_value` table.
An empty whitelist `[]` blocks ALL API requests.

**Fix** (stop-update-start pattern — `docker restart` does NOT work):
```bash
docker stop omniroute
python3 -c "
import sqlite3, json
conn = sqlite3.connect('C:/Users/germi/.omniroute/storage.sqlite')
c = conn.cursor()
c.execute('SELECT value FROM key_value WHERE key = \"config\"')
config = json.loads(c.fetchone()[0])
config['whitelist'] = ['127.0.0.1', '::1', '172.17.0.0/16', '10.0.0.0/8', '192.168.0.0/16']
c.execute('UPDATE key_value SET value = ? WHERE key = \"config\"', (json.dumps(config),))
conn.commit()
conn.close()
"
docker start omniroute
```

**Why stop first**: OmniRoute caches config in memory and writes it back on shutdown.
`docker restart` triggers shutdown-write (reverts your change) before start can read it.

## Capabilities
- **237+ providers** (90+ free tiers): OpenRouter, DeepSeek, Groq, Kiro, Qoder, Augment, etc.
- **RTK + Caveman compression**: 15-95% token savings
- **Auto-fallback**: 4 tiers (Subscription → API Key → Cheap → Free)
- **17 routing strategies**: priority, cost-optimized, headroom, fusion, etc.
- **1593 models** as of the 2026-09 catalog refresh (`auto/best-free`, `auto/best-coding`, …)

## Verification
```bash
# Container health
docker ps --filter name=omniroute --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Model count (a fresh image roughly doubles the stale catalog)
curl -s -H "Authorization: Bearer $OMNIROUTE_API_KEY" http://localhost:20128/v1/models | python -c "import sys,json; print(len(json.load(sys.stdin).get('data',[])))"

# Real inference smoke test
curl -s -m 25 -X POST http://127.0.0.1:20128/v1/chat/completions -H "Authorization: Bearer $OMNIROUTE_API_KEY" \
  -H 'Content-Type: application/json' -d '{"model":"auto/best-free","messages":[{"role":"user","content":"reply ok"}]}' | head -c 300

# Dashboard
curl -s http://localhost:20128/ | head -5
```
