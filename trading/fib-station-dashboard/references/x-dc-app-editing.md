# Editing the x-dc inline app (index.html) safely

The Fib Station dashboard's ONE inline app script is a
`<script type="text/x-dc" data-dc-script ...>` block (near line 231k of
index.html), NOT a plain `<script>`. Plain `<script>` tags near the top are
comment-wrapped skeleton/support markup. Everything below is a class rule a
future session must apply before claiming an edit is "working".

## Real syntax check (not `new Function` / `vm.Script`)

Extract the x-dc block and run node --check:

```
python -c "import re; h=open(r'C:\index.html',encoding='utf-8',errors='replace').read();
m=re.search(r'<script type=\"text/x-dc\"[^>]*>([\s\S]*?)</script>', h);
open(r'C:\Temp\fibcheck.js','w',encoding='utf-8').write(m.group(1))
"
node --check fibcheck.js
```

- Naive `<script[^>]*>` regex hits the comment-wrapped skeleton or the external
  `support.js` module → false OK or 0 bytes. The browser's own parser rejects
  bad code with `Root: Unexpected token ')'` in the page; `new Function()` and
  `vm.Script` are NOT real parsers for top-level-statement scripts and can pass
  a file the browser fails.
- Re-run the check after EVERY structural edit (method removal, block
  replacement), not just content edits. A sliced-out method removal can leave an
  orphan fragment (e.g. `).catch(() => {});  }`) that breaks parsing.

## Boot-death symptom = ~1K-char page, zero JS errors

Rendered body is only the header/menu (~1.0-1.4K chars), no console error, no
cards: a ReferenceError was thrown in the component constructor. Every
identifier used in the `this.state` initializer must be declared ABOVE it.
Classic case: `savedExpandedId`/`savedSideTab` used in state init but never
`let`-declared — half-landed localStorage-restore injection. Register
persistence reads (declarations) AND state-init fields in the SAME pass.

## Silent card-map death on a missing variable

A render map (`balanceStr`, `pnlStr`, ...) throwing ReferenceError stalls the
whole deck and surfaces only as sub-1K text. Before referencing any computed
value, verify the name exists: grep declaration count vs use count. Real
names: `avgWin` (exists), `avgWinRate` (invented, 0 declarations). Same class
as the a3Ok block-scope bug — undeclared identifier in the render path.

## Deck-card skeleton ids

The Overseer card is `mkSkeleton('default', 'Hermes-Overseer', ...)`. Gate
card-specific rendering on `a.id === 'default'` — `'hermes'` never appears in
the deck, so that branch silently falls to UNAVAILABLE.

## POST-only server routes vs the api() helper

The Python server implements routes like `/api/overseer/insight` ONLY in
`do_POST`. The frontend `this.api(path, {opts})` helper defaults to `fetch`
GET → 404, caller sees silent null. Always pass `method: 'POST'`.

With method set, add `headers: { 'Content-Type': 'application/json' }`
explicitly in the caller opts — `_apiSend` adds only the CSRF header, never
Content-Type, so the server rejects with 415 and the feature stays broken
(insight pending forever).

## Display fallback must never write the prefetch cache

If an inline pending-text fallback persists into the same localStorage key
that the loader checks for a 5-min TTL before calling the server, the real
server response can never replace it. Display-only fallbacks return text;
ONLY the server response may persist.

## Reuse the existing combined component; keep cards scoped

Combined figures already exist as `totalBal`/`totalPnl`/`avgWin` in renderVals
(the same inputs as the equityKpis KPI rail). User preference for this app:
- Account cards show ONLY their own balance; the Overseer ('default') card
  shows the COMBINED values.
- Snapshot updates refresh only the related components — never reload the app
  or server.
- UI state (expandedId, sideTab, ...) survives restarts/refreshes/navigation
  via localStorage; data is lazy-loaded.
- "there is already ui component that renders combined values. just copy it" —
  reuse existing computed values instead of building parallel plumbing.

## Endpoint facts (verified)

- `/api/overseer/insight`: POST-only; returns `{combined, insight, source}`
  where insight is a free-model AI performance read; source `openrouter_free`.
- The Overseer card consumes it via poll (8.4s boot delay, then 5-min) — the
  poll stores result into `a.combined.insight`; card renders it through
  `combinedInsight`; missing case shows a pending fallback.
- Serve check: server reads index.html fresh off disk; when a stale page is
  suspected, verify `served == local` before blaming the browser cache; use
  use CDP `Page.addScriptToEvaluateOnNewDocument` for error traps that survive
  navigation and `Network.setCacheDisabled` for true cache bypass.

  ## Template expression engine has NO ternary or concatenation

  The DC template engine (`support.js` `resolve()`/`resolvePath()`) evaluates
  only paths, string/number literals, `==`/`===`, `!`, and parens. A template
  ternary `{{ x ? 'A' : '' }}` or concatenation `{{ a + b }}` interpolates to an
  empty string SILENTLY — no error, no console noise, test passes. Compute any
  conditional display text in `renderVals()`/`view()` as a plain string field
  (`expanding: pulse ? ' · EXPANDING' : ''`) and render `{{ field }}`.

  When a templated label never shows despite tests passing: grep the template
  for ternaries FIRST, and make the test assert the rendered TEXT, not just a
  class count — a class assertion cannot catch a dead interpolation.
