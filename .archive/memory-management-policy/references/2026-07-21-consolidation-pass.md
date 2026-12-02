# 2026-07-21 — Memory Consolidation Pass (full transcript)

Captured so the next session can see the exact workflow that works, and the
failure modes to avoid.

## The user request

Three requests in sequence:
1. "now after everything is archived you can free up memory tool. to preserve functionality"
2. "consolidate condense and export, clear for new but with strings to everything else.. keep important facts"

Translated: reduce memory tool usage, keep all the durable facts accessible
via short index entries (paths, IDs, names), and re-export the canonical
state to Desktop so it survives even if the host is wiped.

## The 3-pass workflow that worked

### Pass 1: Inventory (read-only)

Confirmed the existence and freshness of every store:

- 10 file-based memory stores (SOUL.md, context-notes.md, shared-notes.md, prefill_boot.md, profile-level equivalents, memories/MEMORY.md, profile SOUL.md, profile personal.md)
- 5 originals/rollback targets (SOUL.original.md, context-notes.original.md, shared-notes.original.md, prefill_boot.original.md, honcho.json.before-2026-07-21-cleanup)
- 1 Desktop export folder (C:\Users\germi\Desktop\hermes-memory-export-2026-07-21-1925-CT\)
- 1 honcho.json runtime config + 1 backup
- All other config (config.yaml, alert.txt, SUMMARY.md, hermes-fib-audit-2026-07-14.md, cron-inventory-2026-07-14.md)

The inventory step is critical: the strings in the new index entries have
to be ACCURATE. I read the current memory tool state from the error
response, listed all current entries with sizes, and only after that started
compressing.

### Pass 2: Compress memory tool to 6 index entries

Before: 8 entries, 3,938/4,000 chars (98% full, no headroom)
After: 6 entries, 2,328/4,000 chars (58% full, 1,672 chars headroom)

The 6 entries:
1. **USER** — profile facts (germi, 39, CT, self-taught, Linear UI, Telegram, price-first momentum)
2. **POLICY** — append-only rules, .original.md, diagnosis-first rule
3. **FILES** — all paths to memory stores (the index)
4. **DESKTOP EXPORT** — the folder path
5. **STATE** — runtime state snapshot (PID 4332, 5 Docker, ports, 3 active Honcho peers)
6. **TRADING** — hours, stop-loss, multi-day runner, ATR ratchet, SEC EDGAR

Each entry is 1-2 lines of `key: value` strings. No prose, no narrative, no
duplication of the file content. The files are canonical; the memory tool
is the index.

### Pass 3: Re-export to Desktop

Updated the existing export folder rather than creating a new one:

- README.md: 2,413 bytes — restore guide, memory tool state, consolidation notes
- EXPORT-MANIFEST.json: 6,742 bytes — file inventory + consolidation notes
- All canonical files (24 files, ~302KB total)
- Strings confirmed working: paths, peer IDs, port numbers

## Failure modes seen this session (and avoided on the retry)

### 1. Batch operations silently fail on string mismatch

First patch attempt failed because the DIAGNOSIS-FIRST entry had `→` (unicode
arrow) in the actual entry but I had typed `->` (ASCII arrow) in my
old_string. The error message gave the actual entry text, I copied it
exactly, the patch succeeded.

**Lesson:** When a batch memory operation fails with "no entry matched",
the error usually includes the EXACT current text. Copy it character-for-character
including unicode characters, punctuation, and trailing whitespace.

### 2. Python f-string crashes on em-dash

`"""text with em-dash %s"""` failed with `ValueError: unsupported format
character '?' (0x2014)`. The em-dash got interpreted as a format specifier.

**Lesson:** Use `.format()` instead of `%` for any string that may contain
non-ASCII characters. Or use raw strings (`r"""..."""`).

### 3. Em-dash also crashes `os.path.expanduser`? No — but unicode escapes do

`\U` escape sequences in a normal string get interpreted as a unicode
escape. If the file path or content has `\u` followed by something that
isn't a valid hex, the script crashes with a SyntaxError.

**Lesson:** Use raw strings (`r"..."`) for Windows paths that might contain
backslashes followed by non-hex characters. Or use forward slashes.

### 4. `urllib.request.Request` doesn't accept `timeout`

```python
req = urllib.request.Request(url, timeout=3)  # TypeError
```

The `timeout` kwarg goes on `urlopen()`, not on `Request()`:

```python
req = urllib.request.Request(url)  # no timeout
with urllib.request.urlopen(req, timeout=3) as r:  # timeout here
    ...
```

**Lesson:** urllib has split APIs. `Request` builds, `urlopen` executes.
Put execution-related kwargs (timeout, context) on `urlopen`.

## Before/After snapshot

| Metric | Before | After |
|--------|--------|-------|
| Memory entries | 8 | 6 |
| Memory chars | 3,938/4,000 (98%) | 2,328/4,000 (58%) |
| Headroom | 62 chars | 1,672 chars |
| File appends | 4 blocks across 11 files | unchanged (canonical) |
| Desktop export | 24 files, 286KB | 26 files, 302KB (updated) |
| Originals preserved | yes | yes (no deletes) |
| Honcho state | 3 active + 7 disabled | unchanged |

## What the user actually said (in order)

1. "you can export memory to my desktop for future reference" — first Desktop export
2. "now after everything is archived you can free up memory tool. to preserve functionality" — first compress
3. "consolidate condense and export, clear for new but with strings to everything else.. keep important facts" — second compress with explicit shape directive

The third message is the canonical one. The first two set up context.

## What this skill prevents

- Reverting to the "remove memory entries to make room" anti-pattern (already in §1 of the parent SKILL.md)
- Writing a single mega-entry that duplicates the file content (memory tool = index, not mirror)
- Creating a new Desktop export folder on every pass (update the existing one for today)
- Skipping the inventory step and using stale strings
- Re-introducing the 3,938/4,000 "98% full, no headroom" failure mode

## Cross-references

- Parent skill: `memory-management-policy` SKILL.md §4
- File-based memory: see `references/2026-07-21-correction.md` and `references/2026-07-21-process-kill-correction.md` for the original never-delete-rule captures
- `self-improving-agent` skill — covers the meta-pattern of "user correction → embed in skill"
- `hermes-process-diagnostics` skill — sibling for the parallel "process management" rule
