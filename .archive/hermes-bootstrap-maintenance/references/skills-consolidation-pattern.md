# Skills Consolidation Pattern — Single Source of Truth

**Session:** 2026-06-28
**Related to:** Bootstrap protocol (prefill_boot.md §1 Skills), profile configuration

## Summary

Consolidated all Hermes Agent skills into **one canonical directory**: `$HERMES_HOME/skills/` (183 unique skills including subdirectories).

### Sources Consolidated

| Source | Count | Method |
|--------|-------|--------|
| Profile skills (`$HERMES_HOME/profiles/*/skills/`) | 5 | Copy missing |
| Claw Hub (`~/.agents/skills/`) | 103 | Copy all missing |
| Claude skills (`~/.claude/skills/`) | 0 | Already covered |

### Resulting Structure

```
$HERMES_HOME/skills/
├── (151 root skills including: stream-chain, stocks, reasoningbank-agentdb, agentdb-learning, etc.)
├── trading/ (16 skills: automated-trading-bot, market-timestamp-calendar, trading-system-optimization, etc.)
├── mlops/ (8 skills: agentdb-advanced, agentdb-learning, reasoningbank-agentdb, etc.)
├── dogfood/finance/ (1 skill: market-data-pipeline)
├── devops/ (18 skills: hermes-bootstrap-maintenance, autonomous-ai-agents, etc.)
└── ... other categories
```

### Bootstrap Integration

The `prefill_boot.md` Section 1 (Skills) now loads from the canonical location. All profiles share the same skill set via:

```yaml
skills:
  external_dirs:
    - "C:\\Users\\germi\\AppData\\Local\\hermes\\skills"
```

### Verification

All user-requested skills confirmed present:

| Requested | Found At |
|-----------|----------|
| trading-system-optimization | trading/trading-system-optimization |
| stream-chain | stream-chain |
| market-data-pipeline | dogfood/finance/market-data-pipeline |
| market-timestamp-calendar | trading/market-timestamp-calendar |
| automated-trading-bot | trading/automated-trading-bot |
| unified-trading-stack-deployment | trading/unified-trading-stack-deployment |
| stocks | stocks |
| reasoningbank-with-agentdb | reasoningbank-agentdb |
| agentdb-learning-plugins | agentdb-learning |

### Future Maintenance

- **Install new skills** to `$HERMES_HOME/skills/` (canonical)
- **Do NOT** copy to profile skills directories
- **Curator** operates on canonical location — profiles auto-sync via `external_dirs`
- **Verification**: Run the check commands in `references/skills-consolidation-pattern.md` (in self-improving-agent and shared-notes skills)