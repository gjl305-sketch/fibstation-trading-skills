---
name: memory-management-policy
description: Rules for managing the Hermes memory tool and cross-session state files. Covers what survives sessions (MEMORY.md / USER.md auto-injected), dynamic hierarchical retention (supersedes never-delete per 2026-09-09), and the diagnosis-first rule for process management. Use when saving facts, handling user corrections, consolidating memory to free tool headroom, or managing cross-session state.
---

# Memory Management Policy

## Principles

Memory is for **compact durable facts** — environment details, user preferences, tool quirks, and stable conventions that survive every session because they're injected into the system prompt.

**Bulky state, session logs, procedural notes, and user corrections belong in files, not memory.**

## Key Rules

### 1. Dynamic Hierarchical Retention (2026-09-09 — supersedes never-delete)

Retention hierarchy (highest survives; lowest pruned first):
1. Safety/diagnosis rules + active user corrections
2. Durable env/infra facts (paths, ports, IDs, credentials locations)
3. Stable conventions and verified procedures
4. Session outcomes and transient state (prune first)

When memory is full:
- `replace` overlapping/stale entries with shorter merged versions; `remove` only lowest-tier stale entries — one atomic batch call.
- Never drop tier-1/2 to make room for tier-4.
- Honcho is one memory peer among several, not append-only protected; its conclusions obey the same hierarchy.

### 2. What Goes Where

| Store | Purpose | Examples |
|-------|---------|---------|
| `memory tool (target=memory)` | Environment facts, lessons, conventions | OS, paths, timezone, disk, architecture, tool quirks |
| `memory tool (target=user)` | Who the user is | Preferences, style, corrections |
| `memories/user-corrections.md` | User correction notes | Style feedback, workflow preferences |
| `context-notes.md` | Session state snapshot | Active services, current issues |
| `shared-notes.md` | Cross-agent log | What happened, session summaries |
| `personal.md` | Per-agent identity | Role, model, telegram, status |
| `SOUL.md` | Agent constitution | Identity, boot protocol, architecture |

### 3. When User Corrects Your Memory Management

If the user says "don't delete memory" or "cat in diff dir" or similar:
- Save the correction to `memories/user-corrections.md` immediately
- Update the task-governing skill's SKILL.md body to embed the preference
- This is a FIRST-CLASS skill signal, not just a memory signal

### 4. Memory Consolidation Pass — How to Free Tool Headroom Without Losing Data (2026-07-21)

When memory is full (98%+) and the user says "free up memory tool" or "consolidate, condense, export, clear for new but with strings to everything else" — that is a directive to **reduce the memory tool to an index** while **moving all narrative to files and a Desktop export**. The next session must start already knowing where everything lives.

**The 3-pass consolidation workflow:**

1. **Inventory** — list every memory store that exists (file-based, Honcho, Desktop exports, originals, backups). Confirm each is intact and the strings (paths, IDs, names) are accurate. No writes yet.
2. **Compress memory tool to index entries** — every entry should be 1-2 lines of `key: value` strings pointing to other stores. Drop prose, drop narrative, drop facts that are already in the on-disk append blocks (the files are canonical). Keep paths, peer IDs, port numbers, service names, the 1-2 user-corrections that change behavior, and the diagnosis-first rule.
3. **Re-export to Desktop** — copy the canonical files (NOT the originals, NOT the backups) to `~/Desktop/hermes-memory-export-YYYY-MM-DD-HHMM-CT/`. Include `README.md` (restore guide) and `EXPORT-MANIFEST.json` (file inventory + consolidation notes). Update the existing export folder rather than creating a new one if it exists for today.

**Target shape after consolidation:** 4-6 index entries, ~50-60% memory utilization, ~1,500+ chars of headroom for the next session.

**When to use this pattern (any of these signals):**
- User says "free up memory", "consolidate", "condense", "compress", "export to desktop"
- Memory is >90% full and the user wants new facts saved
- Session is doing cleanup/audit work and will end soon
- User wants the canonical state backed up off the host

