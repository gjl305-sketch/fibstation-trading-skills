---
name: multi-desk-trading-architecture
description: Design trading systems as isolated per-desk modules.
tags: [architecture, trading, isolation, modularity, cron, daemon]
---

# Multi-Desk Trading Architecture

Design a trading system as a collection of **isolated desks**, where each desk is a deep module that owns its own scheduler, scripts, state, logging, broker adapter, and agent — communicating with the rest of the system only through a narrow broadcast seam.

Use this pattern when:

- A trading system has 2+ accounts/brokers that must not interfere with each other
- Each desk needs independent failure domains (one desk crashing must not halt the others)
- UI and oversight agents (e.g. Hermes default profile, Telegram bots) consume events from all desks
- Pre-market, RTH, and after-hours sessions scripts have different stop/alert semantics
- The user's rule is "every desk should have its own directory with its own crons, scripts, logs, only 1 daemon per desk, 1 agent, skills, bridges, ws, and anything related to it in isolation but globally accessible and exports data to where needed in UI"

## Vocabulary

Use the `codebase-design` glossary throughout: **module**, **interface**, **implementation**, **depth**, **seam**, **adapter**, **leverage**, **locality**. A desk is a **deep module**; the broadcast adapter is the **seam**; UI consumers and oversight agents are **adapters** at that seam.

## Desk shape (canonical)

Each desk is a top-level directory under the project root. Inside it:

```
desks/<desk-id>/
├── README.md               # desk identity: broker, account, strategy, owner agent
├── cloudflare/             # THE desk scheduler + executor (wrangler.jsonc, migrations/, src/)
├── .env                    # desk-local secrets (broker keys if not in CF secrets)
├── logs/                   # decision_log.jsonl, scanner_log.jsonl
├── state/                  # runner_state.json, positions, entry_halted flags
└── skills/                 # desk-local skills if strategy diverges
```

The desk's **interface** to the rest of the system is exactly:

- `start()` — launch the desk daemon
- `stop()` — halt the daemon cleanly (cancel pending, let in-flight finish)
- `status()` — return daemon + broker + last-tick health
- `events()` — event stream adapter that the UI and oversight agents subscribe to

Everything else (scalper logic, broker API details, stop arithmetic) is **implementation** — invisible to callers.

## The broadcast seam

All desks publish domain events through a shared broadcast adapter at the seam. The adapter is the single point where desks leak (intentionally) into the wider system:

- `desk.fill(symbol, qty, price, side)` — a fill confirmed by the broker
- `desk.stop_armed(symbol, order_id, stop_price)` — a protective stop landed
- `desk.alert_triggered(symbol, rule)` — a price alert fired (e.g. +10% upside)
- `desk.session_change(kind)` — premarket → RTH → after-hours transition
- `desk.halted(reason)` — entry halt or kill switch engaged

Adapters consume the stream:

- **UI adapter** — Fib Station's `/api/ws` fan-out pushes events to the dashboard
- **Hermes default adapter** — oversight agent gets Telegram alerts on halt/circuit
- **hermes-trading adapter** — trading agent gets fill and stop events

Two adapters justify the seam: UI in production, in-memory fake in tests.

## Adding or removing a desk (concrete wiring)

A desk is "active" only when every one of these is wired. Adding a desk means touching all of them; removing a desk means stripping it from all of them. Miss one and the desk silently never runs (or a retired desk keeps trading).

Add a desk (`<id>`, e.g. `alpaca-3`):

1. `desks/<id>/` — isolated dir + `config.py` (DESK, API_KEY_ENV, SECRET_KEY_ENV, ACCOUNT_CHANNEL="<id>:account", DESK_SLOT).
2. `bridge/account_ws.py` `ACCOUNT_CHANNELS` — add `"<id>:account"` (the broadcast channel to the overseer).
3. `scripts/broker_adapters.py` `ACCOUNTS` — add `"<id>": (KEY_ENV, SECRET_ENV)`.
4. `scripts/windows_fib_station_server.py` — add `adapters["<id>:account"]` (this is how the Fib UI displays the desk).
5. `scripts/cron/register-fib-cron-desk.ps1` `ValidateSet` — add `<id>`.
6. `scripts/cron/register-all-desks.ps1` foreach list — add `<id>`.
7. `scripts/cron/jobs.json` — add the desk's jobs (mirror a sibling desk's core set: scalper, eod-flatten, stop-guardian, stop-guardian-crypto, crypto-scalper, position-alert).
8. `.env` — add the new key/secret env vars.

