# Getting real signal out of the browser console (zero-build `x-dc` deck)

Applies to Fib Station's deck (`index.html` + `support.js`, a hand-rolled `x-dc`
template engine) and to any headless-browser verification you write against it.

## Never file a console error as "pre-existing noise" without proving it

A defect shipped in your own commit reads exactly like background noise, and the
session cost of this misfiling is enormous: you assert a clean state, deploy,
and the bug is live. Prove attribution before you say anything about an error's
origin.

```bash
# same probe, two refs — the count difference IS the attribution
git show origin/main:index.html | grep -c 'onError="{{'   # 0
grep -c 'onError="{{' index.html                          # 4  <- yours
```

If the pattern is absent from trunk and present at HEAD, it is yours, full stop.
When in doubt, prefer the hypothesis that assigns the error to your own recent
change, and then disprove it with evidence rather than adopting it as a
convention.

## Browser-fired vs React-fired template attributes

The deck's normal idiom is `onClick="{{ handler }}"` (~180 occurrences) and
that form is **fine**: React installs a real listener after mount, and a click
before then is simply ignored. Two attribute classes are different and both
break silently during the stream / first-paint pass, when the template is still
a raw string in the DOM:

| Attribute | Who fires it | Consequence while unresolved |
|---|---|---|
| `onerror` | **the browser**, on a failed image load, at any time | `ReferenceError: <scope var> is not defined` — the browser evaluates `aln` |
| `src` | **the browser**, as a URL | `GET /%7B%7B%20x.y%20%7D%7D` → 404, image never resolves, badge left incomplete |

**Rule: an `<img>` must never carry a template expression directly in `src`, and
never carry an inline `onerror`.** Put the URL in a `data-` attribute (the
browser never fetches a `data-` attribute) and promote it to `src` in one
post-mount pass, reading `this`-scoped values from the component instance:

```js
const promoteLogos = () => {
  document.querySelectorAll('img[data-logo-src]').forEach((img) => {
    const url = img.getAttribute('data-logo-src');
    if (!url || url.indexOf('{{') !== -1) return;   // still unresolved
    if (img.dataset.logoPromoted === url) return;    // already applied
    img.dataset.logoPromoted = url;
    img.src = url;
  });
};
promoteLogos();
this._logoTimer = setInterval(promoteLogos, 2000);   // clearInterval on unmount
```

A one-shot pass is not enough: components that mount later resolve after your
first sweep, so the pass has to repeat (cheaply, idempotently) or late rows
never load.

**Key the failure latch by URL, in both places.** The browser keys an image
error by its resolved `src`; if `logoBadge()` latches by symbol instead, every
re-render refetches the same dead logo forever.

## Delegate what the platform fires

One capture-phase document listener replaces N inline attributes and is
lifecycle-clean:

```js
document.addEventListener('error', this._onLogoError, true);   // capture: error
// ...
document.removeEventListener('error', this._onLogoError, true);
```

## Write a structural gate, and prove it can fail

Functional and DOM-presence checks pass while these defects are live — the UI
looks correct in every run. The gate must assert the *structure* that broke:
no browser-fired inline `onerror`, no template expression in an `<img src>`,
the delegated handler exists and is removed on unmount, the latch key matches,
every referenced asset exists on disk.

**Then reintroduce the defect and confirm the gate fails.** A gate that has only
ever passed is untested, and an untested gate is worse than none because it is
cited as evidence. Two more traps when writing one:

- Strip comments before grepping the source, or the gate trips on its own
  documentation of the pattern it bans.
- Assert the *intent* (`href` points into the assets dir), not a brittle exact
  match that a harmless `./` prefix breaks.

## Classify third-party errors, and do not hide them

Screenshots and a DOM-node check are not proof a surface rendered — that
acceptance passed in every run while four exceptions were live. Drive the real
DOM and assert computed style and hit-testing.

When an exception has no stack, enable the `Log` domain to see the actual
request, and bisect by *stage* to find what triggers it:

```js
await send('Runtime.enable'); await send('Page.enable'); await send('Log.enable');
// sample the count after: deck load -> open mode -> each expansion stage
```

A count that is identical at deck load and at every stage means the surface you
suspected is not the source. A count that only rises when you open the mode
means it is. Do not attribute an error to a component because that is what you
just wrote.

Classify third-party noise by URL so it stops reading as first-party, but keep
it visible in the report — never filter it out of the record.

## CDP harness: never hard-code the debug port

A fixed port collides with any other run or a live Chrome, and Chromium then
never opens it, surfacing as `no usable page target (saw: )`. Default to an
OS-assigned port and read the real one back off stderr, which requires
`stdio: ['ignore','ignore','pipe']` — a hard-coded port needs no stderr and
turns the port-0 default into a silent hang, so bind the wait to a timeout:

```js
port = await new Promise((resolve, reject) => {
  let buf = '';
  const timer = setTimeout(() => reject(new Error('no devtools port')), 30000);
  proc.stderr.on('data', (c) => {
    buf += c.toString();
    const m = buf.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/);
    if (m) { clearTimeout(timer); proc.stderr.off('data', onData); resolve(Number(m[1])); }
  });
});
```

Also: newer Chrome exposes a non-page `browser_ui` toolbar target that sorts
first — exclude `chrome:`/DevTools targets, and give every CDP call a deadline
so a hang reports instead of freezing the run.

A minimal CDP client accumulates frames correctly only if each pass consumes
the *current* buffer: binding `const data = this._buf`, shrinking `this._buf`,
then testing the stale `data.length` is an infinite loop on trailing bytes.

## Answer "should we adopt <framework>?" against the real build setup

Check before proposing any framework: `package.json`, `node_modules`, and a
bundler config. This deck has **none** — it is served straight from a Python
static server, so every React/Svelte/Tailwind-based library is unavailable, not
merely unconfigured. Recommending one is proposing a migration of a live
trading dashboard, and it must be priced that way, never as a "phase 1 install".

The zero-build answer is usually native platform features or a few lines of
assert-based gate, which ship the same day with no build step.
