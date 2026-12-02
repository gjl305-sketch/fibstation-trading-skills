# Cross-Profile MCP Server Deployment Pattern

## Problem

You need to add a new MCP server (e.g., Moomoo, Tradier, time) to all 6 Hermes profiles (default, hermes-trading, cloudforge, alpaca-crypto, jarvis, moomoo). Doing it manually in 6 files is error-prone.

## Solution: Python YAML Batch Update

```python
import yaml, os

# 1. Define the MCP server config block
NEW_MCP_CFG = {
    'command': 'uvx',                  # or 'python', 'npx', 'node'
    'args': ['mcp-server-name', '--flag'],
    'enabled': True,
    'env': {
        'API_KEY': '<your_key>',
        'API_SECRET': '<your_secret>',
    }
}

# 2. Apply to all 6 profiles
profiles = ['default', 'hermes-trading', 'cloudforge', 'alpaca-crypto', 'jarvis', 'moomoo']
base = r'C:\Users\germi\AppData\Local\hermes'
for p in profiles:
    path = base + '/config.yaml' if p == 'default' else f'{base}/profiles/{p}/config.yaml'
    with open(path, 'r') as f:
        cfg = yaml.safe_load(f) or {}
    # Ensure mcp_servers exists
    cfg.setdefault('mcp_servers', {})[MCP_KEY] = NEW_MCP_CFG
    with open(path, 'w') as f:
        yaml.dump(cfg, f, default_flow_style=False, sort_keys=False)
    print(f'Updated {p}')
```

## Prerequisites
- Python 3.10+ with `pyyaml` installed
- All 6 profile config.yaml files exist (see `references/canonical-profile-registry.md`)

## Pitfalls

### 1. Stale entries
Some profiles may have an OLD entry for the same MCP server with different structure (e.g., `transport: stdio` from earlier experiments). The `setdefault` will NOT replace an existing key — it skips. To REPLACE an existing key, assign directly:

```python
cfg.setdefault('mcp_servers', {})[MCP_KEY] = NEW_MCP_CFG  # Always overwrites
```

This is why `cfg['mcp_servers'][key] = value` is preferred over `setdefault` when you know the key should be replaced.

### 2. YAML reformatting
`yaml.dump()` may reformat the entire file, changing list indentation (4-space → 2-space). This is cosmetic — YAML parsers read both correctly. To minimize diff, use `default_flow_style=False` and `sort_keys=False`.

### 3. Env var quoting
Port numbers and other numeric env vars should be quoted as strings:
```yaml
env:
  MOOMOO_OPEND_PORT: '11111'   # string, not integer
```
Some MCP servers crash if they receive an integer instead of string.

## Verification

After deployment, run a TDD test:

```python
import os, yaml
base = r'C:\Users\germi\AppData\Local\hermes'
profiles = ['default', 'hermes-trading', 'cloudforge', 'alpaca-crypto', 'jarvis', 'moomoo']
for p in profiles:
    path = base + '/config.yaml' if p == 'default' else f'{base}/profiles/{p}/config.yaml'
    cfg = yaml.safe_load(open(path))
    assert MCP_KEY in cfg.get('mcp_servers', {}), f'{p}: missing {MCP_KEY}'
    assert cfg['mcp_servers'][MCP_KEY].get('enabled'), f'{p}: {MCP_KEY} not enabled'
    print(f'{p}: OK')
```

## Examples

| MCP Server | Install Command | MCP Key | Env Vars |
|-----------|----------------|---------|----------|
| Moomoo | `uv tool install moomoo-api-mcp` | `moomoo` | `MOOMOO_OPEND_HOST`, `MOOMOO_OPEND_PORT` |
| Tradier | `git clone + uv tool install .` | `tradier` | `TRADIER_TOKEN`, `TRADIER_ACCOUNT_ID` |
| Time | `uv tool install mcp-server-time` | `mcp-time` | None |