**What NOT to do (the failure modes seen this session):**
- Don't just `remove` memory entries to free space — that's the "we dont delete memory" anti-pattern
- Don't write a single mega-entry that duplicates the file content — the memory tool is an index, not a mirror
- Don't create a new Desktop export folder on every pass — update the existing one for today
- Don't skip the inventory step — you need the strings to be accurate

See `references/2026-07-21-consolidation-pass.md` for the full session transcript and the exact before/after numbers.

### 5. Process Management — Diagnosis-First Rule (2026-07-21)

The same "diagnose before you act" pattern applies to **killing processes** as it does to deleting memory. The user-correction voice is identical: "you keep killing your own process" / "next time fix root cause before accidently shutting yourself down." Treat it the same way: save the correction, embed it in this skill, the next session will start already knowing.

**Before killing ANY Hermes/python process, do all of these in order:**

1. `netstat -ano -p TCP | findstr LISTENING` — see what is actually bound where
2. `Get-CimInstance Win32_Process -Filter "ProcessId=<pid>"` — confirm the parent chain (parent, grandparent, full CommandLine)
3. Read the relevant log tail (`logs/gateway.log`, `profiles/<name>/logs/agent.log`) — confirm the target is actually broken
4. Map PID → port → log file and present the full picture to the user BEFORE proposing a kill
5. If unsure, do NOT kill. Ask the user. "Want me to kill PID X?" beats "killed PID X."

**The Hermes gateway parent→child Python chain is BY DESIGN, not a duplicate-spawn bug.** When Task Manager shows two `python.exe` rows under `hermes.exe` (one small venv wrapper ~3-4MB, one large uv-managed ~178MB), they are a **single logical gateway**, not duplicates. The chain is: `hermes.exe` (Electron) → `venv\Scripts\python.exe` (wrapper) → `Roaming\uv\python\cpython-3.11...\python.exe` (live gateway). The venv was created by `uv venv`, so the venv's python.exe re-execs through the uv base interpreter — Windows reports both resolution paths. The `Hermes_Gateway.cmd` already has a Hermes.exe existence check that prevents true duplicate spawns. **Do NOT classify the smaller wrapper as a "zombie" and kill it** — that takes down the live gateway serving Telegram + all profiles.

Full incident transcript + prevention in `references/2026-07-21-process-kill-correction.md`. Cross-references `hermes-startup-cleanup` for the cleanup script mechanics and `mcp-proliferation-fix` for the separate (real) MCP server proliferation concern.

### 6. `memories/MEMORY.md` IS the memory tool's backing store — never raw-append to it (2026-08-26)

The `memory` tool (`target=memory`) reads and writes `memories/MEMORY.md` directly. That file is **not** a free-form notes file like `context-notes.md` — it uses `§` as the entry separator and enforces the ~5,000-char budget. The system prompt's "MEMORY (your personal notes)" header and `memories/MEMORY.md` are the same store.

**Do NOT `printf >>` / `cat >>` / raw-append to `memories/MEMORY.md`.** A raw append:
- glues your text onto the last `§`-separated entry (no separator), corrupting the index
- bypasses the char-budget check (store silently overflows → the next `memory` call is rejected with the over-limit entries dumped back)
- forces a manual truncate + re-add via the `memory` tool to recover

**Correct pattern:**
- Durable fact → use the `memory` tool (single or batch `operations`); it handles `§` separators + budget atomically.
- Detailed session block / status log → append to `context-notes.md` and `shared-notes.md` (free-form), NOT `memories/MEMORY.md`.
- Same "append-only" spirit everywhere, but `memories/MEMORY.md` has separator + budget rules the other files don't.

**Recovery if you already raw-appended:** truncate the file back to the last intact `§` entry (Python: `content[:content.find("\n## [<timestamp>")]`), then re-add the fact as a compact entry through the `memory` tool. Verified recovery: `execute_code` read the file, sliced at the raw marker, wrote back; then a `memory` batch add worked and reported the correct budget.