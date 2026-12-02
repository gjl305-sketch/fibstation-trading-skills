---
name: fibstation-deployment-patterns
description: "Deploy and diagnose FibStation: CF assets, Vercel, Fly, overseer package."
---

# FibStation Deployment Patterns

**DEPLOY SOURCE: `gjl305-sketch/fibstation-equities` @ `main`, built from the
`hub/` subdirectory.** `gjl305-sketch/fib-station-v2` is LEGACY — it carries a
LEGACY banner in its `AGENTS.md`/`README.md`; do not develop or deploy from it.
Do not re-derive this: both repos' docs have disagreed with reality, so verify
the deployed build by hash, below, and treat the owner-of-record answer as
settled when one has been given.

```bash
# the build context must be hub/; --dockerfile alone does not set it
cd hub && flyctl deploy -a fibstation-equities --config fly-fibstation.toml --dockerfile Dockerfile.fib
# verify which tree is actually running
curl -s https://fibstation-equities.fly.dev/api/health | grep -o '"server_source_sha256":"[a-f0-9]*"'
sha256sum scripts/windows_fib_station_server.py   # must match the hash above
```

`hub/index.html` is the single canonical deck — a second `index.html` at the
repo root is drift, not an alternative.

**A local Windows runtime may still be running from `trading-system-overhaul-2026-07-23`.** That tree is the legacy lineage; if you find a process there, report the PID and its CommandLine path rather than auditing code in it.

## 0. System Health (check FIRST before any deploy)

Before claiming the system works or is broken, verify the LOCALHOST runtime first:

