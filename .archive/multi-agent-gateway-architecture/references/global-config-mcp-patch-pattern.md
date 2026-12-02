# Global Config.yaml MCP Patch Pattern (2026-07-14)

## Problem

Hermes global `config.yaml` had ALL MCP servers enabled by default:
```yaml
mcp_servers:
  alpaca: (enabled)
  moomoo: (enabled)
  tradier: (enabled)
  mcp-time: (enabled)
  ruflo: (enabled)
  copilotkit: (enabled: true)
  chrome-devtools: (enabled)
```

This caused **cross-profile MCP duplication** — every profile launched its own copy of every broker MCP, even when the profile didn't use that broker.

Result: 6× Alpaca MCP, 6× Moomoo MCP, 6× Tradier MCP, 6× Time MCP running simultaneously.

## Solution: Disable Broker MCPs Globally, Enable Per-Profile Only

Patch global `config.yaml` at `C:\Users\germi\AppData\Local\hermes\config.yaml` (lines 669-719):

```yaml
mcp_servers:
  alpaca:
    enabled: false        # ← ADD THIS
    args:
      - alpaca-mcp-server
    command: uvx
    env:
      ALPACA_API_KEY: ...
      ALPACA_SECRET_KEY: ...

  moomoo:
    enabled: false        # ← ADD THIS
    args:
      - moomoo-api-mcp
    command: uvx
    env:
      MOOMOO_OPEND_HOST: 127.0.0.1
      MOOMOO_OPEND_PORT: '11111'

  tradier:
    enabled: false        # ← ADD THIS
    args: []
    command: C:\Users\germi\.local\bin\mcp-tradier.exe
    env:
      TRADIER_ACCOUNT_ID: ...
      TRADIER_TOKEN: ...

  copilotkit:
    enabled: false        # ← ADD THIS
    command: ...
    args: ...
    env: ...
```

Then in each profile's `config.yaml`, ONLY enable the broker that profile uses:

**hermes-trading/config.yaml:**
```yaml
mcp_servers:
  alpaca:
    enabled: true         # ← ONLY Alpaca enabled
```

**moomoo/config.yaml:**
```yaml
mcp_servers:
  moomoo:
    enabled: true         # ← ONLY Moomoo enabled
```

**tradier/config.yaml:**
```yaml
mcp_servers:
  tradier:
    enabled: true         # ← ONLY Tradier enabled
  ruflo:
    enabled: true         # Ruflo is shared utility
```

**default/config.yaml:**
```yaml
mcp_servers:
  ruflo:
    enabled: true         # Only shared utilities
  mcp-time:
    enabled: true
```

## Shared Utilities (Keep Enabled Globally)

| MCP | Global Status | Reason |
|-----|---------------|--------|
| `ruflo` | Enabled | Swarm, AgentDB, Autopilot — shared by all |
| `mcp-time` | Enabled | Timezone conversion — shared by all |
| `chrome-devtools` | Disabled | Browser automation — per-task |
| `copilotkit` | Disabled | AG-UI — specific profiles only |

## Verification

After patch + profile config update:
```bash
# Restart gateway
hermes gateway stop && hermes gateway start

# Check Python processes
wmic process where "name='python.exe'" get CommandLine /FORMAT:LIST | findstr /c:"mcp"

# Should show ONLY:
# - 1× ruflo (shared)
# - 1× mcp-time (shared) 
# - 1× alpaca-mcp (hermes-trading only)
# - 1× moomoo-api-mcp (moomoo only)
# - 1× mcp-tradier (tradier only)
# - 0× copilotkit (disabled)
```

## Automation Script

```python
# scripts/patch-global-mcp-config.py
import yaml, sys

config_path = r"C:\Users\germi\AppData\Local\hermes\config.yaml"

with open(config_path) as f:
    lines = f.readlines()

# Insert 'enabled: false' after each broker MCP declaration
broker_mcps = ['alpaca:', 'moomoo:', 'tradier:', 'copilotkit:']
insert_after = {m: False for m in broker_mcps}

for i, line in enumerate(lines):
    stripped = line.strip()
    for mcp in broker_mcps:
        if stripped.startswith(mcp):
            insert_after[mcp] = True
    if insert_after[stripped.rstrip(':')] and stripped.startswith('args:'):
        # Find the right indentation
        indent = len(line) - len(line.lstrip())
        lines.insert(i, ' ' * indent + 'enabled: false\n')
        insert_after[stripped.rstrip(':')] = False

with open(config_path, 'w') as f:
    f.writelines(lines)

print("Global config patched: broker MCPs disabled globally")
```

## Pitfall: yaml.safe_load + yaml.dump

**NEVER** use `yaml.safe_load` + `yaml.dump` on `config.yaml` — it rewrites the entire file, strips ALL 21+ comments, reorders keys, and changes formatting.

**Correct approach:** Surgical line insertion (as above) or `patch` tool with exact context.

## Self-Check (add to bootstrap)

```python
# Verify global config has broker MCPs disabled
import yaml
with open(r"C:\Users\germi\AppData\Local\hermes\config.yaml") as f:
    cfg = yaml.safe_load(f)

for mcp in ['alpaca', 'moomoo', 'tradier', 'copilotkit']:
    assert cfg['mcp_servers'][mcp].get('enabled') is False, f"{mcp} should be disabled globally"
```