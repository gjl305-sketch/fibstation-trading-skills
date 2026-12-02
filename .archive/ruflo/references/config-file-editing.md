# Editing Config Files with Secret Redaction

## Problem

Hermes Agent's secret redaction scans files like `.env` and renders values as partial strings (e.g., `TELEGRAM_BOT_TOKEN=*** Standard shell tools like `sed` that match on these redacted representations will corrupt the file:

```bash
# BAD: This replaces the whole line with the matched partial
sed -i 's/^TELEGRAM_BOT_TOKEN=*** .env
# Result: TELEGRAM_BOT_TOKEN=***  (truncated!)
```

## Solution

Use Python to read, modify, and write the file:

```python
env_path = r'C:\Users\germi\AppData\Local\hermes\.env'
with open(env_path, 'r') as f:
    lines = f.readlines()
for i, line in enumerate(lines):
    if line.strip().startswith('TELEGRAM_BOT_TOKEN=***        lines[i] = 'TELEGRAM_BOT_TOKEN=new_fu...n'
        break
with open(env_path, 'w') as f:
    f.writelines(lines)
```

## When to Use

- Editing `.env` files managed by Hermes (API keys, tokens, secrets)
- Any file where secret redaction may be active
- When sed/awk produce truncated or corrupted output

## Also Applies To

- Docker Compose files with special characters in env var values
- Any config file where the full value isn't visible in the redacted representation
