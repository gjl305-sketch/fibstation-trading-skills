# Agent Coverage Pattern — Cross-Cutting Skill Deployment

When a skill applies to ALL agents (browser, caveman, caveman-compress, etc.),
the deployment target is **11 files**, not just 1:

## All 4 prefill_boot.md files
1. `~/.hermes/prefill_boot.md` — main boot (referenced by all 6 profiles)
2. `~/.hermes/shared/universal/prefill_boot.md` — shared contract
3. `~/.hermes/profiles/hermes-trading/prefill_boot.md`
4. `~/.hermes/profiles/cloudforge/prefill_boot.md`

Note: all 6 profiles reference #1 via `prefill_messages_file` in config.yaml.
Files #2-4 exist independently and must also be updated.

## All 7 agent personal.md files
| Agent | Path | Notes |
|-------|------|-------|
| hermes (CLI) | `~/.hermes/agents/hermes/personal.md` | Main orchestrator |
| hermes-trading | `~/.hermes/agents/hermes-trading/personal.md` | Alpaca bot |
| cloudforge | `~/.hermes/agents/cloudforge/personal.md` | Scheduler |
| jarvis | `~/.hermes/agents/jarvis/personal.md` | Voice agent |
| alpaca-crypto | `~/.hermes/agents/alpaca-crypto/personal.md` | Crypto trading |
| moomoo-stocks | `~/.hermes/agents/moomoo-stocks/personal.md` | Moomoo equity |
| moomoo-crypto | `~/.hermes/agents/moomoo-crypto/personal.md` | Moomoo crypto |

## Verification command
```bash
# Check all personal.md have the skill mentioned
grep "browser" ~/.hermes/agents/*/personal.md
grep "caveman" ~/.hermes/agents/*/personal.md

# Check stale references are gone (e.g. headroom)
grep -rn "headroom" ~/.hermes/agents/  # should return nothing
```

## Common failure mode
Editing only `prefill_boot.md` and skipping agent personal.md files.
The 3 profiles without standalone prefill_boot files (alpaca-crypto, jarvis, moomoo)
inherit skills from the main boot, but their personal.md files may still reference
stale infrastructure or omit new skills.
