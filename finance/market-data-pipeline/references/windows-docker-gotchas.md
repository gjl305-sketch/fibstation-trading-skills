# Windows Docker Gotchas

## `write_file` Truncation with Special Characters

On Windows, the `write_file` tool can silently truncate files when content contains:
- API keys with special chars (`sk-or-v1-...`)
- Many consecutive environment variable lines
- Long YAML values

**Symptom:** File shows correct byte count but `cat -n` jumps line numbers (e.g., line 25 → 46).

**Fix:** Write via Python:
```python
with open(r'C:\path\to\file.yml', 'w', encoding='utf-8') as f:
    f.write(content)
```

**Always verify:** `cat -n file.yml | wc -l` — line numbers should be sequential.

## WSL Docker Volume Bind-Mounts Become Orphaned After WSL Deletion

When a Docker volume was created under WSL with a bind-mount path, deleting the WSL distro orphans the volume. Containers fail to start with a mount error.

**Fix:**
```bash
docker-compose down
docker container rm <name>    # if still stuck
docker volume rm <volume>     # remove orphaned
docker volume create <volume> # recreate clean
docker-compose up -d
```

Remove `external: true` from the compose volume definition so Docker Compose manages it.

## Duplicate Keys in Compose Files

The Honcho api service had `REDIS_URL` defined twice. The last value wins but it causes confusion. Always deduplicate when editing compose.

## Verify Before Deploying

```bash
docker-compose -f docker-compose-honcho.yml config
```
Catches syntax errors, duplicates, and missing refs before `up -d`.

## Cron Delivery Timing

Cron jobs with `deliver=origin` fail with `Chat not found` if the gateway isn't connected to Telegram when the job fires. After gateway restart, wait for `✓ telegram connected` in logs before expecting delivery. Check `hermes cron list` for `⚠ Delivery failed`.
