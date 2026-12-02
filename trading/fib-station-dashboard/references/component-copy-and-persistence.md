# Component Copy, Lazy Persistence, Model Routing, DiagFirst (reusable)

Class-level patterns validated 2026-09-06 on Fib Station (`index.html` line ~6741).

## Copy an existing combined component (don't invent custom plumbing)

When an agent card (e.g. Hermes-Overseer) needs a combined/aggregate figure,
re-use the existing KPI component rather than adding a custom `combined` field
that causes `ReferenceError` (block-scoped `const a2Ok` / `a3Ok` not visible in a
new `else` branch of `loadAgents()`):

- Source: `renderVals` computes `totalBal`, `totalPnl`, `avgWin`, summing only
  agents matching `^hermes-trading(?:-2|-3)?$`. That is the `equityKpis`
  component — copy it, don't invent custom plumbing.
- Card `balanceStr` (Overseer only — gate on `a.id === 'default'`, the Overseer
  skeleton id, NOT `'hermes'`; account cards keep their own `a.balance`):
  `(totalBal > 0 ? '$' + this.fmt(totalBal) + ' (COMBINED)' : 'AWAITING DESK SNAPSHOTS')`
  plus pnl with an explicit `\u2212$` negative branch and `avgWin` for win rate.
- The variables are `totalBal`, `totalPnl`, `avgWin` — `avgWinRate` does NOT
  exist. Copy declarations out of `renderVals` verbatim instead of guessing a
  plausible name; a wrong name throws ReferenceError inside the `loadAgents()`
  map and freezes the whole deck.
- Overseer's own stat rows may stay UNAVAILABLE by design: it carries
  `balance: null` / no broker snapshot, so `hasAccountSnapshot` is false for it
  — never route Overseer display through that flag.
- Never add custom `Object.assign` plumbing in `loadAgents()` that relies on
  variables scoped to other branches — revert and copy the KPI component.

## Lazy persistence (no server/app reload on refresh/navigation)

Legacy `x-dc` dashboard (`index.html`) has NO built-in persistence. Add it
locally:

- Read on init: `localStorage.getItem('fibo-live:expandedId')`,
  `fibo-live:sideTab`, `fibo-live:equityView`, `fibo-live:alerts`,
  `fibo-live:streamDown`.
- Save on change: `setState({ expandedId: id })` → `localStorage.setItem(...)`.
- Declare saved values BEFORE the `this.state = {` initializer that uses them
  (`sideTab: savedSideTab`, `expandedId: savedExpandedId || null`). A use
  before declaration throws at construction — the app dies before any error
  hook can attach, leaving every panel on its skeleton spinner.
- Key namespace: `fibo-live:<key>`. Other namespaces in React SPA (`fib-station:v1:`)
  are unrelated.
- Snapshot updates are COMPONENT-scoped: the snapshot map updates the card
  vals only; the server (`window.py`) continues independently. No `Page.reload()`
  or server restart for a snapshot refresh.

## DiagFirst — never kill PIDs without proof

Confirm PID identity (`netstat + process` + `Threads.Count` bounded vs fatal
wedge at 197) before stopping anything. The Python parent→child chain
(`hermes.exe` → venv python → `uv python` running gateway or supervisor) is by
design, not a zombie. A supervisor's `self-dup-guard` kills older instances
safely — use the supervisor's manual-restart (`start-fib-station.ps1`) rather
than `kill -f`. The user's correction: "next time fix root cause before
accidentally shutting yourself down."

## Free / lowest-cost OpenRouter model routing

Verified working (no cost / lowest-cost):
- `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (deriver reasoning)
- `openai/text-embedding-3-small` (embedding, 1536-dim, free via OpenRouter)
- `deepseek/deepseek-v4-flash` (user-selected 2026-07-20, lowest-cost reasoning)
- `openrouter/deepseek-v4-flash` (CopilotRuntime 3001, free chat path)

Routing table:
| Surface | Endpoint / container | Model | Note |
|---|---|---|---|
| Chat / pop-up | CopilotRuntime 3001 (BuiltInAgent) | deepseek-v4-flash FREE | bind pop-up to runtime |
| Charts / generations | AG-UI SSE `/api/ag-ui/events` → `renderAguisurfaces()` | n/a (data-URI SVG + Yahoo chart) | emit before LLM |
| Deep insight | OpenRouter via CopilotKit 4201 | nemotron-3-nano FREE | lazy-cached (`fibo-live:insight`) |
| Deriver (memory) | Honcho deriver (port 8000) | nemotron-3-nano FREE | no separate Ruflo server needed |

Don't create a new endpoint for trading execution — reuse existing profile MCP
routes (Alpaca paper / Tradier live / Moomoo SDK) through the profile scripts.
Don't launch a separate Ruflo MCP server — Honcho `api` + `deriver` containers
already host AgentDB + autopilot + embeddings.

## Wire a POST-only server route through `this.api()`

`this.api(path, opts)` (index.html `_apiSend`) does NOT default to POST and does
NOT add a JSON content type. A route implemented only in `do_POST` fails silently
when called through it:

- No `method` → `fetch` defaults to GET → **404** (route not in `do_GET`), and
  the response is empty, so the card never updates.
- `method: 'POST'` but no header → **415 Unsupported Media Type** — the server's
  body parser rejects the request.
- Correct call: `this.api(path, { method: 'POST', headers: { 'Content-Type':
  'application/json' } })`. Diagnose a no-op card by hooking `window.fetch`
  BEFORE reload and reading the actual status codes in `window.__net`.

## Inline fallback must NOT write the throttle cache

If card render writes a display-only fallback into the same `localStorage` key
that gates the server refresh (e.g. `fibo-live:insight` with a 5-min TTL), the
next poll sees fresh-enough cache and the real server data never replaces it.
Display-only fallback text returns early WITHOUT `setItem`; only the server
response writes the cache.

## Real syntax check of the x-dc inline script

`index.html` has THREE script blocks; a naive `/<script>([\s\S]*?)<\/script>/`
extract grabs the wrong one and `node --check` passes on a file that the browser
rejects with "Root: Unexpected token ')'":

- Only `<script type="text/x-dc" ...>` contains the app code (the other two are
the `support.js` module tag and a comment-wrapped skeleton).
- Extract with `/<script type="text/x-dc"[^>]*>([\s\S]*?)<\/script>/`, write to
  a temp `.js`, then `node --check` THAT file. `vm.Script` on the wrong block
  is a false positive — it evaluates the module tag's contents, not the app.
- Removing a method by boundary search can clip a trailing
  `).catch(() => {});
  }` orphan when the next method starts with `async loadX()` — always node
  --check the REAL block after any block removal and re-verify in a fresh tab
  (stale tabs keep the old script and mislead).
