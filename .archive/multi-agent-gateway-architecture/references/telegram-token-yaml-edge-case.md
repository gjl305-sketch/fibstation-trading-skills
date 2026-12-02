# Telegram Token YAML Parsing Edge Case

## Problem

Telegram bot tokens have the format `1234567890:AA...` — digits, a colon, then alphanumeric characters. When this token appears in a YAML config file, the parser may TRUNCATE it at the colon, leaving only the numeric prefix:

```yaml
# config.yaml
telegram:
  token: 8667536201:AAH...restoftoken
```

YAML's `yaml.safe_load()` may parse this as:
- A YAML tag (`8667536201:AA...`) → becomes integer `8667536201`
- The `:AA...` suffix gets consumed as a YAML directive or dropped

Result: `config.get('telegram', {}).get('token', '')` returns `'8667536201'` — missing the `:AA...` part.

## Root Cause

The colon `:` in the token is interpreted by YAML's tag resolution. YAML tags follow the pattern `tag:domain,date` or `!<tag>`, and a bare `8667536201:AAH...` matches the tag-like pattern.

For `pyyaml` specifically, the SafeLoader uses regular expressions for tag resolution and the colon in the middle of a "number" triggers a specific code path.

## Detection

You'll know this happened when:
- A Telegram bot getMe call returns `{"ok": false, "error_code": 404, "description": "Not found"}`
- The token extraction yields a 10-digit number (telegram bot IDs are typically 8-10 digits)
- The `@botname` expected doesn't match what the API returns

**This is a HARD bug to catch** because `assert token is not None` passes and `assert len(token) > 5` passes.

## Fix: Raw Line Parsing

Instead of using `yaml.safe_load()`, read the config file as raw lines and extract the token:

```python
def extract_telegram_token(config_path):
    """Extract Telegram token from YAML, avoiding colon parsing bug."""
    with open(config_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    for i, line in enumerate(lines):
        if line.strip().startswith('token:'):
            # Raw extract: everything after first ':' after 'token'
            raw = line.split(':', 1)[-1].strip().strip("'\" ")
            return raw
    return None
```

Note: you must use `split(':', 1)[-1]` NOT `split(':')[-1]` because the token itself contains a colon.

## Prevention

When writing new config files, always quote the token:

```yaml
telegram:
  token: "8667536201:AAH...restoftoken"
```

Quoted strings bypass YAML's tag resolution entirely. The raw-line parser handles both quoted and unquoted correctly.

## Test

```python
import yaml, io

# This will fail — token truncated
config = yaml.safe_load(io.StringIO("telegram:\n  token: 123456789:AAbbccdd"))
token = config['telegram']['token']
assert isinstance(token, str), f"Expected string, got {type(token)}"
assert ':' in token, f"Token missing colon: {token}"

# This works — token preserved
with open('config.yaml') as f:
    for line in f:
        if line.strip().startswith('token:'):
            token = line.split(':', 1)[-1].strip().strip("'\" ")
            assert ':' in token, f"Raw parse also lost colon: {token}"
```
