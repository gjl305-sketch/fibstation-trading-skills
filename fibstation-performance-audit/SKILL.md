---
name: fibstation-performance-audit
description: Use when auditing FibStation desk trading performance.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [trading, fibstation, audit, performance]
    category: trading
---

# FibStation Performance Audit

Audit actual trading performance of FibStation (Fly) and desks alpaca-1/2/3:
broker-verified evidence from the live Fly journal, round-trip aggregation,
win-rate drag ranked by dollar impact. Read-only: no orders, no strategy/risk
changes, no deploys without separate approval. Benchmark against the user's
rules: price movement primary; 10% fixed hard+trail stop, no profit target, no
scale-outs; MKT in RTH / limit in extended hours; max 30% equity per position;
premarket + RTH only.

## When to Use

- User asks to check FibStation / desk-agent performance, win rate, or losses.
- A trading day or multi-day window needs a what-went-wrong report.
- Before any strategy change: establish the verified baseline first.

## Procedure

1. **Plan file first.** Create/update `hub/plans/performance-audit-<date>.md` in
   fibstation-equities: goal, authority, sources, findings, todo, scratchpad.
2. **Verify live vs source before trusting any doc.** `GET /api/health` →
   `process.build_git_revision`; `git fetch origin main` and confirm that
   revision is origin/main. Local HEAD may be ahead or behind — never assume
   local == deployed. Flag any doc with last-verified >7 days old as STALE and
   verify against live endpoints (SOURCE_OF_TRUTH / CURRENT_STATE_REPORT age fast).
3. **Pull evidence (deterministic, Layer A — no LLM).** Working anonymous endpoints:
   - `/api/overseer/daily-performance` — today only (`latest()`), authoritative
     `actual.closedTrips / fillCount / realizedPnl / winRate` per desk, plus
     attribution + missed_plays. Large (MBs) — save to scratch, parse in code.
   - `/api/research/timeline?limit=1000&after=<ISO>&before=<ISO>` — broker-verified
     fill cache. Page backwards with `before=`; each page caps below the limit.
   - `/api/daily-packet/status` — cycle completion per desk (infra health:
     completed vs missed of 195 slots separates infra failure from strategy failure).
   - `/api/ledger/health`, `/api/diagnostics/agents`, `/api/market/clock`.
   Session-gated (expect 403 without owner session, that is the gate working,
   not a backend outage): `/api/data/desk-snapshots`, `/api/data/trade-history`.
4. **Aggregate round trips before computing anything.** Timeline items are FIFO
   fill *fragments*, not trades — one position arrives as 4–14 rows. Group by
   `(broker, entry_order_id)`: sum qty/pnl, notional = Σ qty×entry_price,
   `ret = pnl/notional`, hold = max fragment hold. Only then compute per-desk
   WR, avgW/avgL, payoff, profit factor, expectancy, median ret/hold.
5. **Separate sizing from signal quality.** Compare desks on median `ret` and
   return distribution, not just dollars — a desk with 8× median notional
   dominates total P&L even with identical signal quality. Report both.
6. **Rank drag by dollars.** Return-bucket histogram vs the 10% hard stop
   (count losses < −5% and < −10%), same desk+symbol+day re-entry groups and
   their P&L (churn), worst symbols (n≥3), entry-hour distribution, hold-time
   distribution. Check attribution completeness (step 7) before blaming any signal.
7. **Check the learning loop.** If daily-performance attribution shows
   `(no signal recorded)` / `(no reason recorded)` / setup `?:?` for all trades,
   the evaluator cannot attribute outcomes — say so plainly; do not invent
   per-signal conclusions. That blindness is itself a top finding.
8. **Refute before reporting (dynamic-workflow).** Fan out two independent
   subagents: (a) a refuter recomputing every headline number from raw
   fragments, attacking FIFO artifacts; (b) a code tracer locating where the
   claim's data pipeline joins/breaks. Only surviving claims go in the report.
9. **Dogfood the deck.** Load the live URL; an unauthenticated deck showing
   UNAVAILABLE / AWAITING SNAPSHOT is the session gate, not proof the backend
   is down — verify via the API endpoints in step 3 before reporting UI bugs.
10. **Report.** Headline per desk (n, WR, P&L, PF, expectancy), what went wrong
    ranked by $ impact, infra vs strategy verdict, then a writing-plans
    improvement plan (bite-sized tasks, exact files, verification). Update the
    plan file's findings in the same pass.

## Pitfalls

- **Never compute win rate from raw timeline rows** — FIFO fragments split one
  exit into many rows and inflate/deflate WR; aggregate by entry_order_id first.
- **Quarantine FIFO pairing artifacts** — holds >1 day, entries predating the
  window, or multi-day holds on intraday symbols are pairing residue, not real
  holds; flag and exclude them from hold/stop statistics, list them separately.
- **Do not retry a slow analytics endpoint blindly** — if
  `/api/overseer/trade-performance?days=N` times out, fall back to the timeline
  fill cache and daily-performance; repeated long polls stall the audit and
  load the server. Record the timeout itself as a finding.
- **`closedTrips` (daily-performance) outranks fragment counts** — when the two
  disagree, the journal's verified closed-trip count is authoritative.
- **Empty attribution ≠ no signal existed** — desks may emit thousands of
  decisions while the evaluator records none; trace the join before concluding
  the strategy has no signal edge.
- **A healthy packet day proves infra, not strategy** — 195/195 cycles with
  negative expectancy means scheduling/transport works and selection/exit is
  the problem; keep the two verdicts separate.
- **D1 write recency is NOT a desk-liveness signal.** Checkpoints and scans are
  streamed over the bridge (`LOCAL_ONLY_STATE_KEYS`) rather than persisted to
  D1, so tables can stop receiving rows for weeks while the desk keeps cycling.
  Never report a desk "dead" from a stale `MAX(ts)` alone — verify with the
  daily-packet status, live wrangler tail, or deployment recency.
- **A 403 / error 1010 from a `*.workers.dev` host is a LAN/Access block, not a
  dead worker.** Service-token headers do not help. Reaching the worker through
  the authenticated wrangler API (D1 `--remote`, `wrangler tail`, deployments)
  works from the same machine — use that path before concluding anything.

## Cloudflare worker desks (alpaca-1/2/3)

When the user asks about the CF desks specifically, the Fly journal endpoints
may be unavailable; the wrangler API reaches the same D1 state directly.
Commands, schema, and the liveness-verification order:
`skill_view(name="fibstation-performance-audit", file_path="references/cloudflare-worker-desk-checks.md")`.
