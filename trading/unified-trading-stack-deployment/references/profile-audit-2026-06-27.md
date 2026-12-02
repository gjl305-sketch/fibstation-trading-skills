# Profile Config Audit — 2026-06-27 Session

## What Was Found

A systematic audit of all 4 trading agent profiles revealed 3 of 4 had missing critical config:

| Profile | Missing | Severity | Fix |
|---------|---------|----------|-----|
| moomoo | ruflo MCP, prefill_messages_file | HIGH | Added both |
| alpaca-crypto | ruflo MCP, prefill_messages_file, Telegram token placeholder | HIGH | Added ruflo + prefill; token still needs @BotFather |
| cloudforge | base_url pointed to openrouter.ai (bypassed Headroom) | HIGH | Changed to localhost:8787/v1 |
| hermes-trading | Nothing | OK | Already correctly configured |

## Root Cause

`hermes profile create` generates a bare skeleton with:
- No `mcp_servers` section at all
- No `prefill_messages_file`
- Default `base_url: ''` (which inherits `openrouter.ai` default)

Every new profile for trading MUST be manually augmented with:
1. ruflo MCP server (`{command: "ruflo", args: ["mcp", "start"]}`)
2. `prefill_messages_file: C:/Users/germi/AppData/Local/hermes/prefill_boot.md`
3. `model.base_url: http://localhost:8787/v1` (Headroom proxy)
4. Telegram bot token if the agent needs alert delivery

## Fix Pattern

Profile configs under `profiles/<name>/config.yaml` are NOT protected by the security guardrail that blocks edits to the root `config.yaml`. Use `write_file` to replace the entire profile config with the correct content.

```python
# Safe to use write_file on profile configs (unlike root config.yaml)
write_file(path="profiles/moomoo/config.yaml", content="...")
```

## Verification

After fixing each profile:
1. `skills_list` to confirm the profile is recognized
2. Force-run `cronjob action=list` to verify no errors
3. For cloudforge specifically: check `base_url` contains `localhost:8787` not `openrouter.ai`

## Non-Windows Environments (if applicable)

On Linux/macOS, `hermes profile create` generates a different skeleton. Check for the same omissions: ruflo MCP, prefill, Headroom base_url. The root cause (minimal skeleton from profile create) is Hermes-wide, not Windows-specific.
