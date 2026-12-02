# Canonical 6-Profile Registry (2026-07-04)

Single source of truth for the 6 Hermes agents running on this machine. Every other file (SOUL.md, personal.md, skill docs) should derive from this table.

## Profile → Agent Mapping

| Profile | Agent(s) | Role | Telegram | Model | Config Path | personal.md |
|---------|----------|------|----------|-------|-------------|-------------|
| `default` | `hermes` | CLI orchestration | @GermL_Bot | deepseek-v4-flash | `profiles/default/config.yaml` | `agents/hermes/personal.md` |
| `hermes-trading` | `hermes-trading` | Alpaca stocks+crypto | @Hermetrading_bot | deepseek-v4-flash | `profiles/hermes-trading/config.yaml` | `agents/hermes-trading/personal.md` |
| `cloudforge` | `cloudforge` | Scheduler, 31 jobs | @Hermesquantumnexusbot | deepseek-v4-flash | `profiles/cloudforge/config.yaml` | `agents/cloudforge/personal.md` |
| `alpaca-crypto` | `alpaca-crypto` | Crypto trading | @AlpacaCrypto_Bot | deepseek-v4-flash | `profiles/alpaca-crypto/config.yaml` | `agents/alpaca-crypto/personal.md` |
| `jarvis` | `jarvis` | Voice agent, TTS/STT | @jarvishermeshome_bot | deepseek-v4-flash | `profiles/jarvis/config.yaml` | `agents/jarvis/personal.md` |
| `moomoo` | `moomoo-stocks` + `moomoo-crypto` | Moomoo L2 + execution | @MoneyMakingMoo_Bot | deepseek-v4-flash | `profiles/moomoo/config.yaml` | `agents/moomoo-stocks/personal.md`, `agents/moomoo-crypto/personal.md` |

## Shared Infrastructure

| Component | Details |
|-----------|---------|
| Scripts directory | `C:\Users\germi\AppData\Local\hermes\scripts\` |
| Skills directory | `C:\Users\germi\AppData\Local\hermes\skills\` |
| Unified bootstrap | `C:\Users\germi\AppData\Local\hermes\shared\universal\prefill_boot.md` |
| Cross-agent comms | `C:\Users\germi\AppData\Local\hermes\shared-notes.md` |
| Decision logging | `C:\Users\germi\AppData\Local\hermes\logs\decision_log.jsonl` |
| Dashboard | Port 8767 |
| Headroom proxy | Port 8787 |
| Moomoo OpenD | Port 11111 |
| Pieces OS | Port 39300 |
| Honcho API | Port 8000 |

## Verification Commands

```bash
# List all profiles
ls ~/.hermes/profiles/

# List all agent personal.md files
find ~/.hermes/agents -name "personal.md" | sort

# Cross-check: profiles without agents
for p in $(ls ~/.hermes/profiles/); do
  agent=$(find ~/.hermes/agents -name "personal.md" | grep -i "$p" | head -1)
  if [ -z "$agent" ]; then echo "MISSING: $p has no agent personal.md"; fi
done
```