Remove a desk: strip `<id>` from every active account list — `ACCOUNT_CHANNELS`, `eod_flatten.py` `ACCOUNTS`, `position-alert-cycle.py` `--account` choices, `stop_loss_guardian.py` (choices + `accounts` list), `jobs.json`, both register-*.ps1, and the test fixtures (`test_desk_parity.py` DESKS / COMPLETE_DESKS, `test_account_ws_unit.py` channel list). Keep the desk's directory on disk (archive, don't delete) unless told otherwise.

Shared-vs-copied split: `eod_flatten.py`, `stop_loss_guardian.py`, `position-alert-cycle.py`, `crypto_scalper.py` are **shared** — one script serves many desks via `--account <id>`. The momentum scalper (`ruthless-momentum-scalper-acct<N>.py`) is **copied per desk** and its account is HARDCODED (see pitfall below).

## Scheduling: owned by the desk's CF Worker (local fib_cron REMOVED)

A desk's scheduler is now its **Cloudflare Worker** — the desk daemon (`fib_cron.py poll`) is LEGACY and was removed: local stop-loss guardians, EOD flattens, premarket scans, position-alert cycles, and crypto scalpers were all disabled 2026-09-06 after the Workers owned the full cycle. Never re-introduce local cron executors for a desk; add the job to the Worker's `runCycleLocked()` instead.

Per-desk scheduler shape (inside `desks/<id>/cloudflare/`):

```
desks/<desk-id>/cloudflare/
├── wrangler.jsonc        # triggers.crons: ["* * * * *"], CASCADE_OFFSET_MS + CASCADE_INTERVAL_MS vars
├── migrations/           # THIS desk's OWN 00X_*.sql (never shared across desks)
└── src/
    ├── index.ts          # scheduled() -> /internal/cascade-arm -> alarm() -> runCycleLocked()
    └── protected_order.ts
```

Each desk owns its own D1 database (wrangler `d1_databases` -> `fib-alpaca-1-db`, `-2-db`, `-3-db`). **Never point two desks at one DB and never share a migrations directory** — user rule: every file must be unique for every worker and its account. A desk found bound to a legacy shared DB (e.g. albaca-3 on `trade_db`) must be rebounded to a dedicated DB before migrating.

**The 60s cascade (sub-minute stagger is impossible with cron alone):**

1. CF cron is minute-granular — every desk on `* * * * *` would fire at :00 in parallel. Instead the cron only **arms** the Durable Object alarm: `scheduled()` POSTs `/internal/cascade-arm`, which reads `CASCADE_OFFSET_MS` (alpaca-1=0, alpaca-2=40000, alpaca-3=80000) and calls `state.storage.setAlarm(now + offset)`.
2. The DO `alarm()` handler runs the cycle and re-arms itself every `CASCADE_INTERVAL_MS` (60_000). With offsets 0/40/80s inside the minute the desks stagger at 40s and **never run in parallel**.
3. Verify the cascade is live by querying each desk's D1 `desk_daily_logs` — `cycle_count` should advance every cycle and every desk has its own row.

The cycle is an 11-step fixed order in `runCycleLocked()`: TIME_CHECK, PORTFOLIO_STATE, BROKER_RECONCILIATION, DAILY_LOG_READ, SCAN, ANALYZE, DECIDE, EXECUTE, LOG, DISTRIBUTE, DAILY_LOG_UPDATE — with a `phase_times` trace so a skipped phase is visible in the checkpoint. See `cloudflare-deployment` skill -> `references/desk-cascade-scheduling.md` for the full spec (exit protocol, technical stack, D1 tables).

## One agent per desk

Each desk has exactly one Hermes profile (the agent). The profile's `agents/<desk>/personal.md` carries desk identity. Cross-desk communication goes through `shared-notes.md`, never direct imports of another desk's state.

