---
name: migration-readiness-audit
description: "Audit runtime readiness before a deployment split."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [migration, audit, architecture, deployment, evidence-first]
    category: devops
---

# Migration-Readiness Audit

Produce a verified map of a live runtime so a later pass can migrate it
without losing behavior, secrets, state, observability, or execution safety.
The deliverable is a report — **this class of pass makes no deployment and
normally no code edits at all**.

## When to Use

- The spec says "prepare for migration", "migration readiness pass", "map the
  runtime before we move it", or asks to verify a deployment split (backend /
  UI / workers / local) without actually deploying.
- A follow-up pass will do the actual migration and needs an evidence-backed
  map, manifest, and blocker list first.
- Not for: executing a migration or rollout (that is a deployment pass), or
  refactoring-for-depth audits (`improve-codebase-architecture` covers those).

## Standing gates (every instance)

1. **No deploy, no migrate.** Do not begin the target-platform rollout in an
   audit pass, even partially. Discovery + cleanup + plan only.
2. **No side effects on the system under audit.** Read-only probes: GETs,
   file reads, git queries, process listings. No orders, no trades, no state
   mutation, no restarts unless the spec explicitly asks.
3. **Secrets: key names only, never values.** Inventory `.env`/config with
   `grep -oE '^[A-Za-z_][A-Za-z0-9_]*' file | sort -u` style extraction. Any
   token that slips into tool output is redacted before it reaches the report.
4. **Preserve unrelated dirty worktree changes.** Record `git status --short`
   before touching anything; cleanup edits are opt-in per file, never a sweep.
5. **Treat the spec's proposed target split as a hypothesis.** Verify each
   placement decision against actual code dependencies and live behavior; a
   previously discussed split may be wrong.
6. **Evidence tiers are mandatory**: CONFIRMED / INFERRED / UNKNOWN-UNVERIFIED
   on every nontrivial claim.
7. **Skipping cleanup edits is a valid outcome.** If no candidate is
   "unquestionably dead and test-covered", change nothing and say so — run the
   full test suite anyway to prove the untouched baseline is green.
