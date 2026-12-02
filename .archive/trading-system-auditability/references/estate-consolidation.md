# Estate Consolidation — Commands & Recipe

Companion to the "Estate Consolidation & Canonical Source of Truth" section of SKILL.md. Use when
several local trees each look current and one repo must become the verified handoff source.

## 1. Runtime provenance (do this first)

```bash
# Which process owns the port
netstat -ano | findstr LISTENING            # then filter the port
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 5000 -State Listen | Select-Object OwningProcess"

# Exit code of the server script, and the launcher that started it
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*windows_fib*' } | Select-Object ProcessId,Name,CommandLine | Format-List"
```

Read the launcher (`.bat` / `.ps1`) itself — it states the directory it starts from. A launcher
that sets `ROOT=<path>` plus the child process command line is the chain to cite.

**Prove the process serves the code you believe it does:**

```bash
curl -s -m 5 http://127.0.0.1:5000/api/health   # -> process.server_source_sha256
sha256sum scripts/windows_fib_station_server.py # must match
```

Subprocess-isolated launchers are normal (a `.venv` launcher parenting a `uv`-pythonw child that
owns the ports). Identify which PID owns the port before stopping anything, and never kill the
launcher shim.

## 2. Compare two trees file-by-file

```python
import hashlib, os
SKIP = {".git", ".venv", "node_modules", "__pycache__", "logs", "state", ".wrangler"}
def idx(root, exts=(".py",)):
    out = {}
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d not in SKIP]
        for f in fs:
            if f.endswith(exts):
                p = os.path.join(r, f)
                out[os.path.relpath(p, root).replace("\\", "/")] = hashlib.md5(open(p, "rb").read()).hexdigest()
    return out
a, b = idx(TREE_A), idx(TREE_B)
print("only in A:", sorted(set(a) - set(b))[:20])
print("only in B:", sorted(set(b) - set(a))[:20])
print("differing:", [k for k in set(a) & set(b) if a[k] != b[k]])
```

Then date each differing file per-repo:

```bash
git -C <tree> log -1 --format='%h %ci %s' -- <path>
```

The tree whose commit for THAT file is later wins. File size is not a proxy — a later commit that
removes a subsystem leaves a smaller file. Do this before any overwrite; if the destination is
newer, keep it and log the divergence as unresolved rather than "fixing" it.

## 3. Baseline both suites, diff the failure sets

```bash
cd <tree> && <venv>/python -m pytest scripts/tests -q --continue-on-collection-errors 2>&1 \
  | grep -E '^(FAILED|ERROR)' | sed 's/ - .*//' | sort > /tmp/old.txt
# after the move
comm -13 /tmp/old.txt /tmp/new.txt   # MUST be empty
comm -23 /tmp/old.txt /tmp/new.txt   # tests the move fixed
```

`--continue-on-collection-errors` matters: without it one bad import aborts the whole run and you
never see the rest. Equal pass counts prove nothing if the failure sets differ. Report the counts
plainly ("N failed, M passed, K errors") and state that the failure set is identical to baseline.

If the two trees differ by a whole test file's worth of behaviour, the tests usually resolve paths
relatively (`sys.path.insert(...parent.parent)`, `PROJECT_ROOT / "desks" / ...`). That is a layout
signal, not a test bug — see step 4.

## 4. Copy source only, at the production layout

Copy by extension with an explicit skip list, then move the runtime to the repo ROOT so relative
paths resolve as they do in production:

- Include: `.py .ps1 .bat .vbs .xml .sql .cjs .mjs .js .sh .yaml .yml .json .ini .conf .md .txt .html`
- Exclude by FILE: `*.log *.jsonl *.sqlite* *.sqlite3* *.db *.lock runner_state*.json trade_outcomes.json *.bak-*`
- Exclude by DIR: `.git .venv venv node_modules __pycache__ dist .wrangler .pytest_cache`
- Exclude by TREE, per tree (never globally): log/state directories, `state - Copy`-style scratch
  dirs, `*.wrangler-dry-run`, desktop scratch clones.

**Do not let a global name filter eat real source.** A package directory named `state/` (holding
`conversations.py`, `ledger.py`) is source. After the copy, re-run the suite: `ModuleNotFoundError`
on a name you excluded is the tell.

Then, in order: re-run the suite → fix each import/asset gap it names → re-run until the failure
set equals baseline → commit.

Runtime assets that contract tests read are easy to miss (`index.html`, `assets/`, a peer-card
JSON, a dashboard HTML). Let the failing tests name them rather than guessing.

## 5. Hygiene and the commit

```bash
git check-ignore -v .env.example                 # must NOT be ignored
git add -A && git diff --cached --name-status | grep -v '^A'   # expect only your .gitignore
git diff --cached | grep -ciE 'sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{12,}|BEGIN [A-Z ]*PRIVATE KEY'
git status --porcelain                            # foreign staged files? leave them alone
git commit -m '<message>' -- <your paths only>
git push origin <branch> && git ls-remote origin <branch>   # read back the SHA
```

`.gitignore` should carry: `logs/ state/ *.jsonl *.log .wrangler/ .wrangler-dry-run/ tmp/
node_modules/ .venv/ venv/ *.sqlite* *.sqlite3* *.db runner_state*.json trade_outcomes.json
*.bak-* .pytest_cache/ .mypy_cache/ .env*` **plus `!.env.example`**.

## 6. Report path verification

Every backticked path in a handoff/report is a claim. Check them mechanically:

```python
import os, re
for m in re.finditer(r'`([^`]+)`', open(doc).read()):
    p = m.group(1).split(' ')[0].split('#')[0].rstrip('/,')
    if p.startswith(('scripts/', 'desks/', 'packages/', 'bridge/', 'server/')) and not os.path.exists(p):
        print('MISSING:', p)
```

Placeholder forms (`desks/alpaca-N/...`, `{1,2,3}`) and deliberately-absent files are expected; a
real file that does not exist means either a typo or two same-named packages got conflated.
