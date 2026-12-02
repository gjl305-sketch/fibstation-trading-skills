## 2026-07-21 — Memory Deletion Correction

**Incident:** During cleanup session, I used `remove`/`replace` on memory entries to free character budget. User corrected: "we dont delete memory we cat in diff dir."

**Root cause:** Memory was at 2,043/2,200 chars. I removed an entry about "Alpaca free tier = long-only" and replaced a long entry about "MODEL PREFERENCE" with a shorter version to make room for new facts about Fib Station and OmniRoute launch procedures.

**Correction applied:**
1. Created `memories/user-corrections.md` in the default profile
2. Created `devops/memory-management-policy` skill with the never-delete rule
3. Updated SOUL.md §3 with the memory policy and added User Corrections to the memory layer table

**Prevention:**
- Before using `remove`/`replace` on memory, check if the target fits as a file write instead
- When memory is near capacity, write to `memories/<topic>.md` instead of deleting existing entries
- The correction file `memories/user-corrections.md` is the canonical place for user style/format/workflow feedback