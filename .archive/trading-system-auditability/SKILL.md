---
name: trading-system-auditability
description: Design, integrate, migrate, secure, reconcile, and verify account-isolated event ledgers for automated multi-broker trading systems without blocking execution.
tags: [trading, event-ledger, audit, reconciliation, authorization, sqlite, testing]
related_skills: [automated-trading-bot, multi-broker-streaming, hermes-trading-architecture, portfolio-backtester]
---

# Trading System Auditability

Use this skill when a trading platform must explain and reproduce the complete chain from market observation through portfolio learning across backtest, paper, and live accounts.

## Core Architecture

Keep one canonical transactional ledger behind the system's existing execution and audit interface. Do not create a parallel side-channel ledger. Semantic/vector stores such as AgentDB are derived indexes populated asynchronously through an outbox.

The synchronous execution path is limited to validation, authority/risk checks, broker mutation, and durable event append. Postmortems, counterfactuals, similarity search, pattern mining, and semantic publication run outside that path.

## Required Event Identity

Every consequential event carries:

- Immutable event ID and schema version.
- Occurred and recorded timestamps.
- Actor, agent/profile, account, environment, broker, and symbol.
- Authority and authority reference.
- Evidence IDs, parent ID, causation ID, and correlation ID.
- Trade-case, decision, order-chain, and position IDs when applicable.
- Idempotency key and broker event/order/fill/replacement IDs.
- Bounded raw payload metadata; raw payload retrieval requires elevated permission.

## Account Isolation

Authorization is a storage invariant, not a UI filter.

- Scope reads and writes by account + environment + profile.
- Treat `backtest`, `paper`, and `live` as separate environments even when symbols and strategies match.
- Resolve the caller to a trusted principal before building a query.
- Apply scope inside SQL or the persistence adapter.
- Require separate capabilities for raw payloads, export, annotation, review, reconciliation, and analysis approval.
- Audit notes, review flags, manual interventions, and reconciliation resolution as first-class events.

## Ingestion and Projection

- Scope idempotency by account + environment + broker + event type + key.
- Deduplicate broker webhooks independently by broker event ID.
- Accept delayed and out-of-order events.
- Order aggregate reduction by occurred time plus a stable insertion sequence.
- Batch ingestion in one transaction and rebuild each affected aggregate once.
- Update only affected trade cases, order chains, and positions; never rescan global history after each append.
- Project replacements, partial/multiple fills, scale-in/out, brackets, stops, manual intervention, and forced liquidation explicitly.

## Migration

1. Assess current contracts, broker adapters, execution authority, storage, APIs, and UI before designing.
2. Add the indexed store behind the current ledger facade.
3. Import historical append-only data idempotently.
4. Preserve legacy data as migration evidence during validation.
5. Keep compatibility aliases at the facade while callers migrate.
6. Compare counts and representative complete chains before cutover.
7. Keep semantic/vector memory derived through an outbox with receipts and dead letters.

## Verification Discipline

Use deterministic clocks and realistic broker fixtures. The minimum matrix covers IDs, duplicate and out-of-order events, partial/multiple fills, replacements, rejects, cancellations, reconnect recovery, missing events, multi-agent decisions, multi-account isolation, scale-in/out, brackets, stops, manual intervention, risk rejection, liquidation, backtest ingestion, paper/live separation, look-ahead prevention, reconciliation discrepancies, cursors, large history, permissions, and migrations.

Maintain requirement states as `PASS`, `FAIL`, `BLOCKED`, or `NOT RUN`. Missing or truncated command output does not prove a specific defect. Rerun a smaller framework-native target before assigning a cause. Focused passing tests do not complete the full definition of done.

### Symbol Validation in Stream Adapters (Pitfall)

`AlpacaMarketStreamAdapter.subscribe()` validates symbols with asset-class-specific regex:
- **stocks**: `r"[A-Z][A-Z0-9.-]{0,19}"` — does NOT allow `/`
- **crypto**: `r"[A-Z]{1,5}/[A-Z]{2,5}"` — requires `/` separator (e.g. `BTC/USD`)

**Pitfall**: if the `elif asset == "crypto"` branch is missing, crypto symbols like `BTC/USD` silently fail the stock regex → filtered out → empty symbol set → `"invalid syntax"` error on Alpaca's feed. Always verify both branches exist when extending or auditing the stream adapter.

