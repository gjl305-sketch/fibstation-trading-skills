# Patch Tool YAML Indentation Behavior

The `patch` tool can corrupt YAML indentation when replacing multi-line strings.
This manifests as extra leading spaces that break the YAML structure.

## Symptom

After a `patch` call on a YAML file (docker-compose.yml, config.yaml, etc.):

```yaml
services:
  api:
    environment:
      - KEY=value
            - BROKEN_KEY=broken_value  # ← extra indentation added by patch
      - NEXT_KEY=next_value
```

The inserted lines have 12+ spaces instead of 6, while the surrounding lines are correct.

## Root Cause

The patch tool's fuzzy matching algorithm handles whitespace differently in
inserted text vs matched text. When `new_string` has different indentation
than the context, the tool preserves its own indentation rather than aligning
to the surrounding context.

## Fix

**Do NOT chain multiple patches on the same YAML file.** Each patch risks
further indentation drift. Instead:

1. `read_file` the full file
2. `write_file` the entire file with correct content (clean slate)
3. Verify with a second `read_file`

```python
# Correct workflow for YAML files:
# 1. Read the whole file
read_file(path="compose.yml")
# 2. Write the entire corrected file
write_file(path="compose.yml", content="""...""")
# 3. Verify indentation
read_file(path="compose.yml")
```

## Prevention

- **Prefer `write_file` for YAML from the start** — especially for
  docker-compose.yml, config.yaml, and other structured YAML where
  indentation is semantically significant
- **Use `patch` only for single-line or short plain-text edits** where
  indentation drift won't break the file
- **After any YAML patch, always verify with `read_file`** before
  assuming the file is correct
- **If indentation is corrupted, rewrite the whole file** with
  `write_file` — it's faster than fighting a second patch

## Example: docker-compose-honcho.yml

In the 2026-06-07 session, adding 7 env var lines to the deriver service
resulted in 12-space indentation (3 levels deep) instead of 6-space
(1 level). Three patch attempts all failed to fix the indentation. The
file was only corrected by rewriting it entirely with `write_file`.