Oversight agents (default profile, Telegram bots) are **not** desks — they are adapters at the broadcast seam. They read events; they don't execute trades.

## Session scripts (premarket / RTH / after-hours)

A desk's session behavior is a **seam** with three adapters:

- **premarket session** — broker-side stop/limit below entry or current price, 10% upside WebSocket alert; on alert, wake agent, cancel old stop, replace 10% below new price, set fresh +10% alert
- **RTH session** — takes over at open; market sells OK for exits
- **after-hours session** — same as premarket; no trailing stops

No fixed profit targets. No non-broker-side trailing stops. All stops are broker-side (limit sells with `extended_hours=True` outside RTH).

The session adapter is chosen by the desk daemon based on market clock — the cron `only_hours_et` window gates which session script runs.

## Per-desk execution cascade (sequential, not parallel)

A desk's cycle runs **sequentially in one process** — the cascade. Never parallel within a desk (that creates race conditions on shared state files) and never parallel across desks (that creates broker-side order conflicts when two desks target the same symbol). The 40s stagger between desks (see Scheduling above) enforces this across Workers.

Session gating (premarket / RTH / after-hours) is enforced by the Worker's broker-clock `session()` check at TIME_CHECK — the desk halts outside hours entirely and only brokers-native entries in REGULAR.

## Cleanup discipline (migrations)

When migrating from an old layout (e.g. scattered cron jobs in gateway profiles, duplicate script trees in `AppData\Local\hermes\scripts`):

1. **Inventory first.** Run `cronjob list` and `find . -name "*.py"` across every directory. Build a dependency map — which scripts are imported by live code, which are referenced by cron jobs, which are truly orphaned.
2. **Archive, never hard-delete.** Move stale dirs to `archive_cleanup_<date>/`. The repo has a preservationist policy — append-only on SOUL/context-notes/shared-notes/personal/MEMORY. Same discipline applies to code.
3. **Bring the replacement online BEFORE removing the old driver.** The old gateway crons were the live driver — removing them without starting the cascade daemon would have halted trading. Always verify the new driver is polling before cutting over.
4. **Verify parent→child chains, don't kill them.** Two python processes for one daemon is by design on Windows. Kill only after proving via `netstat` + log tail that the target is broken (see `hermes-process-diagnostics` skill).

## Repo consolidation and archive pattern (2026-09-19)

Trading-system estates accumulate multiple generations of repos. Before deleting any directory, preserve its unique commits upstream and archive the directory.

**Provenance-first deletion rule:** A directory can be archived (not deleted) when:
- Its source files are byte-identical to the canonical successor (verified via MD5/hash comparison).
- Its unique commits have been pushed to a backup branch on GitHub (`backup/<description>-<short-hash>`).
- Its runtime/deployment provenance is confirmed resolved (see Deployment provenance below).

**Archive, not delete:** Move obsolete directories to `_archive_<date>/` under the project root. Compress the archive. Never `rm -rf` without a backup. This preserves rollback capability and satisfies the preservationist policy.

**Deployment provenance verification:** Before declaring a desk repo obsolete, confirm which source tree the deployed Cloudflare Workers pull from. Check `wrangler.jsonc` existence and `main` entry — the tree containing `wrangler.jsonc` is the deployment source. If a repo lacks `wrangler.jsonc`, it is NOT the deployed source. Verify via endpoint probes (not `wrangler versions list` which can lag).

**.gitignore hygiene for trading repos:**
- Add exclusion rules for generated/runtime artifacts: `.wrangler-dry-run/`, `*.jsonl`, `state*`, `learned_patterns/`, `logs/*.jsonl`, `node_modules/` (in code repos), `_archive_*/`.
- Verify no generated files are tracked: `git ls-files | grep -E '\.jsonl$|\.wrangler-dry-run|state.*\.json'`.
- Commit `.gitignore` updates as a separate commit so future pushes don't accumulate junk.
- The live working tree may have 79k+ tracked files and be effectively unpushable — use snapshot branches for that repo; keep the clean code repo (~618 files) as the pushable canonical.