### Preflight Packet Flow (Fib Station Hub)

Fib Station (`:5000`) is the centralized market data hub. Workers consume data exclusively via preflight packets — never poll brokers directly.

- `_preflight_market_view()`: combines Yahoo top-5 + CoinGecko + Alpaca shared streams + Catalyst news + fibonacci levels + market breadth
- `_materialize_preflight_packets()`: creates per-desk packet via `PreflightPacketStore`, pushes to each Worker via `/internal/preflight`
- Shared streams (1 per asset class, not per-desk); account WS is per-desk and worker-owned
- Crypto auto-switches via `alarm_mode` when stock gate closes (weekends/holidays)

### Script Duplication Audit Pattern

When auditing a trading system's script directory, check for nested duplicate directories (e.g., `scripts/scripts/` inside `scripts/`). These are often remnants of refactoring or copy-paste operations that went stale.

**Diagnostic:**
```bash
# Check for nested duplicate directories
find scripts/ -maxdepth 2 -type d | sort
# Compare file counts
diff <(ls scripts/*.py | wc -l) <(ls scripts/scripts/*.py 2>/dev/null | wc -l)
# Check for imports referencing the nested copy
grep -rn "scripts/scripts" scripts/ --include="*.py" | grep "import\|from"
```

**Finding pattern:** If `grep` returns zero results and no cron jobs or server code reference the nested directory, it is a redundant duplicate. The root-level `scripts/` is the canonical location.

**Action:** Move the nested duplicate to an external archive folder and compress it. Preserve the original structure and timestamps in the archive for rollback.

**Verification:** After archiving, confirm no active code references the nested path:
```bash
grep -rn "scripts/scripts" scripts/ --include="*.py" | grep -v "__pycache__" | grep -v ".orig" | grep -v "^scripts/scripts/"
# Should return empty
```

## Script Archive Workflow

When consolidating unused or redundant scripts into an external archive:

