# Dashboard Inline-JS Debugging (x-dc Template App)

Rules for safely editing and verifying the Fib Station dashboard's inline JS.
The app is NOT a plain `<script>` block: the real app script lives in a
`<script type="text/x-dc" data-dc-script ...>` template block; there is also an
early `<script>` inside an HTML comment and a `<script type="module" src="./support.js">`
for the runtime.

## Verify syntax against the REAL script block

Naive extraction and checks lie:
- `new Function(s)` on the whole inline script fails on top-level statements
  (`Unexpected identifier 'to'`) even when the file is valid.
- `vm.Script` inside `node -e` can pass while the browser parser still rejects
  the page (`Root: Unexpected token ')'`) — vm is laxer than the real parser.
- A regex that grabs the first `<script>...</script>` hits an HTML comment and
  extracts garbage (0 bytes or the wrong block).

Correct sequence (Python extraction + `node --check`):
```python
import re
html = open(r'PATH\index.html', encoding='utf-8', errors='replace').read()
m = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', html)
open(r'%LOCALAPPDATA%\Temp\fibcheck.js','w',encoding='utf-8').write(m.group(1))
```
```bash
node --check "C:/Users/germi/AppData/Local/Temp/fibcheck.js"  # must say CHECK_OK
```

## Boot-freeze checklist (app boots to ~1 KB of text, all spinners)

The whole deck hydrates in ONE script parse — any early throw kills everything
and the page shows a skeletal ~1,000-char body with no JS console error visible.
Symptoms of each bug class:
1. **Undeclared module-scope variable used in `this.state` init** → ReferenceError
   at construction. When adding persisted UI state (`savedExpandedId`, etc.),
   declare the `let` NEXT TO the other `saved*` reads (before `this.state = {`),
   not inside the object.
2. **Invented variable name** referenced only in your patch (e.g. `avgWinRate`
   when the real var is `avgWin`) → the card map throws on every render.
   Before using a var, grep for its declaration; if `decls=0` and you added the
   use, you invented it.
3. **Wrong id gate**: Overseer skeleton id is `'default'` (`mkSkeleton('default',
   'Hermes-Overseer', ...)`), NOT `'hermes'`. Verify ids from the skeleton
   call before gating card rendering on `a.id`.
4. **Clipped method removal** leaves an orphaned fragment (`).catch(() => {});  }`)
   — always run the real syntax check after removing a block.
5. **Race from display-code writing the cache**: inline fallback must NOT write
   the localStorage cache it reads, or the throttled server refresh never fires
   (cache always looks fresh). Only the async server response writes it.

Catch boot errors with a CDP hook injected BEFORE page scripts:
```python
cdp('Page.enable')
cdp('Page.addScriptToEvaluateOnNewDocument', source="""
window.__errLog = [];
window.addEventListener('error', e => window.__errLog.push('E:' + String(e.message)));
window.addEventListener('unhandledrejection', e => window.__errLog.push('R:' + String(e.reason)));
""")
# then navigate; window.__errLog has the boot errors
```

## Template binding grammar ({{ }} in the HTML, not the inline JS)

The DC engine resolves template expressions with paths, string/number
literals, `==`/`===`, `!` and parens ONLY — NO ternary and NO `+`
concatenation. `{{ cond ? 'A' : 'B' }}` silently resolves to undefined and
interpolates as an empty string — no error, anywhere. Precompute every
conditional/derived display value in renderVals()/view() as its own field and
bind the bare path. A suite proves nothing here unless one test asserts the
RENDERED string, not the source. See also `references/x-dc-app-editing.md`.

## The framework `this.api()` wrapper traps

- `this.api(path, opts)` defaults to **GET** and, for non-GET, only adds the
  CSRF header — it does NOT set `Content-Type`. A POST-only server route called
  through it returns 404 (GET → route lookup fails) or 415 (POST body without
  JSON Content-Type). Always pass both explicitly:
  `this.api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' } })`.
- A POST that flies from curl/Python but 415s from the page is the missing
  Content-Type, not an auth problem.
- Confirm the server route's verb first: `grep "def do_GET|def do_POST" server.py`
  around the path — the handler may only exist in one verb.

## `_merged_env()` re-reads .env per call — env changes are LIVE

`windows_fib_station_server.py` `_merged_env()` calls `_parse_dotenv(PROJECT_ROOT
/ ".env")` on EVERY call. Setting `.env` vars (e.g. `FIBO_CHAT_MODEL`) needs NO
server restart — verify by calling the endpoint that echoes the value
(e.g. `/api/agent/chat-fast` returns `model:` in its JSON) and confirming it
matches what you wrote.

## UI state persistence pattern

Persist user-visible UI state (expanded card, side tab) to localStorage under
prefixed keys (`fibo-live:expandedId`, `fibo-live:sideTab`): read at init into
`let saved*` vars, write on every change. This survives refresh/navigation
without any server reload and keeps the deck component-scoped.

## Server AI-insight endpoint pattern

`/api/overseer/insight` (POST, returns `{combined, insight, source}` where
`source: 'openrouter_free'`) is the canonical free-model performance read. The
frontend poll fires it on an 8.4s boot delay and 5-min cadence, stores the text
in `a.combined.insight` via setState, and the Overseer card renders it with an
inline numbers-only fallback until it lands.
