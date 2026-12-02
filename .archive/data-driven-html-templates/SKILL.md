---
name: data-driven-html-templates
description: Use when generating HTML+schema+blank+mock template bundles.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [html, template, schema, json, generator, data-driven, verification]
    related_skills: [html-artifact, claude-design, spec-driven-development]
---

# Data-Driven HTML Template Bundles

Deliverable class: an HTML renderer plus a JSON Schema, a blank packet (complete
structure, all fixed slots pre-created), and a mock packet (demo data covering
every visual state) that correspond **exactly** — values change daily, structure
never does.

## When to Use

- User asks for a reusable **template + schema + blank + mock** deliverable set,
or an HTML view that "software will populate deterministically" / "every field
already exists, data comes later".
- Spec says structure is immutable while values change per period (desk packets,
reports fed by pipelines, dashboard exports).
- **Not** for static explainers/reports (`html-artifact`) or visual-design
exploration (`claude-design`); those emit one HTML file with no data family.

## Procedure

1. **One field spec as single source of truth** (small Python module(s)):
   ordered `(key, label, kind)` tuples per section, plus enums, plus static legend
   text. Kinds: `text num money pct time id enum state`. Split into two small
   files by packet-level vs. cycle-level sections when it grows past ~8K tokens.
2. **Value model:** every leaf is either a scalar (AVAILABLE, display it) or
   `{"state": "..."}` (PENDING / UNAVAILABLE / UNKNOWN / NOT_APPLICABLE / FAILED /
   STALE / NO_TRADE / AWAITING_OUTCOME / ZERO). ZERO is a value, never missing.
   When reading status, handle both keys: pending leaves have no `value` key.
3. **Generate all four artifacts from the spec** — schema (properties emitted
   per section), blank (every field present as `PENDING`, fixed slot arrays
   pre-built programmatically), mock (blank + overrides), render-spec (embedded
   in the HTML). Never hand-edit the outputs; edit the spec and regenerate.
4. **Assemble the HTML from small parts** (head/CSS, body markup, renderer JS)
   via an assemble script that injects spec + blank JSON into a `<script>` tag.
   Each part file stays under ~8K tokens (see pitfall).
5. **Renderer is data-driven:** it walks the spec and never hardcodes field
   names. Fixed-slot rows (e.g. 195 two-minute cycle bars) render as compact
   PENDING bars; populated records become lazily-built expandable cards so a
   huge pre-created DOM stays fast. Ship blank embedded so the file opens
   standalone; add a Load-JSON button to swap in mock/real data.
6. **Mock covers the spec's full visual-state checklist** (pending, populated,
   unavailable source, stale/warning, win, loss, rejected, partial fill,
   carryover vs. today rows, blue reference event, split-frame context, closed
   end-of-day section). Write the checklist as assertions, not prose.
7. **One runnable parity test** (assert-based, no framework): parse all JSON;
   assert schema↔blank key parity per section, exact counts and boundary values
   of fixed slots (first/last timestamp), the mock state checklist, and HTML
   integrity (section anchors present, `<script>` tags balanced, file ends with
   `</html>`). Run it after every regeneration.
8. **Verify in a browser:** load blank AND mock; assert DOM counts (cards, rows,
   slot bars) and control behavior (jump/search/collapse) via DOM queries; check
   for console errors.

## Pitfalls

- **Any single write over ~8K tokens can stream-timeout and never land.** Split
  large generation into small part files concatenated by a build script — the
  transport, not the content, is the limit, so retrying the same big write fails
  the same way.
- **Generate, never hand-sync.** N copies of the same field list (HTML, schema,
  blank, mock) drift within one edit cycle; derive all of them from one spec so
  correspondence is structural, then prove it with the parity test.
- **Verify clipping with DOM measurement, not screenshots alone.** Ground truth
  for overflow is `document.documentElement.scrollWidth` vs. viewport plus a
  bounding-rect scan (skip elements inside horizontal-scroll wrappers — wide
  data tables are supposed to scroll there); use screenshots for layout/quality
  judgement only.
- **A DOM with hundreds of expandable sections can wedge full-page screenshot
  calls.** Collapse all open sections first; if capture still times out, fall
  back to a one-shot headless browser screenshot (Edge/Chrome `--headless
  --screenshot=<path> <file-url>`) and re-verify programmatically.
- **State display must be explicit, never blank ambiguity:** empty data renders
  the state token or a `PENDING — no rows` cell; missing sections are never
  removed from the template.

## Worked instance

`C:\Users\germi\Desktop\fibstation-packet\` — regen pipeline: `gen/build.py`
(schema + blank) → `gen/mock_part1.py` → `gen/mock_part2.py` (mock) →
`gen/assemble.py` (master HTML) → `gen/test_packet.py` (parity + state checks).