1. **Local server**: Find the PID owning port 5000 (`netstat -ano | findstr :5000` → `wmic process where processid=<PID> get processid,commandline`). The running tree may NOT be `fibstation-equities`. Confirm the CommandLine path.
2. **Local server HTTP**: `curl http://127.0.0.1:5000/` — must return 200. If port 5000 is LISTENING but curl gets no response, the server booted but crashed (see #4).
3. **Supervisor heartbeat**: Check `logs/fib-supervisor.heartbeat` — if stale (>30 min), the supervisor is dead or wedged.
4. **Crash loop detection**: Check `logs/fib-station-server.err.log` and `logs/fib-lifecycle-state.json`. If `classification: "unexpected_process_exit"` with multiple threaddumps today, the server is in a crash loop.
5. **Windows Scheduled Tasks**: `schtasks /query /fo table` — `FibSupervisor`, `FibSupervisorWatchdog`, `FibCrashRecovery`, `FibOverseerBridgeOwner` must be Ready/Running. `FibStationCron-alpaca-1/2/3` are **expected Disabled**: local `fib_cron` is dormant by design and Cloudflare worker crons own execution cycles — never "fix" them by re-enabling (verify execution on the CF side instead).
6. **Only after localhost is verified**: Check Fly (`flyctl list`), Vercel (`curl -o /dev/null -w "%{http_code}" https://fibstation-central-ui.vercel.app/`), and Cloudflare desk Workers (`curl https://fib-alpaca-N-agent.gjl305.workers.dev/status`).

### Critical pitfall: CommonJS test files break under `"type": "module"`

`fibstation-equities`'s root `package.json` sets `"type": "module"`, so any
migrated `require()`-based `.js` test fails with
`ReferenceError: require is not defined in ES module scope` — even in `hub/`,
which has no `package.json` of its own and inherits the root one. Rename those
to `.cjs`. A test that cannot run is worse than an absent test: it looks like
coverage.

The server may be running from `trading-system-overhaul-2026-07-23` (the donor checkout, branch `feat/ui-hardening-premium`) rather than `fibstation-equities` (the migration target, branch `fix/central-passive-cron-removal`). The `overseer/` Python package exists with all 22 modules in the running checkout but is EMPTY in `fibstation-equities`.

**Rule: Before auditing code or declaring the `overseer/` package broken, find which checkout the running process uses.** Check the PID's CommandLine — it will contain the full path to `windows_fib_station_server.py`. The `.venv` path in the CommandLine reveals the checkout root.

### The `overseer/` package

The server (`scripts/windows_fib_station_server.py`, ~7899 lines) imports 14+ submodules from `overseer`. The `overseer/` directory at the **running checkout root** MUST contain all `.py` source files. Verify with `python -c "from overseer.research_interpretation import interpret_pre_decision"` from the running checkout's directory. If only `__pycache__/` exists and no `__init__.py`, the server cannot start — but this means you're looking at the WRONG checkout.

## 0.5 Verify the deploy source BEFORE deploying (repo AGENTS.md may be stale)

A repo's own `AGENTS.md` can name an authoritative branch and deploy state that
contradict what the checkout and the live app actually show. Resolve that
conflict *before* the first push, because a deploy is what makes the wrong
lineage permanent.

Check all four; any mismatch is a blocker, not a footnote:

```bash
git rev-parse --abbrev-ref HEAD                    # am I even on a feature branch?
git branch -r                                     # does the branch AGENTS.md names actually EXIST?
git log --oneline -1 origin/<named-branch>         # is its head what AGENTS.md claims?
flyctl status -a <app>                            # which image is actually running?
curl -sS https://<app>/api/health                  # started_at + source hash: whose build is live?
git status --porcelain                            # uncommitted USER work that must not be bundled
```

**Never deploy from `main` when a feature branch is the working line** — and if
the local branch is `main` with unpushed commits, that is a finding to report,
not a licence to push.

**Protect uncommitted user work before staging anything.** Record it out of
band, then leave the file alone:

```bash
git diff <file> > "$SCRATCH/user-work.patch"   # backup only; do not stash/revert
git add <only my paths>                        # never `git add -A`
```

A commit that sweeps in someone else's uncommitted work makes the diff
unreviewable and buries the real change. Say so in the report and propose a
split; do not silently rewrite shared history.

**Preserve assets you did not create.** Before labelling a file in the repo root
"stray junk" and proposing deletion, actually look at it — check the magic
bytes and dimensions, and view it. Root-level binaries are often brand assets
or installers; a 100MB+ `.exe` in a Linux image is a real `COPY . /app` size
problem worth fixing with a targeted `.dockerignore` entry, not deletion.

```bash
python -c "import struct;b=open(F,'rb').read();print(b[:2],struct.unpack('>HH',b[164:168]) if b[:2]==b'\xff\xd8' else '')"
```

**Report an unresolved policy mismatch instead of resolving it yourself.** If a
UI surface hardcodes a risk parameter (stop %, target %) and the authoritative
house policy says otherwise — e.g. the crypto strategy sets `target_pct: None`
because the trail owns the exit — consume the authoritative setting if one
exists, and otherwise flag the mismatch explicitly. Do not invent a second
policy and do not quietly align the UI to the wrong one.



The server may complete its full boot sequence (including `serve_forever starting`) but crash within 1-3 seconds. Evidence:
- `logs/fib-station-server.err.log` shows `[boot-timing] + Xs serve_forever starting server now accepting requests` as the LAST line
- `logs/fib-lifecycle-state.json` has `classification: "unexpected_process_exit"`
- Dozens/hundreds of `fib-station-threaddump-*.log` files in `logs/`
- `netstat` shows port 5000 LISTENING but `curl` gets connection refused (process dies before accepting)

**Diagnostic sequence:**
1. Read the most recent `fib-station-server.err.log` — find the LAST log line
2. Read `logs/fib-lifecycle-state.json` — check `previous.pid`, `reason`, `evidence`
3. Find the newest threaddump (`ls -lt logs/fib-station-threaddump-*.log | head -3`)
4. Grep the threaddump for the crash frame: `grep -i "exception\|error\|traceback\|crash" <newest_threaddump>`
5. Check `logs/fib-supervisor.heartbeat` — if stale, the watchdog is not catching the crash
6. Check Windows Task Scheduler for `FibSupervisor` and `FibSupervisorWatchdog` status

**Common causes:**
- `urllib.request.urlopen(timeout=N)` blocks on SSL context creation (the whole call, not just the socket) — see `trading-system-auditability` skill §"Uninterruptible blocking I/O"
- Missing `FIB_STATION_ROOT` env var causes `PROJECT_ROOT = parents[1]` to resolve to wrong directory → `FileNotFoundError` on bridge load (but AFTER imports succeed)
- Outbound HTTP call in a background thread hangs, supervisor watchdog kills it
- **Background job re-parsing hundreds of MB on a short interval seizes the GIL** → health probes time out → supervisor `[wedged]` kill loop. Signature: repeated `[wedged]` lines in `logs/fib-supervisor.log` + huge journal/archive files. The standing fix is a freshness (mtime) gate in `overseer/research_archive.py` that skips re-archiving already-fresh days — check the gate is still in place before re-diagnosing from scratch.
- **Native `python311.dll 0xc0000005` from a repeating `faulthandler.dump_traceback_later` watchdog** (CPython dumps threads without the GIL). Signature: WER reports whose fatal dumps are truncated at `Windows fatal exception: access violation`, crashes landing on the dump tick, faulting module = python311.dll (never a `.pyd`). Fatal-only `faulthandler.enable` is safe; periodic `dump_traceback_later` must stay removed (commit `73a4204`).

## 2. Cloudflare deploy
Pitfall: `wrangler deploy` creates `assets: { directory: "." }`, scanning repo root. `node_modules/workerd/bin/workerd` = 127MB -> fails 25MB limit. Fix: `.wranglerignore` (exclude `node_modules/`, `.git/`, `.worktrees/`, `Desktop/`); `wrangler.toml`: `[assets]\ndirectory = "./dist"` (static) or delete `[assets]` (Worker); delete binary (`find . -path '*workerd/bin/workerd' -delete`); verify `.wranglerignore` committed and `frontend/dist` exists.

Desk Workers deploy from per-desk repos (`gjl305-sketch/fibstation-desk-alpaca-{1,2,3}`) via `npm run deploy` inside `desks/alpaca-{1,2,3}/cloudflare/`. Each desk vendors `@fib/worker-core` at `./worker-core`.

### Desk transport migration (WS→HTTP)
The current branch adds `DB: D1Database` and `D1_DAILY_LOGS` bindings plus a `PacketTransport` type to each desk's `index.ts`, replacing `WebSocket` with transport-neutral `PacketTransport` in `handlePacketProtocol`. This enables `POST /internal/packet-push` as the deterministic HTTP delivery path. **Verify the uncommitted changes in all 3 desk `index.ts` files are consistent before deploying.**

## 3. Vercel deploy
Pitfall: `.py` files trigger Python framework detection for static site. Fix: `.vercelignore`: `Desktop/`, `scripts/*.py`, `node_modules/`, `*.py`; `vercel.json` with `version: 2`, `buildCommand`, `outputDirectory: frontend/dist`; `index.py`: `from fastapi import FastAPI; app = FastAPI(); handler = app`.

### Vercel 404 diagnosis
If `fibstation-central-ui.vercel.app` returns 404, the frontend has NEVER been deployed to Vercel. This is a migration target status, NOT proof the localhost system is broken. Verify `frontend/dist/` exists with built assets (`index.html`, `assets/`), then `vercel deploy`.

## 4. Fly.io
Pitfall: `fly.toml` has `memory` vs `memory_mb` contradiction and missing `[mounts]`. Fix: `[mounts]`: `source = "fibstation_state"`, `destination = "/data"`, `processes = ["app"]`; `[[vm]]`: `cpu_kind = "shared"`, `cpus = 1`, `memory_mb = 256` (remove `memory = '1gb'`); deploy with `--yes`.

### Fly suspension
The Fly app can enter `suspended` state (e.g., `flyctl list` shows `suspended`). This is a MIGRATION TARGET status, NOT proof the localhost system is down. The local Windows server is the authoritative runtime.

### Fly CLI on Windows
`flyctl` commands may fail with "The system cannot find the path specified" on Windows. Verify `fly` is in PATH before running. If broken, use `wrangler` for Cloudflare operations and `vercel` for Vercel operations as alternatives.

### Fly truth-check (prove what actually runs before diagnosing or trusting it)
1. **Inventory first**: `flyctl apps list` + `flyctl orgs list` establish what exists platform-wide. A spec may name an "existing" service that was never deployed — absence with inventory evidence is a valid CONFIRMED finding; never simulate its success.
2. **Machine config JSON**: flyctl v0.4 has no `flyctl api` subcommand. Use `flyctl auth token` (never print it) + `curl -H "Authorization: Bearer $TOK" https://api.machines.dev/v1/apps/<app>/machines/<id> -o <scratch>/machine.json` for image, cmd, entrypoint, guest, mounts, services, restart policy, and an `events[]` timeline (ms-epoch timestamps).
3. **Secrets ≠ config env**: Fly secrets inject at boot and do NOT appear in machine `config.env` (which holds only `FLY_PROCESS_GROUP`/`PRIMARY_REGION`-style vars). Run `flyctl secrets list -a <app>` separately and emit **only the first column** (drop DIGEST/VALUE columns) for a names-only inventory.
4. **Entrypoint truth = boot logs, not the image ref**: wake with `flyctl machine start <id> -a <app>`, then `flyctl logs -a <app>` — the init line ``Preparing to run: `<cmd>` as appuser`` is what actually executes. Compare CMD verbatim against the local Dockerfile to tie image↔checkout.
5. **LAN blocks fly.dev DNS**: probe HTTP through a tunnel instead — `flyctl proxy <localport>:<internalport> -a <app>`, then curl `127.0.0.1:<localport>`.
6. **`flyctl ssh console -a <app> -C '<cmd>'` needs a provisioned publickey**; on `no supported methods remain` fall back to boot logs for process identity — do not burn time fighting ssh.
7. **Wake/restore baseline**: record the as-found state (machine stopped? app suspended?) → start → test → `flyctl machine stop <id> -a <app>` to restore it exactly; report the wake window as recorded evidence, not drift.
8. **"Request Handled" log lines do not imply 200** — static servers (gostatic) log 404s identically; curl the endpoint yourself (404 on `/api/*` behind a static image = no live API).
9. **API flake**: `api.machines.dev` resets connections (often the IPv6 path — `wsarecv: An existing connection was forcibly closed`); retry 3-4x before concluding the API is unavailable.

## 5. Architecture layers and their relationships

The system has 5 layers, each potentially broken separately:

| Layer | Component | Primary Target | Verification |
|-------|-----------|----------------|-------------|
| Local server | `scripts/windows_fib_station_server.py` | **localhost:5000** | `netstat -ano | findstr :5000` + PID→CommandLine |
| Desk Workers | `desks/alpaca-{1,2,3}/cloudflare/` | Cloudflare DO | `curl https://fib-alpaca-N-agent.gjl305.workers.dev/status` |
| Central | `central/fib-central-agent/` | Cloudflare DO | `curl` (302 = Access-gated) |
| Frontend | `frontend/dist/` | Vercel (migration) | `curl -o /dev/null -w "%{http_code}" https://fibstation-central-ui.vercel.app/` |
| Fly backend | `fly.toml` | Fly.io (migration) | `flyctl list` |

Data flow: local server → HTTPS packet push → desk `/internal/packet-push` AND `data_plane_relay.py` → central `/ingest` AND desk `/bridge?role=overseer` WS → central `/ws/ui` → browser.

## 6. data_plane_relay.py configuration
`scripts/data_plane_relay.py` forwards preflight packets to central `/ingest`. Default `FIB_LIVE_ROOT` is now `C:/Users/germi/Desktop/fibstation-equities` (changed from old donor checkout). Requires `FIB_BRIDGE_TOKEN` env var or reads from `.env`. Interval default 20s.

**Pitfall — data_plane_relay.py points to the wrong checkout.** If the running server is `trading-system-overhaul-2026-07-23` but `data_plane_relay.py` has `FIB_LIVE_ROOT` pointing to `fibstation-equities`, the relay will fail. Check the actual `.env` in the running checkout.

## 7. .env and secrets
No `.env` file exists in `fibstation-equities` (gitignored). The `data_plane_relay.py` reads `CF_ALPACA1_WORKER_TOKEN` from `.env` if `FIB_BRIDGE_TOKEN` is unset. **Never commit `.env`**. Verify tokens are set in the environment before running relay or deploy scripts.

The running checkout (`trading-system-overhaul-2026-07-23`) DOES have a `.env` file with all config including `ALPACA_PAPER_TRADE=true`, `FIB_AGENT_LINK_ENABLED=0`, `FIB_RUFLO_MCP_ENABLED=0`.

## 8. Supervisor and cron state

The `fib-supervisor.ps1` (PID 6156) manages the server via Windows Task Scheduler:
- `FibSupervisor` — main supervisor task
- `FibSupervisorWatchdog` — should catch unhealthy hangs
- `FibStationCron-alpaca-1/2/3` — desk cron tasks (can be DISABLED)
- `FibCrashRecovery` — crash recovery handler
- `FibOverseerBridgeOwner` — bridge ownership

**Critical pitfall:** cron tasks can be DISABLED in Task Scheduler even when registered. `schtasks /query /fo table /tn "FibStationCron-*"` shows status. Disabled tasks don't fire — and for FibStationCron that IS the correct current state (CF worker crons own execution); do not re-enable. Confirm nothing local runs them by sampling for `fib_cron` processes (excluding your own query's wrapper chain — see self-match pitfall in `hermes-process-diagnostics`) before declaring local cron active or dead.