**Dual-repo canonical structure (confirmed 2026-09-19):**
- `fib-station-code` (remote `gjl305-sketch/fib-station`): Canonical pushed code repo (~618 files). Contains desk `wrangler.jsonc` deployment configs, shared contracts, Python runtime bridge, cron scripts.
- `fibstation-equities` (remote `gjl305-sketch/fibstation-equities`): Newest Cloudflare-first architecture (~505 files). Contains worker-core, central agent, scout/equity-scan, desk implementations WITHOUT per-desk `wrangler.jsonc`.
- Live runtime directory (`trading-system-overhaul-2026-07-23`): Contains the actual running server (`scripts/windows_fib_station_server.py`), scripts, cron, `.env`. NOT the development source. Effectively unpushable due to 79k tracked files; uses snapshot branch workaround.
- **Do not create yet another canonical repo.** The split (code repo + architecture repo) is intentional and covers different layers.

## CF Worker storage budget (zero per-cycle persistence — canonical)

User rule: **persistence IS the packet.** Desk Workers persist NOTHING per cycle. Per-cycle state (checkpoint, latest_snapshot, cycle_decisions, market_watchlist, watchlist, recent_trades, last_station_update, reconciliation_cursor) lives in DO instance memory ONLY (`LOCAL_ONLY_STATE_KEYS` in the sg/sp helpers — never DO SQLite, never D1). It streams to the Fib Station over the bridge WS every cycle (`ledger.snapshot`, `market.watchlist`, `market.decisions`, `daily_log.entry`) and the station appends it to the desk's local daily-log MD + state JSONL. The overseer migrates local logs to D1 in ONE batched write per desk per day (EOD). Workers also drop per-cycle D1 writes entirely — desk_decisions and desk_scans INSERTs are gone; the only remaining per-cycle CF touch is `setAlarm` (schedule API, not a row op).

The one deliberate exception: order-safety keys (`order:*`, `pending_crypto_stops`, `blocked_symbols`, `alarm_mode`, `server_preflight_packet`) STAY in DO storage — eviction dropping the crypto-stop queue strands a filled position without its protective stop (real incident: two positions unprotected). These are event-driven and tiny; they are not "data persistence", they are the stop-arming invariant at the broker edge.

Drive with a quota-aware storage helper (`sg`/`sp`/`sgMulti`/`spAll`): memStore-first cache; on DO quota error (`Exceeded allowed rows read/written ... Durable Objects free tier`) latch `storageDegraded` and fall back to a D1 `desk_state_mirror` table (migration 003) so snapshot/status endpoints still return 200 with `source:"d1_mirror_or_memory"` instead of 503ing. DO free-tier row quotas are the constraint that forces all of this — snapshot polls + per-cycle checkpoint rewrites are what exhaust them.

