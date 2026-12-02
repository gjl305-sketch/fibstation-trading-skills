# Headroom Proxy Cleanup Pattern

## Context
Headroom.ai was a context compression proxy running on port 8787. Purged2026-07-05. Stale references surfaced2026-07-10 in Codex CLI (stream disconnected error).

## Where references hid
1. `~/.bashrc` lines 9-13: `export ANTHROPIC_BASE_URL=http://localhost:8787` and `export OPENAI_BASE_URL=http://localhost:8787/v1`
2. `~/.codex/config.toml` top lines: `model_provider = "headroom"` + `openai_base_url = "http://127.0.0.1:8787/v1"` (auto-injected by `headroom wrap codex`)

## Fix applied
- Removed Headroom section from `.bashrc` (5 lines)
- Removed Headroom block from `.codex/config.toml` (4 lines)
- Verified with `bash --noprofile --norc -c 'env | grep 8787'`

## Key lesson
`headroom wrap codex` auto-injected config into `config.toml` — not covered by standard MCP cleanup sweep. Application-specific configs (`.codex/`, `.claude/`, `.config/`) need explicit checks during proxy/service removal.

## Verification command
```bash
# Check if stale env vars survive in new shells
bash --noprofile --norc -c 'env | grep 8787'

# Find any remaining references
grep -rn "8787\|headroom" ~/.bashrc ~/.bash_profile ~/.codex/config.toml ~/.config/ 2>/dev/null
```
