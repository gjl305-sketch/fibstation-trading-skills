# Fib Station Runtime JS Crash — Capture + Fix Recipe

## Symptom

- Dashboard renders (blank-but-rendered), user pastes console error
  "can not read props of undefined" (or any "X is not defined" style error).
- A post-load `browser_console()` / Log-domain read comes back EMPTY — the
  crash fired on an early async poller tick and was swallowed as an unhandled
  promise rejection.

## Deterministic capture (hook BEFORE reload)

```python
# browser_exec style
cdp('Runtime.enable')
cdp('Runtime.evaluate', expression='''
window.__errs = [];
window.addEventListener('error', function(e){ window.__errs.push({msg: e.message, ...}); });
window.addEventListener('unhandledrejection', function(e){
  var r = e.reason || {};
  window.__errs.push('PROMISE: ' + (r && r.message ? r.message : String(r)));
});
''')
cdp('Page.reload')
import time; time.sleep(35)   # full poller cadence — loadAgents at 0s, others 30s/45s/60s+
print(cdp('Runtime.evaluate', expression='JSON.stringify(window.__errs)'))
```

A `PROMISE: ...` entry is the smoking gun: ReferenceError/TypeError inside an
async method. Anything is better than `bodyText` reads of a rendered page.

## Root cause the capture found

In `index.html`'s inline `loadAgents()` map callback:

```js
} else if (a.id === 'hermes-trading-3') {
  const a3Ok = alpaca3Account && !alpaca3Account.error;  // block-scoped here
  const a3Equity = a3Ok ? parseFloat(...) : 0;
  ...
} else {
  // default = Hermes-Overseer — renders FIRST in deckOrder
  if (a3Ok) Object.assign(patch, { ... });   // ReferenceError every poll
}
```

`deckOrder: ['default', 'hermes-trading', 'hermes-trading-3', 'hermes-trading-2', ...]`
means the default agent's `else` branch ran FIRST → guaranteed crash on every
`loadAgents()` tick, not a race.

## Fix

Hoist `a3Ok` to the top of the map callback so every branch sees it:

```js
const a3Ok = alpaca3Account && !alpaca3Account.error;
if (a.id === 'hermes-trading') { ... }
else if (a.id === 'hermes-trading-2') { ... }
else if (a.id === 'hermes-trading-3') { const a3Ok = ...; ... } // may keep inner
else { if (a3Ok) ... }
```

## Windows CRLF byte-fix trap

`index.html` is CRLF. The `patch` tool can report success but the byte content
stays unchanged (indentation still mangled on disk). Fix precisely:

```python
raw = open(path, 'rb').read()
old = b"                  };\r\n                  const a3Ok = ..."
new = b"        };\r\n        const a3Ok = ..."
assert raw.count(old) == 1
open(path, 'wb').write(raw.replace(old, new))
```

Verify with a BYTE read (`rb`), not a text read — `\r` is invisible in text
output but breaks identical-string search/replace.

## Session-cookie-gated API probing

Routes like `/api/data/desk-snapshots` return 403 to plain `requests.get`.
Seed the session first:

```python
import requests
s = requests.Session()
s.get('http://127.0.0.1:5000/')                    # seeds fib_csrf + fib_session
r = s.get('http://127.0.0.1:5000/api/data/desk-snapshots')  # 200 JSON
```

- 403 on a gated route = by design.
- 404 on a route the frontend calls = real missing-handler bug.
- API path returning the app's HTML (not JSON) = fell through to SPA fallback.

## Post-fix sweep

After the hoist, sweep the same inline script for OTHER unguarded nested reads
inside `.map`/`.filter`/`.find` callbacks:

- `a.telegram.X`, `a.trades.slice`, `a.chat.map` — agent skeletons set
  `telegram: null` and `chat: []` at init; reads MUST be guarded
  (`a.telegram ? ... : ...`, `Array.isArray(...)`).
- Regex `\.map\((\w+) => \1\.(\w+)\.(\w+)`; skip matches already protected
  by nearby `&&`, `?.`, or `||`.

Verified result: 0 errors over a 35s window after the hoist.

## Freeze without any console error — wider symptom signature

A second variant presents differently: ENTIRE deck (all panels) stuck on
skeleton spinners, `body.innerText` tiny (~1,000 chars), zero console errors,
AND fresh data confirmed via same-origin `fetch('/api/data/desk-snapshots')`
from the page. That means the crash is at CONSTRUCTION time (state
initializer) or in the synchronous `loadAgents()` map — the app dies before
any hook can attach, so capture finds nothing. Two causes of this class:

1. Use-before-declaration in the state initializer (e.g. `sideTab:
   savedSideTab` present but `let savedSideTab` never declared above it).
2. A wrong identifier inside the `loadAgents()` card-vals map (e.g. reading
   `avgWinRate` when the real renderVals variable is `avgWin`).

Diagnosis order that works: (a) prove the data path from the page
(same-origin fetch), (b) statically verify every identifier the last edit
introduced — for each name count `\b<name>\b` uses vs `(const|let|var)\s+\b<name>\b`
declarations; uses > 0 with decls = 0 is the freeze, (c) syntax-gate the
inline script with `node -e "new (require('vm').Script)(<script>)"` —
`new Function()` false-positives on top-level statements, and `vm.Script`
passing does NOT catch use-before-declaration, so the decl-count grep is
the only check that catches it.

## Wrong id gate — silent stale branch, looks like stale cache

Card-specific display must gate on the agent's REAL skeleton id
(`mkSkeleton('default', 'Hermes-Overseer', ...)` — the Overseer is `'default'`,
NOT `'hermes'`). A wrong id gate does not crash: it silently renders the
stale/else branch, which looks exactly like "the server is serving old code"
or "browser cached old JS". Before suspecting cache, confirm what the page
actually runs (`[...document.querySelectorAll('script')].map(s =>
s.textContent).join('').includes('<new string>')`) and check the id gate.

## Browser-side cache vs server content

Confirm served-vs-local equality at the BYTE level (hash both), and remember
MSYS `urllib` reads and `curl` may differ in trailing-newline/encoding —
compare hashes, not `==` on decoded text, before concluding a stale cache.
Disable cache via CDP (`Network.setCacheDisabled`) for truth-test reloads.