Rate limiting: every desk gets a `ratelimits` binding (`DESK_RATE_LIMIT`, `namespace_id` unique per desk: 3001/3002/3003, `simple {limit:24, period:60}`) plus an in-code per-IP edge limiter; call `env.DESK_RATE_LIMIT.limit({key: pathname})` in fetch() for /internal/* and /client/account-events. Per-location + eventually consistent — bursts of 200s before 429s are expected; the in-code edge limiter (10s snapshot interval) masks binding tests from one IP.

Packet architecture: the station consumes one account WS per desk + one news WS + one stock-market WS (max 10 symbols: active trades + watchlist) + one crypto WS while weekend-trading; it builds a per-desk packet (clock/date/snapshot/scan/recent activity/news+catalsyt/fibonacci/patterns/market breadth + hermes-research per-account insights) and pushes it over the bridge WS (workers cannot reach 127.0.0.1 — server→worker WS push is the ONLY transport). Workers consume the packet at their cascade T0 instead of calling brokers for clock/snapshot/scan/news; optional Alpaca bars only for deeper technicals. Canonical desk symbols are BTCUSD-style; the shared Alpaca crypto socket delivers BTC/USD — the server maps stream symbol → packet symbol.

Worker timing contract: single `* * * * *` cron per desk (CF Free caps 5 triggers/account; crypto weekend arming is detected in code on Sat/Sun ET), alarm re-arms 60s stocks / 45s crypto, cascade offsets a1=0/a2=40000/a3=80000 — packet must be materialized before the desk's T0. Full depth: `references/worker-storage-and-packet.md`.

## Per-desk performance analysis (broker truth)

Pull closes per desk from Alpaca fill history and FIFO-match round trips — never estimate from D1 (D1 holds orders/decisions, not fills). Recipe + pagination pitfalls: `references/broker-performance-pull.md`.

## When NOT to use this pattern

- Single-account systems — the overhead isn't worth it
- Research/backtest-only work — no live daemon, no broadcast seam needed
- Systems where all accounts share identical strategy and risk — one desk, multiple accounts inside it

## Pitfalls

- **Don't share `decision_log.py` across desks as an import.** Each desk writes to its own `logs/decision_log.jsonl`. A shared import creates coupling that defeats isolation. If the logging format must be consistent, share a schema file in `references/decision-log-schema.json`, not the module.
- **Don't put the broadcast adapter inside the desk.** It lives at the seam — in a top-level `bridge/` or `broadcast/` directory that desks import from. Otherwise desks become coupled to each other's adapter implementations.
- **Don't let oversight agents execute trades.** They're adapters at the seam — read-only. Trade execution stays inside the desk's agent.
- **Session script ownership.** Premarket/RTH/after-hours scripts are inside the desk, not shared. Even if the logic is identical across desks today, the strategy will diverge — keep the seam clean.
- **DO storage multi-get returns a Map, not a Record.** `state.storage.get(keys[])` types as `Map<string, unknown>`; a helper that returns `Record<string, unknown>` breaks every caller with `'stored.get' is of type 'unknown'` (TS18046 — `.get` resolves through the index signature to unknown and is uncallable). Return `Map<...>` and keep `.get()` call sites.
- **Bulk regex transforms rewrite the helper bodies you just inserted.** If you insert a storage helper then regex-replace `storage.get/put` across the whole file, the helper's own bodies get rewritten into self-recursion. Replace the helpers LAST, or anchor-replace exact spans.
- **Deploy from the tree that has node_modules; sync the code repo afterwards.** The live/deployable desk source lives with its deps (working tree); the code-only repo mirror goes stale quickly and must be copied over after every worker change or the next agent deploys the old version.
- **Verify live behavior via endpoint probes, not `wrangler versions list`.** The versions/deployments list can lag or show an older page while the deploy response already named the new version. Probe what only new code does (e.g. eod-flush 401/200, `storage_degraded` flag, D1 row freeze across a 60s window) to confirm what is actually live.
- **Alpaca fill history pits**: `/v2/account/activities` (NOT `/v2/account_activities` — 404), `page_size` max 100 (500 → 422), page via `page_token` = last activity id. See `references/broker-performance-pull.md`.
- **Legacy scalpers hardcode the account — never clone them verbatim.** The per-desk momentum scalper (`ruthless-momentum-scalper-acct<N>.py`) does NOT read `config.py`: it hardcodes its key env names (e.g. `ALPACA_LIVE_DATA_*`), account id (`alpaca-2`), and state/ledger suffixes (`*_acct2`). A byte-identical copy dropped into a new desk's directory still points at the OLD account and would place duplicate orders on it. When adding a desk, rewrite the scalper's key-loading function, account id, and file suffixes for the new desk, then grep for old-account residue (old key env name, old account id, old suffix) to prove none remains. Only the NEW desk modules (`daemon.py`, `cron_equities.py`) read `config.py` — the legacy scalpers do not. The per-desk momentum scalper (`ruthless-momentum-scalper-acct<N>.py`) does NOT read `config.py`: it hardcodes its key env names (e.g. `ALPACA_LIVE_DATA_*`), account id (`alpaca-2`), and state/ledger suffixes (`*_acct2`). A byte-identical copy dropped into a new desk's directory still points at the OLD account and would place duplicate orders on it. When adding a desk, rewrite the scalper's key-loading function, account id, and file suffixes for the new desk, then grep for old-account residue (old key env name, old account id, old suffix) to prove none remains. Only the NEW desk modules (`daemon.py`, `cron_equities.py`) read `config.py` — the legacy scalpers do not.
