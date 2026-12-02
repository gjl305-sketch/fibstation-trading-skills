# Skills Consolidation Pattern — Single Source of Truth

**Session:** 2026-06-28
**Related to:** Multi-agent universal communication system (shared-notes.md, agents/, prefill_boot.md §0a)

## Problem

Skills were fragmented across:
- 6 profile directories: `$HERMES_HOME/profiles/*/skills/`
- Claw Hub: `~/.agents/skills/` (90+ skills)
- Claude skills: `~/.claude/skills/` (76 skills)
- Main: `$HERMES_HOME/skills/` (was 43, now 183)

## Solution

Consolidated all into **one canonical directory**: `$HERMES_HOME/skills/`

### What Was Copied

| Source | Skills Added |
|--------|--------------|
| Profile directories (5 profiles) | 5 (autonomous-ai-agents, finance, moomooapi, portfolio-backtester, stocks) |
| Claw Hub (`~/.agents/skills/`) | 103 (v3 architecture, copilotkit, reasoningbank, agentdb, stream-chain, cloudflare, swarm, etc.) |
| Claude skills (`~/.claude/skills/`) | 0 (already covered) |

**Total: 183 unique skills** at `$HERMES_HOME/skills/` including subdirectories (`trading/`, `mlops/`, `dogfood/finance/`, `devops/`, etc.)

### Profile Configuration Update

Each profile's `config.yaml` now includes:

```yaml
skills:
  external_dirs:
    - "C:\\Users\\germi\\AppData\\Local\\hermes\\skills"
```

This makes all profiles share the same canonical skill library — no more copying skills between profiles.

## Verification

All 9 user-requested skills present:

| User Name | Actual Path |
|-----------|-------------|
| trading-system-optimization | trading/trading-system-optimization |
| stream-chain | stream-chain |
| market-data-pipeline | dogfood/finance/market-data-pipeline |
| market-timestamp-calendar | trading/market-timestamp-calendar |
| automated-trading-bot | trading/automated-trading-bot |
| unified-trading-stack-deployment | trading/unified-trading-stack-deployment |
| stocks | stocks |
| reasoningbank-with-agentdb | reasoningbank-agentdb |
| agentdb-learning-plugins | agentdb-learning |

## Cross-Agent Communication

This consolidation supports the multi-agent architecture:

- **All agents** (hermes, hermes-trading, cloudforge, jarvis, moomoo, alpaca-crypto) now load skills from the SAME directory
- **shared-notes.md** and **agents/<name>/personal.md** remain the communication layer
- **prefill_boot.md** §1 Skills loads from the canonical location
- **Honcho** cross-profile memory (observationMode=full) ensures user facts are shared
- **Ruflo AgentDB** provides neural patterns and learning across all agents

## Future Maintenance

When adding new skills:
1. Install to `$HERMES_HOME/skills/` (canonical)
2. Do NOT copy to profile skills directories
3. `skills.external_dirs` in config.yaml handles the rest
4. Curator operates on canonical location — profiles auto-sync

This eliminates the "which profile has the latest skill?" confusion and ensures every agent sees the same procedural knowledge.