1. **Identify candidates:** scripts with no imports from active code, no cron references, no server route references, and `.orig`/`.bak`/`.pyc` companions
2. **Create archive directory:** `archive_unused_scripts_<YYYYMMDD>_<HHMMSS>/`
3. **Move (don't copy) the redundant directory** into the archive
4. **Compress:** `tar -czf unused_scripts_backup_<timestamp>.tar.gz <archive_dir>/`
5. **Verify:** `tar -tzf unused_scripts_backup_<timestamp>.tar.gz | head -20` confirms contents
6. **Report:** Document what was archived, why, and the archive location

**Pitfall — don't archive active scripts:** Before moving anything, verify the script is not referenced by:
- `cron/jobs.json` entries
- `windows_fib_station_server.py` route handlers
- Any `.py` file's `import` or `from` statements
- Any `.bat` or `.ps1` wrapper files

**Pitfall — don't delete, archive:** Always move to an archive folder and compress. Never `rm -rf` scripts without a backup. The archive preserves rollback capability.

## Workspace Integrity (expanded)

Before editing, verify that the project directory is the actual repository root. If Git resolves to a parent or user-home repository, avoid commit, rollback, and broad Git operations.

**Script cleanup audit checklist** (add to Phase 5 of the cross-profile audit):
1. `find scripts/ -maxdepth 2 -type d` — identify nested duplicate directories
2. `grep -rn "scripts/scripts" scripts/ --include="*.py" | grep "import\|from"` — check for imports
3. `cat cron/jobs.json | python3 -c "import json,sys; d=json.load(sys.stdin); [print(j['name']) for j in d['jobs']]"` — list all cron-referenced scripts
4. Cross-reference: any script NOT in cron jobs.json AND not imported by active code AND not referenced by server routes → candidate for archive
5. Move candidates to `archive_unused_scripts_<timestamp>/` and compress
6. Verify no active code references the archived paths

Before editing, verify that the project directory is the actual repository root. If Git resolves to a parent or user-home repository, avoid commit, rollback, and broad Git operations.

Before patching large or mixed-line-ending files, record byte size and LF/CRLF counts. Inspect immediately after the edit. If a targeted change becomes a whole-file newline rewrite, restore the original file from version control or a pre-edit backup before retrying. Do not normalize line endings as an improvised recovery unless explicitly requested.

## Environment Variable Resolution (Pitfall)

When configuring broker credentials in `config.yaml`, avoid using `${...}` placeholders if the environment resolution context for your specific cron execution or process launcher is unpredictable or non-interactive. Hardcode static values directly into `config.yaml` to guarantee availability, and secure the file path itself to prevent unauthorized access. This prevents `Tradier sandbox check failed` and similar connection errors caused by shell-level variable resolution failures.


When a system migrates from JSONL to SQLite, several compatibility seams must be maintained:

- **Row aliasing**: SQLite `_row()` must map column names to JSONL-era field names. The critical alias is `event_type → action` — without it, every caller doing `record["action"]` on a store-backed record gets a `KeyError`. Other common aliases: `profile_id → agent`, `quantity → qty`, `event_id → id/internal_id`, `occurred_at → ts`.
- **Dual-write**: `TradeLedger.append()` with a SQLite store does NOT write to JSONL by default (JSONL is treated as immutable migration evidence). Tests that read raw JSONL files will fail. Fix: tests should use the `load_trades()` / `records()` API instead of reading the JSONL file directly.
- **Validation order**: Dataclasses like `ExecutionCommand` enforce non-empty `idempotency_key` and `rationale` in `__post_init__`. HTTP handlers must guard these fields BEFORE constructing the command — otherwise the dataclass raises `ValueError` instead of returning a graceful `{code: 'missing_execution_context'}` response. The guard pattern: extract + strip, check empty, return early, then construct.
- **Column count**: When inserting into SQLite with explicit column lists, placeholder count must match column count exactly. Off-by-one from copy-paste is common when columns are added/removed.

## HTTP Authentication Boundary

For server-rendered dashboards with a Python bridge:

- **Never trust client-supplied capabilities**: The HTTP handler constructs `LedgerPrincipal` from the server's own session/origin checks, not from `request.json["principal"]`. Client JSON can claim any capability.
- **Session binding**: Use a server-issued session token (cookie or custom header like `X-Fib-Session`) that the server validates against a session store. The session maps to a fixed principal with known account/environment scopes.
- **Capability tiers**: Separate read, raw-payload, export, annotate, review, and reconciliation capabilities. The default session gets only `ledger:read`. Mutation endpoints require explicit capability grants.
- **Origin check**: Reject requests with a non-local Origin header before processing session tokens. This prevents cross-origin script injection from using valid sessions.

## Windows Line Endings After Patch

The `patch` tool on Windows may introduce CRLF in files that were previously LF-normalized. Always run a CRLF→LF pass after patching, and log byte counts before/after to confirm the file wasn't corrupted:

```python
p.write_bytes(b.replace(b'\r\n', b'\n'))
```

This is NOT a recovery action — it's a standard post-patch hygiene step on Windows.

## Dry-Run Verification of Live Scalpers

Before/without touching a live broker, verify every scalper's full pipeline
(market clock -> scanner -> position sync -> entry/exit/stop decision) with a
dry-run harness that stubs order submission but still hits real paper/simulate
reads (clock, account, positions, scanner). Use `scripts/dry_run_scalpers.py`
(proven generic template) as the starting point; adapt job entries and the
patch helpers to the actual scalper API.

**CRITICAL PITFALL — phantom state pollution (learned 2026-08-03):** a stub that
returns a fake accepted/fill response (Moomoo `(0, [])` = RET_OK, or a dict with
`"status":"accepted"`) tells the scalper its order FILED. Scalpers that persist
`state` on fill then WRITE PHANTOM POSITIONS into their real state file —
observed: `moomoo_scalper_state.json` grew 355→918 bytes with RITR/HYFM/UPC that
were never bought, and `trades` inflated. You MUST also stub every
`save_state`/`save_state_file` to a no-op, or the dry run pollutes broker-visible
state. Verify a repeat run leaves every state file byte-identical (`md5sum`
before/after).

Additional dry-run specifics:
- Load each scalper under a namespaced module key (`drymod_<name>`) so loading a
  scalper never shadows the real `moomoo` SDK its own `import moomoo` needs.
- Load modules by file path via `importlib` (never import the scalper by name),
  and register the module in `sys.modules` under the namespaced key.
- Stock scalpers gate on the market clock; crypto runs 24/7. A market-closed run
  that exercises the gate and places 0 orders is a valid dry-run result.
- Moomoo emits would-be entries whenever run (`is_extended_hours()` is True for
  any time after 16:00 ET). That only becomes a live path if a cron schedules it
  in that window — don't treat manual dry-run entries as live behavior.
- The Moomoo `fetch_alpaca_clock()` may call an undefined `alpaca_headers()` and
  silently fail its clock pre-flight every cycle — inline the Alpaca auth headers
  instead of calling a module function that doesn't exist.

## Pre-existing Test Triage

When encountering multiple test failures:

1. Run the targeted tests FIRST to get exact error messages (don't rely on summary output).
2. Classify each failure: **introduced** (caused by your changes) vs **pre-existing** (existed before).
3. Fix all introduced failures immediately.
4. Fix pre-existing failures ONLY when the fix is clearly within reach (1-3 lines, clear root cause).
5. Document unfixed pre-existing failures in the session summary.
6. Never report a fix as "all tests pass" if pre-existing failures remain — state the count honestly.

## Local Hermes Audit Layer (stack audit over the whole local estate, 2026-08-31)

User directive: have a local layer for the Hermes agent to audit ALL trade
agents + Fib Station health, covering: app root, bridge, scripts, cron,
agent-skills folders, and native Hermes skills.

**Two independent cron layers — audit them separately:**

1. **Cloudflare Worker desk agents = the isolated layer.** Each desk Worker has
   its OWN `scheduled()` handler + `crons` in `wrangler.jsonc` (e.g. alpaca-1
   `*/2`, alpaca-2 `1-59/2`, alpaca-3 `*/4`), self-cycling via
   `https://desk.internal/internal/cycle`. They run on Cloudflare — zero local
   server dependency. Verifying "agents work isolated from local server health"
   = confirm each Worker's bundle (`index.ts` + `protected_order.ts` +
   `wrangler.jsonc`) exists + `/status` returns 200.
2. **Local Task Scheduler layer = the audit/runner layer.** Per-desk
   `FibStationCron-alpaca-*` tasks run `scripts/cron/fib_cron.py poll
   --desk=<name>`, which reads `scripts/cron/jobs.json` and spawns jobs as
   subprocesses. THIS layer depends on local server streams (`ws://127.0.0.1:5001`,
   `http://127.0.0.1:5000`) for event-triggered jobs.

**Audit checklist (one pass, `scripts/stack_audit.py` implements this):**
- Fib Station health (`/api/health` status) + bridge hub owners on :5002
- App root critical files (index.html, server, launcher, fib_cron, jobs.json)
- jobs.json registry: every ENABLED job's script resolves to an existing file
  AND py_compiles, AND the import chain is intact (see cron-scripting-patterns
  pitfall — jobs.json only names entrypoints)
- Task Scheduler FibStationCron-alpaca-1/2/3 present + runner logs fresh (<20m)
- Desk Worker bundles (index/protected_order/wrangler ×3)
- Agent folders (overseer, ui-agent, cloudflare-harness, server)
- Native Hermes skills dirs count (profile + hermes-trading profile)

**Session-gated API check — establish a dashboard session before probing
(read-only authenticated endpoints, learned 2026-08-31):** Fib Station
receive/cache APIs like `/api/data/desk-snapshots` return `403
{"error":"Local dashboard session required"}` to a bare curl even when the
server is healthy. The dashboard's own fetches carry a session cookie, so an
audit that probes these endpoints must replicate it:
```python
import urllib.request, http.cookiejar, json
_cj = http.cookiejar.CookieJar()
_op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(_cj))
_op.open("http://127.0.0.1:5000/", timeout=6)   # GET / sets fib_csrf + fib_session
_req = urllib.request.Request("http://127.0.0.1:5000/api/data/desk-snapshots",
                              headers={"User-Agent": "fib-stack-audit/1.0"})
_d = json.loads(_op.open(_req, timeout=6).read())
# _d = {"state":"available", "backend":"influxdb", "snapshots":[{desk_id, broker, source, data.account...}]}
```
Expect `source: worker_ingress` + `backend: influxdb` (Worker→ingress→Influx→dashboard
render path). A 403 from this endpoint is NOT a server failure — it means your check
didn't establish the session. `stack_audit.py` implements this pattern.

**Triage restored files by need, not sentiment:** after a cleanup-and-restore,
classify each restored file: needed by active crons/server (keep),
DB-already-migrated SQL (archive), superseded temp creds (archive). Archive to
`_archive_<date>/restored-unneeded/` with a marker file per item, never delete
bare.

**Stale scheduled tasks:** when a desk is removed/archived (e.g. moomoo
replaced by alpaca-3), its `FibStationCron-<desk>` scheduled task becomes an
orphan that fires every 30s doing nothing. Delete via elevated `schtasks`:
```powershell
Start-Process schtasks -ArgumentList '/delete','/tn','FibStationCron-moomoo','/f' -Verb RunAs -Wait
```

## OmniRoute Free-First Routing Policy

Fib Station uses OmniRoute (`:20128`) as the primary LLM gateway. The routing policy is **free-first**: free/subscription routes must be used unless a defined escalation event permits paid metered routes.

### Scoped Key Architecture
Two scoped API keys (never paste into chat; persist in local env store only):
- `fib0-agui-server`: `policy:auto-best-free` scope, `$0.50/day` + `$10/month` cap. Routes to `auto/best-free` only. HTTP 402 on any non-free model.
- `hermes-overseer-escalation`: `policy:escalation` scope, `$5.00/day` + `$100/month` cap. Escalation permits paid routes only for defined events.

### Defined Escalation Events (paid routes permitted)
- `CONFLICTING_RESEARCH` — models disagree on analysis
- `ABNORMAL_VOLATILITY` — market move exceeds threshold
- `PORTFOLIO_RISK` — position sizing exceeds limits
- `FAILED_LOWER_TIER` — free-tier reasoning failed
- `SILENT_DETERIORATION` — deterministic behavior drift detected

### Free-First Policy Enforcement
- `provider_fallback.py` (`ProviderRouter`): `can_use_paid_route()` gates paid routes; `get_selected_route()` skips paid unless escalation active; `trigger_escalation()`/`clear_escalation()` manage events.
- `windows_fib_station_server.py`: Both OmniRoute call sites return `INFERENCE_UNAVAILABLE` on HTTP 402 (paid cap) and 429 (rate limit) — deterministic fallback, NOT silent degradation.
- `log_route_transition()` returns `ROUTE_ALERT` string on paid-route activation.
- `check_silent_deterioration()` returns `SILENT_DETERIORATION` alert on model drift or empty response.

### Key Rotation Procedure
1. Revoke exposed key via `DELETE /api/keys/{id}` with management key.
2. Create scoped key via `POST /api/keys` with explicit `key` value, scopes, and `dailyUsageLimitUsd`.
3. Set budgets via `POST /api/usage/budget` with `apiKeyId`.
4. Persist new key value to local env store (`omni_keys.env`).
5. Update `OMNIROUTE_API_KEY` in `.env`.
6. Verify old key returns HTTP 401/400, new key works on `/v1/chat/completions`.
7. Never paste key values into chat.

### Cost Per Decision Tracking
Track cost per useful decision, not merely tokens. If a model costs 30× more but changes zero trades, kill that route. If it saves one disastrous execution, escalation is justified.

### Pitfall — `policy:bypass-provider-quota`
An OmniRoute key with `policy:bypass-provider-quota` defeats free-first routing by forcing paid routes even when `auto/best-free` is available. Always check key scopes before assuming free-first behavior. Revoke any key with this policy.

## Working From a Prior Audit (checkpoint discipline)

Long audits span sessions, and the user will hand you a prior report as the starting point. Treat it as a checkpoint, not a warm-up.

- **Do not re-derive what a prior pass already proved**, and do not re-audit the whole estate before acting. Read the existing report, take its proven facts as given, and execute the unresolved items.
- **Checkpoint to durable files as you go.** The report plus a written "what has been inspected / what has not" block is what lets the next session resume without repeating work. A session that ends with findings only in the transcript leaves nothing behind.
- **Spend tokens on evidence, diffs, and changes — not narration.** Targeted `grep`/hash/`git log` lookups over the specific symbols in play; never traverse dependency trees or re-read a large report end to end.
- **Verify the checkpoint's facts that can drift** (running PIDs, ports, deployed revisions, git HEAD) with one cheap probe each, then move on. Facts about code layout and lineage do not need re-proving.
- When the estate is too large for one window, finish one coherent tranche, commit and push it, leave the live system working, and write the exact next step — do not stop mid-way with half-applied destructive changes.

### Pitfall — prior audit may have checked the WRONG checkout (2026-09-24)

A prior audit can be completely wrong if it audited the wrong source tree. The Fib Station system has multiple checkouts that may all look like "the current system":

| Checkout | Branch | Role |
|---|---|---|
| `trading-system-overhaul-2026-07-23` | `feat/ui-hardening-premium` | **THE RUNNING SYSTEM** (server PID on port 5000) |
| `fibstation-equities` | `fix/central-passive-cron-removal` | Migration/canonical target |
| `fibstation-fly` | `feat/fly-backend` | Fly migration target |

**The running checkout may have ALL the modules that the migration target is missing.** In this case, `overseer/research_interpretation.py` (25,264 bytes) exists in the running checkout but is EMPTY in `fibstation-equities`. An audit that checked `fibstation-equities` would declare `overseer/` broken — but it's only missing from the migration target, not from the running system.

**Before auditing code, find which checkout the running process uses:**
```bash
netstat -ano | findstr :5000          # Find PID
wmic process where processid=<PID> get processid,commandline   # Find checkout path
```
The CommandLine will contain the full path to `windows_fib_station_server.py`. The `.venv` in that path reveals the checkout root. **Never assume the checkout you're in is the one the server is running from.**

### Pitfall — migration targets ≠ production (2026-09-24)

Fly.io suspension, Vercel 404, and Cloudflare Access gating are MIGRATION TARGET statuses. They are NOT proof that the localhost system is down. The current authoritative runtime is `localhost:5000`. A system where Fly is suspended and Vercel returns 404 can still be fully operational on localhost.

## Crash Loop Diagnosis (server boots then dies within seconds)

The server may complete its full boot sequence (including `serve_forever starting`) but crash within 1-3 seconds. Evidence:
- `logs/fib-station-server.err.log` shows `[boot-timing] + Xs serve_forever starting server now accepting requests` as the LAST line
- `logs/fib-lifecycle-state.json` has `classification: "unexpected_process_exit"`
- Dozens/hundreds of `fib-station-threaddump-*.log` files in `logs/`
- `netstat` shows port 5000 LISTENING but `curl` gets connection refused

**Diagnostic sequence:**
1. Read the most recent `fib-station-server.err.log` — find the LAST log line
2. Read `logs/fib-lifecycle-state.json` — check `previous.pid`, `reason`, `evidence`
3. Find the newest threaddump (`ls -lt logs/fib-station-threaddump-*.log | head -3`)
4. Grep the threaddump for the crash frame
5. Check `logs/fib-supervisor.heartbeat` — if stale (>30 min), the watchdog is not catching the crash
6. Check Windows Task Scheduler for `FibSupervisor` and `FibSupervisorWatchdog` status
7. Check `logs/fib-station-server.err.log` for the PREVIOUS crash cycle's evidence

**Common causes:**
- `urllib.request.urlopen(timeout=N)` blocks on SSL context creation — the whole call, not just the socket — see `references/uninterruptible-blocking-io.md` pattern
- Missing `FIB_STATION_ROOT` env var causes `PROJECT_ROOT = parents[1]` to resolve to wrong directory → `FileNotFoundError` on bridge load (but AFTER imports succeed)
- Outbound HTTP call in a background thread hangs, supervisor watchdog kills it
- Windows SSL context creation (`ssl._load_windows_store_certs`) blocks for minutes, timeout never applies

## Estate Consolidation & Canonical Source of Truth

When several trees each claim to be "current" (live runtime checkout, code-only repo, newer-architecture branch, per-desk copies), the deliverable is ONE handoff repo with the verified source in it — not a narrative about the ambiguity. Full commands and the copy/verify recipe: `references/estate-consolidation.md`.

Rules, in order:

1. **Prove what runs before choosing.** Port → owning PID → process command line → the launcher that started it. Then confirm the process is serving the code you think it is: Fib Station's `/api/health` returns `process.server_source_sha256`; compare it to `sha256sum` of the server file on disk. A matching hash is proof; matching paths are not.
2. **Compare trees by per-file content and per-file commit, never by repo date or file size.** Hash the specific files and read `git log -1 --format='%h %ci %s' -- <path>` for each. A *larger* file is often the older one, because the later commit removed code.
3. **Baseline BOTH test suites before moving a byte, then diff the failure SETS.** `comm -13 old.txt new.txt` must be empty for "zero new failures"; equal pass counts can hide a different failure set.
4. **Copy source only, mirroring the PRODUCTION layout at the repo root.** Path-dependent tests resolve `scripts/../desks/`-style relatives; tidying a runtime into a `server/` subdirectory silently breaks them. Match the running tree's shape or spend the session chasing import errors.
5. **Re-run the suite after the move and fix the gaps it exposes** (sibling packages the server imports, runtime assets a contract test reads) before committing anything.
6. **Commit additive-only:** `git diff --cached --name-status | grep -v '^A'` should show only your `.gitignore` edit. Anything else means you overwrote working source.
7. **Machine-verify every path you wrote into the handoff/report** — extract the backticked path literals and stat each one. Prose that names files rots immediately otherwise; conflating two same-named packages (`bridge/` vs `scripts/bridge/`) is the easy mistake.

### Consolidation pitfalls

- **Name-based exclusion skips real source.** A directory called `state/` inside a package is a module package, not runtime state — scope skip lists per tree, not globally. After any bulk copy, re-run the suite; its import errors are the cheapest detector.
- **Do not overwrite a newer tree just because the other one is "the live one".** Check the per-file commit before overwriting; if the repo's copy is newer, leave it and record the divergence as an unresolved discrepancy for deployment-provenance follow-up.
- **Another workflow may be editing the repo you are committing to.** Run `git status --porcelain` before declaring done. Files staged by someone else (an orchestrator's compose spec, lockfiles) are theirs: commit only your own paths (`git commit -m ... -- <path>`), leave the rest staged, and report them. Never `git add -A`; never unstage another workflow's work.
- **`.env*` ignore rules also hide `.env.example`.** Re-include it with `!.env.example` and confirm via `git check-ignore -v`.
- **Validate JSONC config string-aware.** `re.sub(r'//.*', ...)` truncates `"https://schema.cloudflare.com/..."` and reports a false parse failure; strip only outside string literals, then `json.loads` each `wrangler.jsonc` and assert name / main / DO bindings / migrations resolve.
- **Never change a deployed migration tag as cleanup.** Divergent tags across sibling Workers (one `vN-think`, others `vN+1-think`) are a finding to report, not to normalize — editing them mutates deployed state.

### Uninterruptible blocking I/O (server wedge → supervisor restart loop)

A stalled outbound call in a long-lived local server reads as a dead server: `/api/health` starves, the supervisor kills and restarts, the same work resumes, and it wedges again. Fix the root cause, not the symptom.

- **`urllib.request.urlopen(timeout=N)` does not bound the whole call.** On Windows the default SSL context is built inside `urlopen` *before* the socket timeout is armed — the thread trace runs `_req → urlopen → https_open → HTTPConnection.__init__ → ssl.create_default_context → load_default_certs → ssl._load_windows_store_certs`. That can block for minutes and the timeout never applies, which is why every page appeared to ignore its own timeout. Build the default context ONCE, cache it under a lock, and pass `context=<cached>` so the blocking call leaves the request path.
- **Keep certificate verification.** The cached context is the normal default (`verify_mode != CERT_NONE`, `check_hostname` true). Never `_create_unverified_context()` — caching is not verification.
- **A wedged socket read cannot be interrupted, so bound the operation, not just each request.** Run the work on a daemon worker and `join(deadline)`; if it is still alive, abandon it and return a partial result carrying an explicit gap. Guard the abandonment with a lock/set so N pollers cannot each start their own walk.
- Also pass a per-page timeout equal to the remaining budget and check a wall-clock deadline at the top of the pagination loop — pages-of-100 × a 15s timeout is hours when nothing bounds the sum.
- Verify with a deterministic test that stalls the read past the deadline and asserts: the call returns inside the bound with a partial/gap marker, the worker thread is released, `/api/health` still answers 200 while the stall is in flight, and the healthy path still parses pages.
- Diagnose from the server's own thread dump before touching a timeout value — read the newest dump and grep for the frame you suspect. Theory guessed the socket read; the dump named the cert store.

## Supporting References

- `references/estate-consolidation.md` — step-by-step consolidation: runtime-provenance commands, per-file tree comparison, failure-set diffing, source-copy filter, and the post-move verification checklist.
- `references/auditable-trade-event-ledger.md` — event taxonomy, schema/index checklist, migration order, APIs, performance rules, and end-to-end definition of done.
- `references/verification-and-workspace-integrity.md` — evidence ledger, truncated-output retry pattern, repository-root checks, and newline-preservation checklist.
- `references/sqlite-jsonl-compat.md` — specific patterns for SQLite ↔ JSONL coexistence in the Fib Station ledger.
- `references/alpaca-stream-symbol-validation.md` — Alpaca stream adapter symbol regex per asset class, failure mode when crypto branch is missing, verification snippet.
- `references/fib-station-market-data-hub.md` — Fib Station as centralized market data hub, preflight packet flow, shared streams, auto-switch.
- `references/top10-alert-daemon-fixes.md` — yfinance "possibly delisted" spam fix, dead-ticker Moomoo subscribe-batch poisoning guard, and the self-healing launcher restart pattern.
- `references/scripts-scripts-duplication-2026-08-05.md` — nested duplicate `scripts/scripts/` directory audit: how it was identified as redundant (no imports, no cron refs), moved to external archive, and verified clean.
- `scripts/dry_run_scalpers.py` — reusable dry-run harness that stubs order placement + state persistence across all scalpers (see "Dry-Run Verification of Live Scalpers").


## Canonical Risk Parameters (revised 2026-08-03 — live scalper constants)

> **Strategy revision (2026-08-03):** Continuous top-10 monitoring, top-5 rotation,
> 10% FIXED hard + trailing stop, NO fixed profit target, NO ratchets, NO scale-outs.
> This supersedes the 2026-07-25 table (which had a 30% target + ratchet ladder).
> These match the actual `*_STOP_PCT`/`*_LIMIT` constants verified live in
> `ruthless-momentum-scalper.py`, `-acct2`, `crypto-ruthless-scalper.py`, and
> `moomoo-ruthless-scalper.py`.

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (TradingView scanner; Moomoo pre-market rank premarket) |
| Entry | Only buy current top 5 (CORE_TOP=5) |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on top 10 (top-5 stress + ranks 6-10 rotation breakout) |
| Max positions | 5 concurrent |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Hard stop | **10% fixed** (`HARD_STOP_PCT = -0.10` / `0.10`) | Never changes |
| Trailing stop | **10% fixed** (`TRAIL_PCT = -0.10`) | Never ratcheted, never adjusted |
| Profit target | **NONE** | Ride until trailing stop exits |
| Scale-out / ratchet | **NONE** | Full position until exit |
| Sizing | **10% of equity, whole shares only** (`int()`, never fractional) | |
| Circuit breakers | Daily loss limit 3% (`DAILY_LOSS_LIMIT`/`MAX_DAILY_LOSS_PCT`) + consecutive-loss streak 3 (`LOSS_STREAK_LIMIT`) | halt NEW entries only |

### Order Rules
| Rule | Detail |
|---|---|
| Entries (RTH) | Limit near mid-price; market OK for entries during RTH |
| Entries (pre-market) | Limit buy, `extended_hours=True`, TIF day |
| Hard-stop exit (RTH) | **Market** sell (guarantees fill on a gap) |
| Hard-stop exit (extended) | Stop-limit at/near CURRENT market, `extended_hours=True` / `fill_outside_rth=True`, TIF day — NOT a plain limit at the stop price |
| Trailing stop | Only RTH (unsupported extended on Alpaca); extended uses stop-limit at 10% level |
| Protective stop on entry | Armed ONLY after broker fill confirmed (`/v2/positions` qty>0), NEVER before, then verified against open orders; extended-hours exits stop-limit/limit |
| Never fractional | All qty whole ints (user hard rule 2026-08-03) |

## File-Tool vs Terminal Filesystem Divergence (Pitfall, learned 2026-08-03)

When editing test/production files that a **terminal-executed consumer** reads
(pytest, cron jobs, scalper scripts), file-tool writes (`write_file`/`patch`) may
not persist to the disk the terminal backend sees — files can show as `AD`
(added-then-deleted) in git and vanish from `ls`, while `__pycache__` keeps the old
`.pyc`. Symptoms: pytest keeps running OLD test logic after you rewrote the test,
or an edited file "disappears."

Workaround (what worked):
- Verify persistence immediately with the terminal: `ls -la <file>` and read the
  head — not just the file tool's "verified: true".
- If the file tool's write is not visible to the terminal, write the file via
  **terminal heredoc** (`cat > tests/foo.py <<'EOF' ... EOF`), which landed on the
  disk pytest/cron actually reads.
- Confirm with `md5sum` before/after a repeat run when state/byte-identity matters.