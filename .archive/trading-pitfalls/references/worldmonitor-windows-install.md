# World Monitor Windows Installation

**Added 2026-07-20.** Finance variant of World Monitor (500+ RSS news feeds) on Windows/MSYS.

## Installation
```bash
# Clone (use Python subprocess to avoid MSYS path issues)
python -c "
import subprocess, os
target = r'C:\Users\germi\AppData\Local\hermes\projects\worldmonitor'
os.makedirs(os.path.dirname(target), exist_ok=True)
subprocess.run(['git', 'clone', 'https://github.com/koala73/worldmonitor.git', target], check=True)
"

# Install (needs --force due to missing @nodable/entities dep)
cd /c/Users/germi/AppData/Local/hermes/projects/worldmonitor
npm install --force
```

## Start (Finance Variant)
```bash
# Port 3000 conflicts with Docker Desktop — use 3100
VITE_VARIANT=finance npx vite --host 0.0.0.0 --port 3100
# → http://localhost:3100/
```

## Integration with Trading
- Catalyst finder script reads World Monitor RSS feeds
- 10 targeted Google News queries (earnings surprise, FDA approval, merger, etc.)
- ~900 headlines per scan, scored by catalyst keywords
- Output: `worldmonitor/catalyst_output.json` (shared with scanners)

## Pitfalls
- Port 3000 = Docker Desktop conflict → use 3100
- `npm install` without `--force` fails on `@nodable/entities`
- MSYS `cd` may not work after git clone → use Python subprocess
