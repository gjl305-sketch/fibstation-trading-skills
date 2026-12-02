# Cross-Profile Skill Install — 2026-06-28 Session Log

## Problem

User requested the `opend-skills` skill bundle be installed "for you and trading agents to use." The bundle lived at `C:\Users\germi\AppData\Local\hermes\skills\opend-skills\skills\` (a nested layout), and there were already 3 stale copies of `moomooapi` on disk from previous installs.

## Discovery Sequence

1. `skill_view(name='moomooapi')` returned: `Ambiguous skill name 'moomooapi': 3 skills match across your local skills dir and external_dirs`.
2. Walked `~/AppData/Local/hermes/skills/` recursively for `SKILL.md` files containing `name: moomooapi` — found 3 hits:
   - `skills/moomooapi/SKILL.md` (md5 `46C81381`, 121 files) — top-level, **shadowing everything**
   - `skills/opend-skills/skills/moomooapi/SKILL.md` (md5 `C73CA79F`, 159 files) — newer, invisible to loader
   - `skills/trading/moomooapi/SKILL.md` (md5 `46C81381`, 121 files) — stale category-scoped copy

## Resolution

1. Backed up everything to `~/AppData/Local/hermes/state-snapshots/skills_backup_20260628_202259/`.
2. Promoted newer `opend-skills/skills/moomooapi/` → top-level `skills/moomooapi/` (md5 verified to match).
3. Promoted newer `opend-skills/skills/install-moomoo-opend/` → top-level `skills/install-moomoo-opend/`.
4. Removed `skills/trading/moomooapi/` (stale).
5. Removed `skills/opend-skills/` skeleton (empty after the copy).
6. Re-ran `skill_view('moomooapi')` — single match, 140KB content returned (the newer version has 38 extra API endpoints: indicator calc, top movers, ARK tracking, options rankings, etc.).

## Cross-Profile Propagation

After top-level was correct, all 6 profiles needed the same upgrade:

| Profile | moomooapi before | moomooapi after | install-moomoo-opend |
|---|---|---|---|
| default | missing | installed (md5 `C73CA79F`) | installed (md5 `D1861BF9`) |
| hermes-trading | stale (`46C81381`) | upgraded (`C73CA79F`) | already current |
| cloudforge | stale (`46C81381`) | upgraded (`C73CA79F`) | already current |
| moomoo | missing | installed | installed |
| alpaca-crypto | missing | installed | installed |
| jarvis | missing | installed | installed |

Key insight: per-profile `skills/` dirs are **isolated**. Upgrading top-level does NOT propagate. Each profile's copy must be checked and updated individually.

## Runtime Verification

After install, ran two real scripts from the upgraded `moomooapi` skill:

- `get_accounts.py --json` → 3 accounts (1 REAL FUTUINC, 2 SIMULATE HK CASH + US MARGIN)
- `get_market_state.py US.AAPL --json` → `{"code": "US.AAPL", "stock_name": "Apple", "market_state": "OVERNIGHT"}`

Pre-existing bugs found (NOT fixed in this session):
- `get_all_portfolios.py` crashes with `TypeError: Object of type int64 is not JSON serializable`
- `get_top_movers_rank.py` returns `Unknown protocol ID` from moomoo server (account subscription limit, not a script bug)

## Verification Pattern Used

A reusable one-shot verifier was created at `~/AppData/Local/Temp/hermes-verify-moomoo-skill-*-<date>.py` and run multiple times. Final pattern was extracted into `scripts/verify_skill_install.py` under the `universal-skills-bridge` skill so future sessions can `python verify_skill_install.py <skill_name> <optional_runner_script>` instead of writing a fresh verifier each time.

## Lessons for Future Sessions

1. **Always backup before `shutil.rmtree`** on user state — `state-snapshots/skills_backup_<timestamp>/` is the standard location.
2. **Always verify with `md5sum` after a copy** — md5 match confirms the copy landed correctly (vs. partial copy, encoding issues, hidden-file omissions).
3. **Don't trust `skill_view`'s success as proof of install** — it's a lookup, not an exec. Bundled scripts may fail at runtime if pip packages aren't installed or services aren't running.
4. **The `Ambiguous skill name` error is almost always about duplicate copies**, not about a missing skill. Walk the skills dir with `rglob` to find all matches before doing anything else.
5. **Cross-profile copy is mandatory** — top-level install doesn't reach the per-profile `skills/` dirs.

---

## Known Duplicates Registry

Skills that have been observed as duplicates on this machine. Check this list before doing a full `rglob` walk — it's faster.

| Skill | Path A (older/duplicate) | Path B (canonical) | Status |
|-------|--------------------------|-------------------|--------|
| `hermes-agent` | `skills/autonomous-ai-agents/hermes-agent/` | `skills/devops/autonomous-ai-agents/hermes-agent/` | **Unresolved** — use `devops/autonomous-ai-agents/hermes-agent` via `skill_view(name='devops/autonomous-ai-agents/hermes-agent')` |
| `agentdb-learning` | `skills/agentdb-learning/` | `skills/mlops/agentdb-learning/` | **Unresolved** — `mlops/` is canonical (categorized alongside `dspy`, `agentdb-advanced`) |
| `moomooapi` (2026-06-28) | `skills/moomooapi/` (stale) + `skills/trading/moomooapi/` (stale) | `skills/opend-skills/skills/moomooapi/` (newer) | **Resolved** — promoted newer copy to top-level, removed duplicates |