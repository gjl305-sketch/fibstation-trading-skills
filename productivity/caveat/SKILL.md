---
name: caveat
description: Strip token bloat from long sessions; cut context up to 75%.
---

# Caveat — Token-Bloat Stripper

Strips token bloat out of long sessions, reducing context consumption by up to
~75%. The goal: keep full technical substance and routing signal while dropping
the dead weight that accumulates across many turns.

Target the big three sources of bloat:

1. **Verbose skill descriptions & bodies** — over 60% of a typical skill body is
   non-actionable background/examples. Keep routing descriptions to one tight
   trigger-first sentence; move detail into references loaded on demand.
2. **Repeated context** — past tool outputs, old attachments, stale results that
   re-enter every turn. Strip/stub them rather than re-sending wholesale.
3. **Verbose replies** — drop filler (articles where ambiguous, pleasantries,
   hedging, play-by-play narration) while keeping code, commands, errors, and
   technical terms byte-exact.

## When to use

- User asks to reduce tokens / "context saving" / "compress session" / "keep
  it tight" / "less bloat".
- Before compacting or when a long session is nearing its window.
- When compressing a memory/notes file for future sessions (input tokens).

## Rules

- **Never strip technical substance.** Code, function/API names, CLI commands,
  exact error strings, paths, and numbers survive verbatim.
- **Never touch the routing signal.** A skill's `description` must still match
  the right trigger; truncation that breaks routing is not savings, it is
  breakage.
- **Preserve byte-exact anything the next step depends on.**
- Save a backup (`.original.md`) before overwriting a memory file; compression
  must be reversible.
- Dark-mode / design / exact wording constraints (user prefs) are NOT bloat —
  keep them.

## Compression tactics (descending value)

1. Kill repeated/stale tool results and attachments first (biggest win).
2. Collapse verbose skill bodies: core rules stay, examples/templates go to
   references or get summarized.
3. Tighten prose: fragments OK, short synonyms, no narration of what you just
   did, no "sure / of course / happy to" openers.
4. Compress memory/notes files so every future session starts smaller.

## Honest numbers

Caveman-store benchmarks: ~46% input savings on compressed memory files; ~65%
mean output reduction on replies (range 22–87%). Claims of "75%" are the upper
bound, so measure, don't repeat the marketing number. On already-terse
workloads savings can be near zero or negative — only compress where the
material is actually verbose.
