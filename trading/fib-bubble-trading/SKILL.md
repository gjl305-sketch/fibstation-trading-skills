---
name: fib-bubble-trading
description: "Use for Fib Station Bubble Trading mode or its harness."
---

# Fib Station — Bubble Trading

## Deploy source of truth

The Fly app `fibstation-equities` builds **only** from
`gjl305-sketch/fib-station-v2` @ `main`. Deploy tree on disk:
`C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23`.

Do **not** deploy from `gjl305-sketch/fibstation-equities`. That repo is
authoritative for the Vercel frontend only; its `hub/**` is a one-way mirror
of this tree, and its own AGENTS.md says "build it, don't deploy from it."

The branch `deploy/fly-fibstation` referenced by a stale AGENTS.md **does not
exist** on the remote. `git ls-remote --heads origin` returns only `main`,
`feat/bubble-trading`, `archive/pre-consolidation-2026-09-28`.

Verify the live build source instead of trusting any doc:

```bash
curl -s https://fibstation-equities.fly.dev/api/health | grep -o '"server_source_sha256":"[a-f0-9]*"'
sha256sum scripts/windows_fib_station_server.py     # must match
```

## Modes and stages

Entered from the existing flip-clock `◉ BUBBLES` control — do not rebuild the
clock. Four reversible stages, preserving ticker, quantity and ticket state:

0. bubble field (φ logarithmic spiral, `r(θ) = r₀·φ^(θ/2π)`, size ladder `Q(n)=φ^(n/4)`)
1. compact quick-action panel (qty, presets, buy/sell, swipeable previews)
2. exactly half-screen
3. full-screen TradingView workspace

Esc steps back one stage at a time. Live movers/quotes/holdings and
`POST /api/desk/command` are authoritative; the mode adds no data feed, no
trading engine and no second order route. Batch submission always needs
explicit confirmation.

## Brand assets

`assets/brand/` — `phi-icon.png` (favicon), `phi-orb-blue.jpg` (header mark),
plus `phi-lattice-warm.jpg` / `phi-lattice-light.jpg`, which are served but not
yet placed in the UI pending a design decision.

## Verification

```bash
node assets/bubble-trading.test.js                  # φ geometry
node scripts/increment-one-gate.js                  # structural regression gate
BT_DECK=https://fibstation-equities.fly.dev/ BT_SHOTS=1 \
  BT_OUT=<dir> node scripts/bubble-harness/shoot-deck.js   # real-deck CDP run
```

`shoot-deck.js` defaults to an OS-assigned CDP port and reads the real one off
Chromium's stderr; pass `BT_CDP_PORT` only when you need a known port.

## Gotchas that cost real time

- **An `<img src="{{ ... }}">` is fetched by the BROWSER as that literal
  string** while the deck streams, before `sc-if`/`sc-for` compile. Logo URLs
  live in `data-logo-src` and are promoted to `src` after mount. Never put a
  template expression directly in `src`.
- **An inline `onerror="{{ }}"` is evaluated literally too** — the browser
  fires it for a failed image load, unlike React-fired `onClick`. It is gone;
  one delegated capture-phase listener replaced four.
- `scripts/windows_fib_station_server.py` has **uncommitted user work**
  (ETag/304 caching). Do not stage, revert, or bundle it.
- `*.exe` is in `.dockerignore` because a 111 MB Windows installer was being
  copied into the Linux image by `COPY . /app` (224 MB → 107 MB).
- 4 console errors on the live deck come from TradingView's own
  `embed-widget-advanced-chart.js`. They are third-party, not ours.

## Risk policy

`broker_adapters.py` `HARD_STOP_PCT = 0.10` is house canonical. `crypto_strategy.py`
sets `target_pct: None` ("no fixed profit target; trail owns the exit"), but
Bubble Trading sends a `+φ−1` take-profit. **Unresolved mismatch** — consume an
authoritative setting when one exists; do not invent a competing policy.