**Supervisor heartbeat:** `logs/fib-supervisor.heartbeat` should be updated regularly. If stale (>30 min), the supervisor process is dead or wedged.

## 9. Verification
Before claiming fix:
- **Find the running PID and its checkout** (`netstat -ano | findstr :5000` → `wmic process where processid=<PID> get processid,commandline`) — THIS IS STEP ZERO
- `python -c "from overseer.research_interpretation import interpret_pre_decision; print('OK')"` — overseer package intact (in the RUNNING checkout)
- `curl http://127.0.0.1:5000/` — local server responds (or check `fib-station-server.err.log` for crash evidence)
- `cat logs/fib-lifecycle-state.json` — check for `unexpected_process_exit`
- `ls logs/fib-station-threaddump-*.log | wc -l` — count threaddumps (high count = crash loop)
- `cat logs/fib-supervisor.heartbeat` — check freshness
- `schtasks /query /fo table /tn "FibStationCron-*"` — cron tasks not Disabled
- `flyctl list` — app not suspended (migration target only)
- `curl -o /dev/null -w "%{http_code}" https://fibstation-central-ui.vercel.app/` — Vercel 200 (migration target only)
- `curl https://fib-alpaca-1-agent.gjl305.workers.dev/status` — desk `serverConnected: true`
- `git status --short` — confirm state is understood
- `python -c "import sqlite3; conn=sqlite3.connect('state/trade_log/ledger.sqlite3'); print(conn.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall())"` — ledger intact