8. **Prove the subject exists before exercising it.** A follow-up pass may
   name an "existing" dependency on another platform (service, worker,
   agent). Enumerate the platform's real inventory first (Fly: `flyctl apps
   list` + machine config/boot logs — recipe in `fibstation-deployment-patterns`
   §4 "Fly truth-check"; Cloudflare: `wrangler`; Vercel: `vercel ls`). If the
   subject is absent, that is a CONFIRMED **NO-GO-by-absence** — report it with
   the inventory evidence and never simulate or infer its success. Wake/repair
   only what provably exists, and restore any machine you started to its
   as-found state.

## Procedure

### 1. Establish the baseline
- `git rev-parse --abbrev-ref HEAD`, `git log -1 --oneline`,
  `git status --short`, remote via `git remote -v`.
- Process inventory through a `.ps1` **file** (inline PowerShell in the shell
  gets `$_` mangled): name, PID, PPID, command line, working set — filter to the
  runtime's processes. Map PID → port with `netstat -ano` to prove which single
  process owns which listener and whether ports live/die together.
- Check supervisor/watchdog/scheduled-task state AND whether their assumptions
  still hold: a task's display state is not runtime truth — sample for the
  actual process (see the self-match pitfall in `hermes-process-diagnostics`).

### 2. Inventory surfaces
- **HTTP routes:** grep route dispatch (`self.path ==`, router registrations)
  AND every literal `/api/...` string (callers and UI pollers reveal routes the
  server grep misses). Split GET/POST and note auth class per route.
- **WebSocket paths:** every server-side WS endpoint, every outbound WS client,
  and each client's liveness (connect attempts, inbox/outbox mtimes). Classify
  each: still-required / UI-only / legacy / replaceable-with-HTTP /
  safe-to-delete-later.
- **Schedulers:** in-process daemon jobs (interval + cadence), OS scheduled
  tasks, project cron tables, host-agent cron. For each: is it actually
  executing? Sample for live processes; never trust registration alone.
- **Platform refs:** grep the repo for fly/vercel/cloudflare/`workers.dev` to
  find migration assumptions already baked into code.

### 3. Secrets and env (names only)
Extract key names from every env file; build a table:
group → consumer → required/optional → local source → each target platform →
duplicated or stale keys → single-source-of-truth note. Flag committed secrets
and backup key files as findings; **rotation is out of scope for an audit
pass** unless the spec authorizes it. Watch for required-by-code keys absent
from the env file (fail-closed routes) — that is a migration blocker.

### 4. State and persistence map
Classify every persistent path: durable business state (→ needs a volume),
reproducible cache, diagnostic-only, disposable. Record sizes and mtimes —
**advancing mtimes are the cheapest liveness proof** for dataflow steps whose
endpoints are auth-gated. Note disk headroom.

### 5. Classify every component
A. required in production · B. local-development only · C. obsolete/stale ·
D. duplicated · E. unsafe or impossible to migrate as-is.
Distinguish "looks dead" from "dead": check imports, task registrations, and
live processes before calling something obsolete.

### 6. Prove one read-only dataflow cycle
Trace intake → processing → decision/output → reporting → UI/log propagation.
For each step record: process/module · input · output · transport ·
persistence · failure behavior · required secret/config · target deployment.
Prefer live GETs; where endpoints are session-gated, prove the step from disk
artifacts (fresh files, advancing journals) instead of fighting auth — and
never print tokens used for authenticated probes. **No orders.**

### 7. Verify the target split against the code
For each proposed placement (stateful backend / UI / workers / local fallback)
answer from evidence: what state does this component own? which secrets does
it need? what breaks if two instances run at once (ownership fences, dedupe
cutover flags)? is it already on the target platform? List concrete
**migration blockers** ranked by severity — auth-origin assumptions, shared
secrets across platforms, dual-run split-brain, unimplemented routes,
Windows-only lifecycle mechanics.

### 8. Build the migration manifest
Table: component → current runtime → target → entry point → port/route →
required env (names) → storage → external deps → health check → start/stop →
failure/restart semantics → blockers → confidence (HIGH/MEDIUM/LOW).

### 9. Verify and conclude
- Run the full relevant test suite; report exact pass/subtest counts.
- Short observation window: PID stability, ports, health latency, supervisor
  log since your work began, dataflow artifacts advancing.
- Close with an explicit **GO / GO-with-conditions / NO-GO** for starting the
  migration pass, with conditions = the blocker list, and a deployment-order
  recommendation (state → backend shadow → connectivity → UI last when
  same-origin auth couples UI to API).

## Report shape

Sections follow the procedure above, ending with:
- **Files changed** (often: none — scratch scripts only) and why
- **Commit/branch state** as-found
- **Tests + observation results**
- **UNKNOWN / UNVERIFIED** list with the exact check that would settle each
- **Verdict** with confidence and conditions

## Pitfalls

- **Inline PowerShell in a shell tool gets mangled** — write `.ps1` to scratch
  and run with `-File` (see `hermes-process-diagnostics` → PowerShell trap).
- **CommandLine `like '%token%'` queries match their own wrapper chain** →
  phantom processes; resample and exclude the query's own PIDs before claiming
  a service runs (see `hermes-process-diagnostics` → self-match pitfall).
- **Auth-gated endpoints do not block a dataflow proof** — read the artifacts
  the step writes; freshness (mtime advancing during your window) is stronger
  evidence than a 200 anyway.
- **Same-origin auth is a real migration blocker**, not boilerplate: session
  cookies + CSRF + loopback/advisory tokens tuned for localhost break when the
  UI moves to another origin — call it out before any UI-first split.
- **Push/pull transport assumptions need bundle verification**: the server may
  push to remote workers while a pull path exists fail-closed; verify the
  deployed remote bundles actually handle the push route before cutover.
- **Don't manufacture cleanup.** "No cleanup edits made; candidates listed for
  the next pass" with a green suite is a complete, honest audit outcome.
