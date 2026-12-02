# Taking over another agent's dashboard work (worktree handoff)

Agent UI work on Fib Station lives in `Desktop/fibstation-equities/.worktrees/<name>/`
(branch `codex/*` or similar), usually with NO commits and a handoff doc under
`docs/HANDOFF*.md`. Do not treat the newest prompt as more current than the
repository — discover first, edit second.

1. Read the handoff doc first: implemented-so-far, already-passed checks,
   priority TODO, resume commands. Its last recorded green test run is the
   baseline.
2. Re-run the recorded test commands verbatim. Green = the resume point; do
   not rebuild completed work to taste. If a suite fails, that failure is the
   actual resume point — not the doc's TODO list.
3. Push target is `fibstation-equities` `main` (fetch first; fast-forward
   only). The LIVE donor is `Desktop/trading-system-overhaul-2026-07-23`
   (port 5000). The donor server serves index.html fresh off disk per request
   — UI edits land with NO restart; verify served bytes match disk (`curl | grep`)
   before blaming browser cache.
4. Sync-back to donor: hash-compare (`md5sum`) donor vs worktree FIRST for
   concurrent drift by other actors, copy explicit files, re-run the donor
   test suites, live-verify on port 5000 with REAL data (real symbols in
   rendered rows, zero page errors), then commit ONLY the UI files. Other
   actors keep dirty/untracked files in BOTH trees — never stage broadly;
   name every path in `git add`.

## Headless UI verification

See `references/ui-browser-verification.md` for the full Playwright recipe.
Key facts: the browser-use harness can wedge on a manual Chrome "Allow remote
debugging?" permission prompt; headless Edge (`channel: 'msedge'`) is the
proven runner and needs `--no-proxy-server` because the system proxy
intercepts localhost even when curl succeeds. Playwright is only installed
under `fibstation-equities/frontend/node_modules` — require it from there.

## Scope: UI-only continuation prompts

Continuation prompts are often STRICT UI-ONLY: improve layout, states,
interaction, performance — and "LEAVE THE WIRES HANGING". Do not follow a
missing data path into backend implementation. Preserve/define the frontend
interface boundary (adapter, placeholder, honest unavailable state) and
document the exact contract the UI expects (endpoint, envelope shape, events)
in the deliverable instead. Inspecting backend contracts is allowed; backend
edits are not. The user will stop scope creep mid-task — drop the infra leg
immediately and finish the UI (commit/push/report) rather than arguing for it.

## Second deploy target: central/Vercel frontend

Besides the donor deck (port 5000), the canonical repo carries `frontend/`
(modular central-command UI: `npm test` / `npm run build` → `dist/`) and
`central/fib-central-agent/` (Cloudflare worker broadcasting `/ws/ui`).
Remote-host builds inject the central origin: `FIB_CENTRAL_URL=<worker URL>
npm run build` (consumed via `globalThis.FIB_CENTRAL_URL`; empty =
same-origin). Donor sync commits should reference the
canonical SHA they mirror.
