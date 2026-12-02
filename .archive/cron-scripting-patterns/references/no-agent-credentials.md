# no_agent Credential Context

**Timing issue:** 2026-06-05 session - cron jobs failing with HTTP 404/provider errors and auth failures.

## Problem

Scripts running with `no_agent=True` execute in a detached context that:
- Cannot access MCP tools registered in the main Hermes process
- Cannot access profile-specific `.env` files via environment inheritance
- Do NOT inherit environment variables from shell

This causes Alpaca-based scripts to fail when they require `ALPACA_API_KEY` and `ALPACA_SECRET_KEY`.

## Solution Patterns

### Pattern 1: Use Public APIs (No Auth Required)

Scripts that use public APIs (CoinGecko, TradingView) work without credentials:

```python
# fast-crypto-scanner.py - uses CoinGecko (public)
# fast-peak-scanner.py - uses TradingView public API
# These run successfully with no_agent=True
```

### Pattern 2: Wrapper with Profile Context (Does Not Work)

```yaml
# This DOES NOT work - MCP tools unavailable in detached context
script: small_cap_gappers.py
workdir: C:/Users/germi/AppData/Local/hermes/scripts
profile: hermes-trading  # ❌ MCP tools still unavailable
```

### Pattern 3: Switch to Auth-Free Alternatives

When an Alpaca-based script fails in no_agent context:
1. Identify public API equivalents (TradingView, CoinGecko)
2. Switch the cron job to use the auth-free script
3. Verify the alternative provides the same or sufficient data

### Pattern 4: Read `.env` From Disk (Verified 2026-08-04)

**A no_agent job runs a real Python subprocess — it CAN read `.env` files from disk even though env-var inheritance is stripped.** The trap is that `os.environ` is empty, so scripts must parse the `.env` file themselves. Use `python-dotenv` if available, with a stdlib fallback parser.

```python
def load_alpaca_creds():
    """Priority: env vars -> .env -> config.yaml -> env fallback.
    Reads .env from multiple candidate dirs (CWD, script dir, repo roots)."""
    key = os.environ.get("ALPACA_API_KEY", "")
    secret = os.environ.get("ALPACA_SECRET_KEY", "")
    if key and secret:
        return key, secret
    for env_dir in (os.getcwd(), os.path.dirname(os.path.abspath(__file__)),
                    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))):
        env_path = os.path.join(env_dir, ".env")
        if os.path.exists(env_path):
            try:
                from dotenv import load_dotenv as _load
            except Exception:
                _load = None
            if _load:
                _load(env_path)
            else:
                with open(env_path) as f:
                    for line in f:
                        if "=" in line and not line.strip().startswith("#"):
                            k, v = line.strip().split("=", 1)
                            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            key = os.environ.get("ALPACA_API_KEY", "")
            secret = os.environ.get("ALPACA_SECRET_KEY", "")
            if key and secret:
                return key, secret
    # Last resort: Hermes global config.yaml
    try:
        import yaml
        config_path = os.path.expanduser(r"~\AppData\Local\hermes\config.yaml")
        with open(config_path) as f:
            config = yaml.safe_load(f)
        creds = config.get("mcp_servers", {}).get("alpaca", {}).get("env", {})
        key = creds.get("ALPACA_API_KEY", "")
        secret = creds.get("ALPACA_SECRET_KEY", "")
        if key and secret:
            return key, secret
    except Exception:
        pass
    return os.environ.get("ALPACA_API_KEY", ""), os.environ.get("ALPACA_SECRET_KEY", "")
```

**Why this matters:** A no_agent cron job that reads `.env` from disk is fully decoupled from the Hermes gateway's provider/model config drift. The script is self-contained — it never needs an inference call, so it never hits `RuntimeError: config drifted`.

## Key Finding: Windows Path Format for workdir

On Windows, cron `workdir` MUST use forward-slash format or native Windows paths:
- ✅ `C:/Users/germi/AppData/Local/hermes/scripts`
- ✅ `C:\\\\Users\\\\germi\\\\AppData\\\\Local\\\\hermes\\\\scripts`
- ❌ `/c/Users/germi/AppData/Local/hermes/scripts` (Unix-style paths don't resolve)

## Checklist for no_agent Cron Jobs

- [ ] Script uses ONLY public APIs or no external API calls
- [ ] If auth required, script reads `.env` from disk (Pattern 4) — NOT env-var inheritance
- [ ] If auth required and script uses config.yaml first, it MUST still fall through to `.env`/env on empty-string return (not just exception)
- [ ] If auth IS required, consider `no_agent=False` with LLM agent that can access MCP tools
- [ ] `workdir` uses Windows-native path format on Windows hosts