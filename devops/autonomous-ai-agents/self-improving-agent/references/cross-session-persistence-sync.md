# Cross-Session Persistence & Cross-Agent Sync Patterns

## Problem
User requires: (1) chat context/history persists between sessions, (2) context syncs across multiple Hermes agents/profiles.

## Solution Stack

| Layer | Mechanism | Status |
|-------|-----------|--------|
| **Honcho (cross-session)** | Local Docker, `sessionStrategy: global`, same workspace for all profiles | ✅ Configured, deriver fixed |
| **Bootstrap (per-session)** | `prefill_messages_file: prefill_boot.md` on all profiles | ✅ Active |
| **Cross-agent file sync** | `shared-notes.md` + `agents/<name>/personal.md` | ✅ Built |
| **Boot-time sync protocol** | `prefill_boot.md` Section 0a mandates reading shared-notes + personal.md | ✅ Mandated |

## Critical Configuration

### honcho.json (both profiles)
```json
{
  "hosts": {
    "hermes": { "sessionStrategy": "global", "workspace": "hermes" },
    "hermes_hermes-trading": { "sessionStrategy": "global", "workspace": "hermes" }
  }
}
```

### config.yaml (both profiles)
```yaml
prefill_messages_file: prefill_boot.md
```

### prefill_boot.md Section 0a
```
## 0a. Shared Notes — Cross-Agent Communication
Before anything else, sync with other agents:
- Read `shared-notes.md` — check for @your-agent-name messages
- Read `agents/<your-agent-name>/personal.md` — your identity and state
- Load skill: `shared-notes` — universal agent communication workflows
```

## Verified Working (2026-06-08)
- Honcho DB: 9 sessions, 216 messages, deriver backfilling
- User peer card: 15 facts available
- Shared-notes skill deployed to both profiles
- Both profiles point to same `prefill_boot.md`

## Unverified (Needs Test)
- Start session in `hermes-trading` profile
- Run `honcho_profile(peer="user")` → should return same 15 facts
- Run `honcho_reasoning("what did we work on recently?")` → should see default profile's context

## Failure Patterns Fixed This Session
1. **Deriver model override** — Default model didn't exist on OpenRouter; fixed with `DERIVER_MODEL_CONFIG__OVERRIDES__MODEL=inclusionai/ling-3.0-flash-fin:free` (2026-09-06: superseded gpt-4o-mini — honcho must use OpenRouter free/cheapest models ONLY, never gpt-*)
2. **Cron job path concatenation** — Full paths in prompts + missing `workdir` = doubled paths; fixed by adding `workdir` + relative script names
3. **Disk full (94%)** — Blocks cron updates; cleared with pip cache purge