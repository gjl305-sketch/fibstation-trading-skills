# MSYS curl Quoting Pitfall

## Problem

On Windows (MSYS/git-bash), double-quoted curl headers with backslash-continuation across lines **merge** instead of remaining separate arguments:

```bash
# INTENDED: two separate -H arguments
curl ... \
  -H "Authorization: Bearer *** \
  -H "Accept: application/json"
```

**What the shell sees:**
```
"-H" "Authorization: Bearer  $TOKEN   -H"  "Accept: application/json"
```
The first `"` opens after `Bearer `, and the `\` continuation merges the next line INTO the double-quoted string. The next `"` is actually the one before `Accept`, so the second `-H` becomes part of the first header value.

## Symptoms
- `HTTP Error 401: Unauthorized` — the Bearer token isn't actually in the Authorization header
- `curl: (6) Could not resolve host` — if the url got consumed as a header value
- Empty response bodies despite correct curl exit code

## Solution

### Option A: Close the quote before the line break
```bash
curl ... \
  -H "Authorization: Bearer *** \
  -H "Accept: application/json"
```
Note the `"` before the `\`. Each header is its own properly-quoted argument.

### Option B: Single line (no continuation)
```bash
curl ... -H "Authorization: Bearer ***    -H "Accept: application/json"
```
Only works for short commands.

### Option C: Use Python instead of curl (recommended for reliability)
```python
import urllib.request, json
req = urllib.request.Request(url)
req.add_header("Authorization", f"Bearer {token}")
req.add_header("Accept", "application/json")
data = json.loads(urllib.request.urlopen(req).read())
```
Python's `urllib` avoids all shell quoting issues.

## Root Cause
MSYS/bash processes `"..."` sequences across `\`-continuated lines as a single quoted string. The `\` only escapes the newline for shell parsing — it does NOT close the open double-quote. So the entire rest of the next line (including its `-H` flag) becomes part of the first `"..."` string.

This is standard POSIX shell behavior that `curl` examples often exploit by putting each `-H` on its own line with proper quoting — but the quoting must be complete on each line.