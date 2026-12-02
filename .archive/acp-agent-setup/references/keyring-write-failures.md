# Windows Keyring Write Failures for Buzz Agent Auth Tags

## Symptom
```
buzz-desktop: keyring write for agent 08b05bb4... failed (keyring write:
Attribute 'password encoded as UTF-16' is longer than platform limit of
2560 chars), keeping inline
```

Repeated ~10+ times per boot cycle on every `get_channels` poll.

## Root Cause
Windows credential manager has a **2560-byte limit** on attribute values.
When stored as UTF-16 (Windows native encoding), the effective limit is
**1280 characters** (each char = 2 bytes). Agent auth tags are JSON arrays
of Nostr-encoded strings that easily exceed this.

## Behavior
- **Per-agent, per-polling-cycle**: Each agent with a long auth tag triggers
  the failure on every `get_channels` poll (~30-60s interval).
- **Non-fatal**: Buzz falls back to inline storage (keeps the auth tag in
  memory instead of the Windows keyring). The agent works normally.
- **Log noise**: Rapid. Rate-limiting the desktop process's watch patterns
  prevents flooding the session.

## Affected Agents
Any managed agent with auto-generated auth tags. Observed:
- Goose (08b05bb4...)
- Claude (20d9133c...)
- Codex (69679692...)
- Command Code (2ea56253...)
- VS Code (18d6466e...)
- Harness default (b83a2d5b...)

## Mitigation
None needed — it's cosmetic. Buzz handles the fallback correctly. The only
real impact is log noise, which is managed by rate-limiting watch patterns
on the desktop process. If the noise bothers the user, reduce the desktop's
`get_channels` polling frequency in the relay config (not configurable from
the CLI or Desktop UI as of 2026-08-06).