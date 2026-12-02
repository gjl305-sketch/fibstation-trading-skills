---
name: oversized-log-repair
description: Use when a production log or journal grows without bound.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [storage, audit, logging, production-operations]
    related_skills: [verification-discipline, windows-disk-audit]
---

# Oversized log/journal audit and repair

## When to Use
A production data file is unexpectedly large or growing (volume pressure, OOM suspicion, an operator report like "this file is 1.6 GB and growing"). Read the procedure fully: the order (writer first, data second) is the whole lesson.

## Procedure
1. **Inventory + measure, no theories.** `du -h --max-depth=1 <parent>` (twice: parent and containing dir), `ls -la` the file (size + mtime), then two `stat -c %s <file>` samples ≥60 s apart → bytes/day projection.
2. **Find writer and readers in code BEFORE touching data.** `grep -rn <basename>` across ALL repos in the stack (backend, frontend, workers — gitignored files count: ripgrep skips them, so also grep the path directly). A writer with ZERO readers anywhere = write-only log → gating/rotating it after backup is safe. Trace provenance with `git log -S <symbol>` and report the introducing commit plus later partial fixes.
3. **Field-profile the WHOLE file — sampling the first N KB lies** (early lines rarely match current shape). One streaming pass with bounded memory: per JSON line, per top-level key accumulate `len(json.dumps(v))` totals + max; same pass: line count, max line length, per-day record counts AND per-day bytes (per-day bytes pinpoint which day exploded and correlate to a deploy/throttle). Separate binary pass for sha256 + total bytes. Never build global sets of millions of IDs — per-day/counters only, or you become the OOM you are diagnosing.
4. **Check retention scope before blaming an archive job.** List the archive/retention daemons and which directory each actually covers — usually the offending directory has NO job covering it (missing lifecycle transition), not a broken job. Verify the *other* daily/EOD archives do function (integrity: `gunzip -t`, line counts vs journal) so the report separates working from missing lifecycle.
5. **Fix the writer FIRST, deploy, then handle the data** (otherwise the file re-inflates while you trim). Writer fixes in preference order: (a) event gate — dedup key = the state that genuinely changes + a low-frequency heartbeat for liveness; exclude churn fields (regenerated ids, re-returned diagnostic lists) from the key; (b) counts instead of re-serialized blobs at the write boundary — detail lives in the file's authoritative sibling journal, name it; (c) size rotation keeping N gzip copies. Ship one runnable test in the repo's existing suite: identical ticks record once, rotation bounds size, slim serialization asserted.
6. **One-time archive with proof, then prune.** Ratio probe `dd if=<f> bs=1M count=30 | gzip | wc -c`; write an extraction index (per-day counts, states, sha) and pull unique evidence into its authoritative journal; compress; VERIFY before deleting the raw: gzip CRC (implicit in a full decompressed read) + roundtrip sha256 equal to the raw's when it still exists + retrieval samples (first and mid line parse as JSON); then delete raw; write a receipt JSON beside the archive containing checksums, counts, and the rollback command (`gzip -cd <gz> > <original path>`). Do not merely gzip an endlessly growing bad journal — the writer fix is the repair, the gzip is the backup.
7. **Verify the fix live**: sample the file size over ≥2 min post-deploy → projected MB/day bound; confirm fresh records carry the slim forms; confirm the rotation code path exists (a rotation of the OLD oversized file may fire on the first post-deploy tick — see pitfalls).
8. **Report evidence-first**: exact writer function + introducing commit, field shares + record schema sample (truncated), cadence and duplication share, root cause, before/after storage layout with measured bound, archive integrity + rollback, commits/tests/deploy IDs, and explicit CONFIRMED / INFERRED / UNVERIFIED.

## Pitfalls
- A single re-serialized diagnostic field (sweep output re-returned every tick) can BE ~100% of the file while the real payloads are kilobytes — field-profile before theorizing about payload spam.
- Gzip ratios on repetitive JSONL run 10-26:1 — probe before assuming a backup won't fit; the freed raw usually dwarfs the archive.
- A rotation fix DEPLOYED as part of the repair races your manual migration: it fires on the first tick after deploy, so the migration must detect and verify whichever artifact exists (raw vs `.gz`) and tolerate the raw already being pruned. Report the order honestly if this happened.
- Pruning without checksum + retrieval sample + tested rollback command = silent data-loss risk; extract unique evidence to its authoritative record first, and keep the compressed backup.
- Never print record contents wholesale — truncate (`cut -c1-400`) or grep counts; production records embed account/session data. Report field names, byte counts, and hashes.
- Don't reuse a stale measurement: file shape changes across eras; re-sample current cadence after the deploy before quoting a growth bound, and mark short-window projections as INFERRED.

## Always-on rules
- Audit read-only first; deploy only a confirmed, minimal writer fix; never blind-rebuild or delete production data/volume.
- Secrets by name/length only. No broker-state-changing tests in a storage pass.
- Growth-bound claims require a post-deploy measurement window, not arithmetic on history.