# Self-Improvement Loop Engine (2026-06-28)

Continuous improvement loop that ties together DSPy optimizer, AgentDB learning plugins, Ruflo neural retraining, scanner auto-optimizer, and systematic debugging into a single cron-driven engine.

## Architecture

```
Cron (every 6h) → self_improvement_loop.py --once
  │
  ├─ Phase 1: SCAN     → Verify scanners exit clean (gap, low-float, fast-peak, premarket)
  ├─ Phase 2: LEARN    → trade_outcomes.json → learned_patterns.json (running avg PnL, WR)
  │                      � feeds AgentDB pattern store via Ruflo autopilot
  │                      ↳ feeds DSPy optimizer as offline RL training data
  ├─ Phase 3: OPTIMIZE → WR<30% → tighten thresholds | WR>70% → loosen/size up
  │                      ↳ writes suggestions to optimization_log.jsonl
  ├─ Phase 4: VERIFY   → ast.parse syntax check on all critical scripts
  │                      ↳ smoke-run ross-scalper, moomoo-level2
  ├─ Phase 5: DECISION → 3-agent MoA vote (momentum/risk/pattern)
  │                      → READY | IMPROVE | PAUSE
  └─ Phase 6: REPORT   → JSONL log + JSON checkpoint per iteration
```

## Verdicts

| Verdict | Meaning | Action |
|---------|---------|--------|
| `READY` | All scanners pass, all tests pass, patterns stable | System fully functional — announce |
| `IMPROVE` | Partial pass, pattern agent needs more data | Keep looping (normal state) |
| `PAUSE` | Blocking failure (scanners or tests fail badly) | Escalate to user |

## Integration Points

- **DSPy**: learned_patterns.json → training data for prompt/strategy optimization
- **AgentDB Learning Plugins** (mlops/agentdb-learning): confidence scores feed Decision Transformer / Q-Learning plugins
- **Ruflo Neural Trader**: patterns stored in AgentDB semantic tier → neural model retraining cycle
- **Moomoo Level 2**: if L2 subscription fails, loop degrades gracefully (scanner reports "skip")
- **Systematic Debugging**: when tests fail, follow 4-phase root-cause before any fix

## Files

| File | Purpose |
|------|---------|
| `scripts/self_improvement_loop.py` | Main loop engine |
| `scripts/disk_cleanup.py` | Clears cron cache, old snapshots, pip cache (run if disk >90%) |
| `scripts/cleanup_orphans.py` | Archives `_prefix` debug scripts to `_orphan_archive/` |
| `scripts/verify_bots.py` | Quick syntax+import check on all critical bots |
| `scripts/learned_patterns.json` | Output: running pattern confidence scores |
| `scripts/logs/self_improvement_loop.jsonl` | Output: per-iteration event log |
| `scripts/logs/optimization_log.jsonl` | Output: threshold adjustment suggestions |

## Cron Job

```
job_id: 058341504664
schedule: 0 */6 * * * (every 6 hours)
deliver: origin,all
workdir: C:\Users\germi\AppData\Local\hermes\scripts
```

## Pitfall: Duplicate Skill Names

Symptoms: `skill_view(name="agentdb-learning")` fails with "Ambiguous skill name: 2 skills match".

Cause: Same skill name exists in two locations:
- `skills/agentdb-learning/SKILL.md` (external_dirs / claw hub copy)
- `skills/mlops/agentdb-learning/SKILL.md` (categorized path)

Fix: Load by full categorized path: `skill_view(name="mlops/agentdb-learning")` or `skill_view(name="agentdb-learning")` from the non-ambiguous one. Long-term: curator should consolidate to a single canonical copy.

## Verification

Run `python self_improvement_loop.py --once` — expect verdict READY or IMPROVE. Check `checkpoints/loop_status.json` for structured result.
