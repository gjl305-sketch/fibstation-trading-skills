# External Skill Pack Bulk-Install Log (2026-08-04)

Two self-contained external skill packs installed into Hermes in one session via
directory copy. Documents the concrete packs, where they came from, and the
install/verify recipe for each.

## Pack 1 — claudekit design skills (from a repo's `.claude/skills/`)

Repo: `~/Desktop/trading-system-overhaul-2026-07-23` (Fib Station), `.claude/skills/`.

7 skills installed → `~/AppData/Local/hermes/skills/creative/`:

| Skill | Notes |
|-------|-------|
| ui-ux-pro-max | 924K searchable DB — 67 styles, 161 palettes, 57 fonts, 21 stacks. `scripts/search.py` CLI. |
| design-system | 3-layer tokens (primitive→semantic→component) + slide generator. `scripts/search-slides.py`. |
| slides | Strategic HTML/CSS presentations with Chart.js |
| ui-styling | shadcn/ui + Tailwind component styling |
| design | Umbrella — logo/CIP/banner/icon/social-photos. Description references `ai-artist`/`ai-multimodal` sub-skills NOT shipped; logo/icon scripts call Gemini directly so still work. |
| banner-design | Multi-format ad/social/hero banners |
| brand | Brand voice/visual identity/consistency |

Verified: `skills_list("creative")` returned all 7; ran
`ui-ux-pro-max/scripts/search.py "dark dashboard finance" -d style` and
`design-system/scripts/search-slides.py` — both returned real data (not just
argument parsing).

## Pack 2 — Compound Engineering plugin (GitHub)

Repo: `https://github.com/EveryInc/compound-engineering-plugin` (~23.6k stars, MIT).

- Cloned to `/tmp/compound-engineering-plugin` (depth 1), `skills/` tree is 3.3M.
- 32 skills installed → `~/AppData/Local/hermes/skills/compound-engineering/` (4.6M).
- All `ce-*` prefixed (31) + `lfg` (1) — no name collisions.
- Skills are host-agnostic prompting skills whose `delegate_task`-style subagent
  dispatch maps to Hermes's `delegate_task`; several run `scripts/context.mjs`
  (Node) on setup — works on this Windows host (node present).

Core loop: ce-brainstorm → ce-plan → ce-work → ce-simplify-code → ce-code-review
→ ce-compound. Heavy hitters: `lfg` (hands-off ship-to-PR), `ce-plan`, `ce-work`.

Verified: all 32 dirs have `SKILL.md`; `skills_list("compound-engineering")`
returned all 32.

## Install recipe (both packs)

```bash
SK="C:/Users/germi/AppData/Local/hermes/skills"
CAT="$SK/<creative|compound-engineering>"; mkdir -p "$CAT"
cd <pack/skills>
for d in */; do d="${d%/}"; cp -r "$d" "$CAT/$d"; done
# verify
for d in "$CAT"/*/; do test -f "$d/SKILL.md" || echo "MISSING: $d"; done
```

Repo untouched after both installs (`git status` clean apart from pre-existing
`logs/last_premarket_rank.json` mod); plugin clone left in /tmp.
