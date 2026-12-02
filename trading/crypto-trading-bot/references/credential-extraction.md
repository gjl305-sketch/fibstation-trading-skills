# Alpaca Credential Extraction Pattern

## When running crypto trading scripts in cron context

Credentials are **NOT** extracted from top-level config keys. They live in the MCP server configuration block:

```yaml
mcp_servers:
  alpaca:
    env:
      ALPACA_API_KEY: PK7...
      ALPACA_SECRET_KEY: 5a1...
```

## Python extraction code (proven pattern)

```python
def load_creds():
    import yaml, os
    key = secret = None
    try:
        with open(CONFIG_PATH) as f:
            cfg = yaml.safe_load(f)
        env = cfg.get("mcp_servers", {}).get("alpaca", {}).get("env", {})
        key = env.get("ALPACA_API_KEY")
        secret = env.get("ALPACA_SECRET_KEY")
    except Exception:
        pass
    # Fallback to env vars
    return (os.getenv("ALPACA_API_KEY") or key or "").strip(), \
           (os.getenv("ALPACA_SECRET_KEY") or secret or "").strip()
```

## Failure Mode: HTTP 403 with negative balance

When `available=0` and `balance=-XXX`, the API returns:
```json
{"available":"0","balance":"-4231.85","code":40310}
```

This indicates insufficient funds despite positive buying power.