---
name: trading-pitfalls
description: >
  Critical trading pitfalls, workarounds, and platform quirks discovered across sessions.
  Covers Alpaca API edge cases, extended hours limitations, scanner quirks, MSYS path issues,
  and execution failures. Use when a trade fails unexpectedly, an API returns 403/422,
  a scanner returns bad data, or a script can't find files that should exist.
tags: [trading, pitfalls, alpaca, debugging, extended-hours]
---

# Trading Pitfalls & Workarounds

Durable lessons from live trading sessions. Each pitfall includes: symptom, root cause, fix, verification.

**WEEKEND-ONLY CRYPTO (user directive 2026-08-27, canonical):** crypto trading is Sat–Sun only,
never Mon–Fri. The window gate must be enforced inside `crypto_scalper.py` itself (fails
closed) — cron `weekly_windows` config alone is NOT sufficient (it can be uncommitted/stale and
event paths bypass it). Full post-mortem (−$193 weekday churn, 23 round-trips all negative),
dust-position stop-spam fix, cancel-retry loop break, the 6-file checklist for adding an
isolated per-account websocket desk, check-imports-before-archiving procedure, and blank-
dashboard diagnosis are in `references/session-2026-08-27-crypto-churn-and-desk-isolation.md`.

For REVIEWING stop-loss / protection-code changes — test-discriminator proof (fail-before/pass-after,
watch for "passes against unfixed code"), stash-proving a failure is pre-existing, the
"could this exit a healthy position" check, shared-scope checks, the HARD_STOP_PCT
single-source-of-truth finding, and ledger realized_pnl backfill risks — see
`references/reviewing-protection-changes.md`.

## Stop-loss guardian — deferral depth bound (sign + timing traps)

`scripts/stop_loss_guardian.py` defers after-hours breach exits (`sweep()` :133-142).
When adding a depth bound to that deferral, three traps have burned time:

1. **`pct` is already a negative percent.** `pct = (last/entry - 1) * 100` is
   NEGATIVE for losses (-19.3 = 19.3% down). "Defer only while shallower than
   -18%" is `pct > CATASTROPHIC_EXIT_PCT` with a NEGATIVE constant. A sign flip
   (`pct < CONST`) defers the catastrophic and exits the shallow — the worst
   possible regression (sells a mildly-underwater position, holds the -41% one).
   A positive constant with `>` is never true → nothing ever defers.
2. **Env-override read at module import is dead.** A module-level
   `float(os.environ.get("FIB_X", -18.0))` reads BEFORE `main()` calls
   `load_repo_env()` (which only does `os.environ.setdefault`). A value in the
   repo `.env` is never seen. Read the env var lazily inside `sweep()`, after
   `load_repo_env()`.
3. **`MoomooAdapter.exit_now` places a LIMIT, not a market.** It prices a NORMAL
   limit `BREACH_EXIT_BAND` (2%) through current price, `session=ETH` when
   extended. On a thin after-hours book it can no-fill or partial-fill, and it
   returns only `{"id"}`/`{"error"}` — NO fill price. "Escape fires" ≠ "position
   liquidates"; an alert keyed to the fill price is not implementable from that
   return value. Use the decision-time `pct` as the proxy.

`HARD_STOP_PCT = 0.10` lives at `scripts/broker_adapters.py:42`, NOT
`strategy_core.py` — plans that cite `strategy_core.py:47` are stale (there is a
parallel `trading/shared/strategy_core.py` the guardian never imports).

See `references/stop-loss-guardian-review.md` for the full pair-review checklist.

## Alpaca Extended Hours 403

**Symptom**: `HTTP Error 403: Forbidden` on market orders outside 9:30AM-4PM ET
**Root cause**: Paper accounts only accept market orders during regular hours
**Fix**: Use limit orders with `type: "limit"` and `limit_price` during extended hours
**Fill window**: Premarket 4AM-9:30AM, After-hours 4PM-8PM, Overnight unfilled expires 9:30AM

## MSYS Git Clone Path Resolution

**Symptom**: `git clone` reports "done" but `ls` shows nothing. Directory invisible to MSYS.
**Root cause**: MSYS path translation fails silently for some Windows paths
**Fix**: Use Python subprocess with `r'C:\Users\...'` Windows-native paths to verify
**Verification**: `python -c "import os; print(os.path.exists(r'C:\...\dir'))"` — True confirms existence

## Alpaca Snapshots Return Stale Data

**Symptom**: Pre-market prices show yesterday's close
**Root cause**: Free tier snapshots return EOD data, not live quotes
**Fix**: Use TradingView scanner API for live pre-market data, not Alpaca snapshots
**Verification**: Compare snapshot timestamp with current time — if >1hr old, it's stale

## Fib Station Quotes Stale During Pre-Market

**Symptom**: `/api/hermes/quotes` on the Fib Station (port 5000) returns prices that don't match live pre-market data. E.g., on 2026-07-31 at 6:20 AM CT, AAPL showed $318.46 (-5.85%) when actual pre-market was $333.84 (-1.29%) — a $15.38 difference. SPY showed $742.59 (+1.79%) when actual pre-market was $735.19 (+0.79%).

**Root cause**: The Fib Station's quotes endpoint does NOT have Finnhub or Yahoo Finance routes deployed. The `/api/hermes/finnhub/quote` and `/api/hermes/yahoo/quote` routes return `{"error": "Not found"}`. The data source (likely Alpaca snapshots from yesterday's close) doesn't update during pre-market hours (4AM-9:30AM ET). The `windows_fib_station_server.py` wasn't wired with these external data sources.

**Fix**: Cross-reference with an external live source during pre-market:
1. Use `web_search` or `web_extract` against StockMarketWatch, Yahoo Finance, or TradingView
2. Compare the Fib Station quote against the web source
3. If they differ by more than 2%, the Fib Station data is stale — use the web source

**Verification workflow**:
```bash
# 1. Check Fib Station
curl -s http://127.0.0.1:5000/api/hermes/quotes?symbols=SPY
# 2. Web search for same symbol
# StockMarketWatch example: https://stockmarketwatch.com/stock/SPY/premarket
# 3. Compare. If Fib Station shows >2% different from web, it's stale.
```

**Pre-market hours**: 4AM-9:30AM ET every trading day. During this window, assume the quotes endpoint is stale until cross-referenced.

## Fib Station Session/CSRF Bypass for Copilot Routes (2026-07-31)

**Symptom**: `POST /api/copilot/execute` returns 403 "Local mutation session required" or "CSRF token required" when called from the dashboard frontend. Curl works fine with the same payload.

**Root cause**: The Fib Station server's `do_POST()` handler checks `_has_local_session()` and `_has_valid_csrf()` BEFORE routing to `/api/copilot/execute` or `/api/agent/chat`. The frontend's `this.api()` only sends the `X-Fib-CSRF` cookie, not the `X-Fib-Session` header. These chat routes don't need session/CSRF protection — they're stateless LLM calls.

**Fix**: Exempt the copilot and agent chat routes from both checks in `do_POST()`:

```python
if not self._has_local_session():
    if parsed.path in ("/api/copilot/execute", "/api/agent/chat"):
        pass  # Skip session check for chat routes
    else:
        self._send_json({"error": "Local mutation session required", ...}, 403)
        return
if not self._has_valid_csrf():
    if parsed.path in ("/api/copilot/execute", "/api/agent/chat"):
        pass  # Skip CSRF check for chat routes
    else:
        self._send_json({"error": "CSRF token required", ...}, 403)
        return
```

**Verification**: `curl -s "http://127.0.0.1:5000/api/copilot/execute" -X POST -H "Content-Type: application/json" -d '{"instruction":"ping","agentName":"test"}'` returns `{"status": "pong", "agent": "test"}` with no session token or CSRF header.

**Do NOT skip session/CSRF for other routes** — the ledger, execution, and settings routes must remain guarded. Only the copilot and agent chat routes are stateless enough to bypass.

**Reference**: `fib-station-dashboard` skill, "CopilotKit Integration Points" section.

Session dogfood on localhost:5000. Compact checklist: `references/fib-station-dogfood-and-desk-runtime-2026-07-31.md` (and `fib-station-dashboard/references/dogfood-findings-2026-07-31.md`).

**High-signal rules:**
1. **Stream truth** — `state=live` is not enough; check `degraded_reason` + `last_event_at`. Alpaca can be live + `symbol limit exceeded` + null last_event (dead feed). Cap symbols; drop warrants `*W`; honor blocklist.
2. **File ≠ public** — `alpaca-desk.html` / `a2ui-bridge.html` on disk returned 404 until added to Fib static allowlist (moomoo-desk was already public).
3. **Money GETs open / mutations guarded** — GET account/positions/trades 200 no auth; POST order 403 `local_session_required`. Gate GETs if ever bound off loopback.
4. **UI $0 vs API equity** — Overseer balance forced 0 is intentional; hermes-trading $0 when `/api/hermes/account` has equity is a hydrate/`Promise.all`/empty-catch bug.
5. **Tradier retired but still 401 in supervisor** — removes clean diagnostics until streams/agent dropped.
6. **Subagent ≠ durable trade desk** — `delegate_task` = short monitor/setup only; durable run = hermes-trading / moomoo / CF harness HTTP POST + crons; Fib Station = glass.

## Market Orders Fail After Hours

**Symptom**: 403 Forbidden on sell/buy orders at 5PM ET
**Root cause**: Alpaca paper accounts restrict market orders to regular hours
**Fix**: Switch to limit orders: `order_type="limit", limit_price=round(current_price*0.99, 2)`

## Scanner Returns $0 Price Stocks

**Symptom**: Top gainers show price $0.00 with huge % changes
**Root cause**: TradingView includes stocks with missing/incomplete data
**Fix**: Add filter `"left": "close", "operation": "greater", "right": 1.0` to scanner payload

## Cron Jobs Can't Find Scripts

**Symptom**: `Script not found: .../profiles/<name>/scripts/foo.py`
**Root cause**: Cron jobs look in profile's scripts dir, not main scripts dir
**Fix**: Copy scripts to `profiles/<name>/scripts/` or use `workdir` field in cron config

## Em-Dash in `execute_code` String Literals Crashes the Sandbox

**Symptom**: `SyntaxError: invalid character '—' (U+2014)` when `execute_code` runs a
script that contains an em-dash inside a docstring or f-string.
**Root cause**: The sandboxed Python parser in `execute_code` is stricter than CPython
on Windows. Em-dashes (U+2014) inside any string literal — even in a triple-quoted
docstring that is never executed — fail to parse. The file on disk is fine; this is
a sandbox-only issue. (Confirmed 2026-07-25: a `replace()` call inside `execute_code`
that included `— never moves the stop.` in a docstring failed the whole script
with this error, even though the file itself was well-formed Python.)
**Fix**:
1. Replace `—` with `-` inside any string literal that will be passed through
   `execute_code`. The file on disk can still have em-dashes.
2. Use `chr(0x2014)` if you need the actual character in a value at runtime:
   `f"scale {label} {chr(0x2014)} ..."`
3. If the file already has em-dashes, use `read_file` + `write_file` or the `patch`
   tool instead of `execute_code`'s `replace()`. Those tools write the file as-is
   to disk without round-tripping through the sandbox parser.
**Verification**: if `python -c "compile(open(f).read(), f, 'exec')"` succeeds on
disk but `execute_code` raises `SyntaxError: invalid character '—'`, the em-dash
in your string literal is the cause. Switch to `patch` or rewrite the literal
with `-` or `chr(0x2014)`.

## ALPACA_BASE and alpaca_headers() Missing from moomoo-ruthless-scalper.py (2026-08-04)

**Symptom**: `NameError: name 'ALPACA_BASE' is not defined` when `fetch_alpaca_clock()` runs in `moomoo-ruthless-scalper.py`. The Alpaca clock pre-flight (which gates whether the scalper should even attempt trades) crashes silently and the scalper logs `Clock pre-flight skipped: name 'ALPACA_BASE' is not defined`.

**Root cause**: `ALPACA_BASE` and `alpaca_headers()` are defined in `ruthless-momentum-scalper.py` (line 40 and 185) but NOT in `moomoo-ruthless-scalper.py`. The moomoo script uses both in `fetch_alpaca_clock()` (line 440-441) but never defines them. The function was copied from the Alpaca scalper without the supporting constants/functions.

**Fix**: Add both to `moomoo-ruthless-scalper.py` near the top constants block:
```python
SEC_FIRM = SecurityFirm.FUTUSECURITIES
ALPACA_BASE = "https://paper-api.alpaca.markets"  # ADD THIS

# ... later, before fetch_alpaca_clock():
def alpaca_headers(API_KEY, SECRET_KEY):
    return {
        "APCA-API-KEY-ID": API_KEY,
        "APCA-API-SECRET-KEY": SECRET_KEY,
        "Content-Type": "application/json",
    }
```

**Detection**: After ANY edit to moomoo-ruthless-scalper.py, verify:
```bash
python -c "compile(open('scripts/moomoo-ruthless-scalper.py').read(), 'moomoo-ruthless-scalper.py', 'exec')"
grep -n "ALPACA_BASE\|def alpaca_headers" scripts/moomoo-ruthless-scalper.py
```
Both `ALPACA_BASE = ...` and `def alpaca_headers` must appear. If either is missing, the Alpaca clock pre-flight crashes silently and the scalper trades without market-hours gating.

**Generalize**: When copying a function from one scalper to another, ALWAYS bring its dependencies (constants, helper functions) with it. The `fetch_alpaca_clock()` function depends on `ALPACA_BASE` and `alpaca_headers()` — copying just the function is a silent failure.

## Four-Copy Script Drift (root + Desktop refactor + profiles)

**Symptom**: Edits to `scripts/ruthless-momentum-scalper.py` (root) don't appear
in `Desktop/trading-system-overhaul-2026-07-23/scripts/ruthless-momentum-scalper.py`
or `profiles/hermes-trading/scripts/ruthless-momentum-scalper.py`. Three copies
drift silently.

**Root cause**: The Desktop refactor tree has its own copy of the scalper scripts.
These are NOT symlinks to the root copy. After any constant change (e.g., trail
from 10% to 8%), all copies must be patched together.

**Fix**: When patching constants, always patch ALL 4 locations:
1. `scripts/ruthless-momentum-scalper.py` (root — canonical)
2. `Desktop/trading-system-overhaul-2026-07-23/scripts/ruthless-momentum-scalper.py`
3. `scripts/moomoo-ruthless-scalper.py` (root)
4. `Desktop/trading-system-overhaul-2026-07-23/scripts/moomoo-ruthless-scalper.py`

**Detection**: `diff scripts/ruthless-momentum-scalper.py Desktop/.../scripts/ruthless-momentum-scalper.py`

## Dual-Path Script Drift (root `scripts/` vs `profiles/<name>/scripts/`)

**Symptom**: Two copies of the same file (`scripts/foo.py` and
`profiles/hermes-trading/scripts/foo.py`) diverge silently. A bug fix in one copy
doesn't reach the other.
**Root cause**: Hermes mirrors scripts into profile dirs but the two copies are
independent files, not symlinks. After any edit to one, the other stays stale.
**Real example (2026-07-25)**: the root `moomoo-ruthless-scalper.py` had
`price=0` in `cancel_order` (required by moomoo SDK even for cancel — value
ignored). The `profiles/hermes-trading/scripts/moomoo-ruthless-scalper.py` copy
did not. Result: `TypeError: ... missing 1 required positional argument: 'price'`
on every cancel attempt in the profile copy. The root copy worked.
**Fix**:
1. After editing one copy, `diff` against the other and apply the same change.
2. Better: replace the mirror with a `workdir` field in the cron job so the
   profile always calls the root copy.
3. Best: delete the profile copies entirely and have the cron job point at the
   root path with the profile's venv on `sys.path` if needed.
**Verification**: `diff scripts/foo.py profiles/<name>/scripts/foo.py` — if the
files differ, the mirror is out of sync. Always re-run the diff after any edit.

## Cron `enabled: false` Masking Active Failures

**Symptom**: A cron job is in `enabled: false` state but its `last_status` is
`error`. The user assumes the job isn't running so the error doesn't matter.
**Root cause**: `enabled: false` is a manual toggle, not a health indicator.
The job's `last_status` reflects its state the last time it ran — which may
have been weeks or months ago, when it was still enabled and failing.
**Real example (2026-07-25)**: the `moomoo-ruthless-scalper` cron was the
ONLY enabled default-profile cron job, and it was in `error` (the TrailType
crash). The other 10 jobs were all `enabled: false`, several with
`last_status: error`. A user-facing audit needs to surface both enabled-but-erroring
AND disabled-with-stale-error jobs.
**Fix**:
1. `cronjob list` and filter for `enabled == true AND last_status in {"error", None}` —
   those are the actively-broken jobs the user should know about.
2. Also filter for `enabled == false AND last_status == "error"` — those are jobs
   that were disabled after failing, which may or may not be intentional.
3. When in doubt, dry-run the script (`python <script> --dry-run` if supported,
   or just `python <script>` with a short timeout) to see what happens.

## Strategy-↔-Script Alignment Audit (one-pass, not piece-by-piece)

When the user asks "do the bots actually follow the strategy skill?", the failure
mode is to patch individual constants as they come up. Don't do that. Run the full
audit in one pass:

1. **Extract the canonical parameter table** from the source-of-truth skill
   (`germ-strategy` or whatever the user has named). Build a comparison table.
2. **Extract the constants** from every live script that should enforce those
   numbers. For Hermes: `scripts/*.py` AND `profiles/*/scripts/*.py` (both copies!)
   AND cron jobs with `script:` set.
3. **Diff** the two sets. Flag every disagreement. Flag every value the skill says
   is retired but the code still uses. Flag every script copy that drifted from
   its mirror.
4. **Run every live script once** to surface the runtime errors that don't show
   up in static analysis. A `SyntaxError` on import is a cron-time `error` status
   that no one sees until you look.
5. **Compile-check** every script (`compile(open(f).read(), f, 'exec')`) to catch
   indentation breakage from patches.
6. Then patch the inconsistencies in one batch and re-verify.

If you patch constants without doing steps 1-5 first, the next session will redo
the same audit. The user has had this happen repeatedly.

**Real example (2026-07-25)**: `germ-strategy` said 30% gap, ATR-based stops, 5x
volume gate. The live `ruthless-momentum-scalper.py` used 5% gap, 10% flat stop,
no volume gate. A third script (`wolf_scalper.py`) used yet another set: 15%
position size, 5 max positions, hardcoded API keys. Three scripts, three
parameter sets, none matching the canonical skill. The "Moomoo Level 2
confirmation" gate documented as "not optional" had no implementation
(`moomoo_level2.py` didn't exist). The "Mandatory decision logging" never
happened (`decision_log.jsonl` never written). Each individual gap looked
fixable; the pattern was that no audit had ever compared the skill's claims
against the live scripts' behavior.

**For the full audit report** including all defects found and the exact diffs
applied, see `references/strategy-script-alignment-audit-2026-07-25.md`.

## Silent TRAIL_STOP_PCT override by sibling assignment (2026-07-25)

**Symptom**: The live scalper's `state.json` has a stop value like `-5.82` for
an entry price of `$2.91` — clearly nonsense. Computed value should be
`2.91 × 0.9 = $2.62`, but the script writes `2.91 × (1 - 3.0) = -5.82`.

**Root cause**: `TRAIL_STOP_PCT` defined twice in the same module:
```python
TRAIL_STOP_PCT = 0.10      # 10% trailing stop (never changes)  ← intended
HARD_PROFIT_TARGET = 0.30
TRAIL_STOP_PCT = 3.0       # 3% trailing stop (regular hours, native Alpaca)  ← wins
RATCHET_1 = 0.08
```
Python last assignment wins. The intended 10% never takes effect. The user
sees the right comment ("never changes") but the live behavior is the second
value (3.0). The audit caught this because static grep showed TWO assignments
and zero commented lines.

**Detection (one regex)**:
```python
import re
from pathlib import Path
src = Path(r"C:\Users\germi\AppData\Local\hermes\scripts\ruthless-momentum-scalper.py").read_text()
assigns = re.findall(r'^\s*#?\s*TRAIL_STOP_PCT\s*=\s*([^\n#]+)', src, re.MULTILINE)
active = [a for a in assigns if not a.strip().startswith("#")]
assert len(active) == 1, f"TRAIL_STOP_PCT has {len(active)} active assignments (expected 1)"
```

**Fix**: Delete the second assignment. Keep only the canonical one. After fix,
re-verify with the regex above and a `compile()` syntax check.

**Real example (2026-07-25)**: `ruthless-momentum-scalper.py` had L56
`TRAIL_STOP_PCT = 0.10` and L59 `TRAIL_STOP_PCT = 3.0`. The state.json
`ruthless_scalper_state.json` confirmed the bug: VIVK entry=$2.91, stop=-$5.82.
Two open positions (`VIVK`, `JEM`) had to be patched in state.json with
`round(entry × 0.9, 2)` after the script was fixed.

**Generalize**: any module-level constant the strategy depends on
(`STOP_PCT`, `MAX_POSITION_PCT`, `RATCHET_X`, `HARD_PROFIT_TARGET`,
`MAX_DAILY_LOSS_PCT`, `LOSS_STREAK_LIMIT`) must have **exactly one active
assignment**. Multiple assignments = silent override. The "intended" version
above the override is a comment that doesn't run.

## Commented-out module-level constant → NameError at first use (2026-07-25)

**Symptom**: `moomoo-ruthless-scalper.py` cron runs every 3 minutes and
`last_status: error`. The error is `NameError: name 'TRAIL_STOP_PCT' is not
defined` on the first position close or ratchet compute.

**Root cause**: The canonical assignment was commented out "for later reactivation":
```python
STOP_PCT = 0.10
# TRAIL_STOP_PCT = 0.10      # 10% trailing stop (never changes)  ← commented
HARD_PROFIT_TARGET = 0.30
RATCHET_1 = 0.08
```
The script references `TRAIL_STOP_PCT` at L353, L366, L385, L424 (TrailType
config, stop-price calc, ratchet scaling). All four lines crash with `NameError`
on first execution. The Moomoo broker has open positions, so the bot
crashes every cron tick trying to manage them.

**This is worse than the silent-override bug above**: the override bug produces
wrong numbers; this one throws an exception that no human sees unless they
look at the cron error log. The bot is silently broken.

**Detection**:
```python
import re
from pathlib import Path
src = Path(r"C:\Users\germi\AppData\Local\hermes\scripts\moomoo-ruthless-scalper.py").read_text()
# Find all references
refs = re.findall(r'\bTRAIL_STOP_PCT\b', src)
# Find all assignments
assigns = re.findall(r'^\s*#?\s*TRAIL_STOP_PCT\s*=\s*([^\n#]+)', src, re.MULTILINE)
uncommented = [a for a in assigns if not a.strip().startswith("#")]
print(f"refs: {len(refs)}, uncommented assignments: {len(uncommented)}")
assert len(uncommented) >= 1, "TRAIL_STOP_PCT has no live assignment"
```

**Fix**: Uncomment the line. Or add a fresh canonical assignment at the top of
the constants block. Verify the script now imports without `NameError` by
exec'ing the pre-`if __name__` portion with `__file__` set and reading the
namespace.

**Why this survives multiple audits**: the regex grep pattern `grep -n
TRAIL_STOP_PCT` shows the references AND the commented line. The auditor
sees "oh, it's defined" and moves on. The fix is to count UNCOMMENTED
assignments, not raw occurrences.

## State JSON drift after parameter change (2026-07-25)

**Symptom**: The script is fixed, but the persisted state in
`ruthless_scalper_state.json` still has wrong stop values (because the bot
wrote them under the old buggy constant). The first cron run after the fix
will re-pickup the wrong values from state.json and overwrite the correct ones.

**Root cause**: Scalpers persist `state["positions"][symbol]["stop"]` and
`["trailing_stop_price"]` to JSON. When the constant changes, existing JSON
rows are stale. State.json needs to be re-emitted from the new formula.

**Fix**: After patching the script, patch the state JSON too:
```python
import json
import shutil
from pathlib import Path
state_path = Path(r"C:\Users\germi\AppData\Local\hermes\scripts\ruthless_scalper_state.json")
backup = state_path.with_suffix(".bak-2026-07-25-fix-stop")
shutil.copy2(state_path, backup)
state = json.loads(state_path.read_text())
for sym, pos in state["positions"].items():
    entry = pos.get("entry_price")
    if entry is not None:
        correct = round(entry * 0.9, 2)
        pos["stop"] = correct
        pos["trailing_stop_price"] = correct
state_path.write_text(json.dumps(state, indent=2))
```
Backup with a date-suffixed `.bak` so a future session can compare if the
formulae diverge again.

**Real example (2026-07-25)**: VIVK entry=$2.91 stop=-$5.82 → fixed to
$2.62. JEM entry=$6.35 stop=-$5.71 → fixed to $5.71. The backup file
`ruthless_scalper_state.json.bak-2026-07-25-fix-stop` preserves the original
for diff.

## Two fib-tree source directories (OneDrive + Desktop, 2026-07-25)

**Symptom**: The user says "main deploy code is at `C:\Users\germi\Desktop\…`"
and points to a sibling tree. The agent edits one tree, restarts the service,
and the changes don't appear — because the running service was started from
the OTHER tree.

**Root cause**: There are TWO copies of the fib-station code on this machine:
- `C:\Users\germi\OneDrive\Desktop\fib-station-main\` — full, working
  (`hermes-bridge.py`, full `bridge/`, `image-slot.js`, `index.html`, `node_modules`,
  `package.json`, `dist/`, launcher scripts). The running service was started from here.
- `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\` — git-init'd
  slim refactor. `bridge/` only has `__pycache__/` + empty `streams/`. No
  `hermes-bridge.py`. No launcher scripts. `windows_fib_station_server.py`
  is the same MD5 (`0d7c834d…`) in both trees. `index.html` is the same MD5
  (`5eef4a20…`). `moomoo-desk.html` DIFFERS: OneDrive `a56b8106…` (10676 bytes)
  vs Desktop `e744dd5…` (10896 bytes — newer).

**Why this matters**: edits to one tree don't propagate to the other running
tree. The user thinks "the canonical refactor is in Desktop" but the service
is still reading from OneDrive. Agent restarts the server with the wrong
file tree, the service crashes (missing `hermes-bridge.py`), and the user's
working dashboard goes down.

**Detection before any edit**:
```bash
# Find which tree the running service was launched from
powershell -Command "Get-CimInstance Win32_Process -Filter 'Name=\"pythonw.exe\"' | Where-Object { \$_.CommandLine -match 'fib' } | Select-Object ProcessId, CommandLine | Format-Table -AutoSize -Wrap"
# Look at the server.py path in the CommandLine — that's the running tree.
```

Three trees to look for on this machine:
1. `C:\Users\germi\OneDrive\Desktop\fib-station-main\` — **running, working**
2. `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\` — refactor-in-progress, NOT standalone runnable
3. `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\fib-station-main\` — subdir within the slim tree, also incomplete

**Real example (2026-07-25)**: User said "main deploy code is at
`C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23`". I copied 30
`.py` files from OneDrive's `bridge/` into the slim tree's `bridge/`
trying to make it runnable. It still crashed because the slim tree has no
`hermes-bridge.py` at `PROJECT_ROOT`. I had to revert the copy and restart
the server from OneDrive. **The user had to interrupt me to confirm the
running tree was OneDrive**, not the slim Desktop one.

**Rule**: Before any "let me fix the fib code" task, run the
`Get-CimInstance` command above and verify which tree has the server
process. Edit THAT tree. If the user points at a different tree saying
"this is canonical", confirm before editing whether that tree is the
running one or a refactor snapshot. The blast radius of guessing wrong is
a full service outage.

**Cross-tree diff helper** (catches silent drift between the two trees):
```bash
# md5 every .py/.html/.js in both trees, diff
md5sum /c/Users/germi/OneDrive/Desktop/fib-station-main/*.py /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23/*.py | sort
md5sum /c/Users/germi/OneDrive/Desktop/fib-station-main/bridge/*.py /c/Users/germi/Desktop/trading-system-overhaul-2026-07-23/bridge/*.py | sort
```
Files that differ or are present in only one tree are drift candidates.

## BIYA Unprotected Position

**Symptom**: Position down 30%+ with no stop loss, no open orders
**Root cause**: Position was entered without bracket order or stop
**Fix**: Always place stop loss immediately after entry. Use bracket orders: `order_class: "bracket"` with `take_profit` and `stop_loss`

## Windows uv-Venv Dual Python Processes

**Symptom**: 4+ python.exe processes running identical `-m hermes_cli.main serve` commands
**Root cause**: Hermes venv was created by `uv` — venv Python delegates to uv's managed Python at `%APPDATA%/uv/python/.../`. Desktop app's pool manager resolves via two paths (venv and system PATH), spawning duplicates.
**Fix**: Accept as cosmetic — same binary, no trading impact. See `references/windows-uv-venv-dual-python.md`.

## Desktop Attachments ≠ Deployed Modules

**Symptom**: User asks "does X set auto stop-loss?" and agent finds the file but it's not actually wired into any running script.
**Root cause**: Files shared as desktop attachments (`.hermes/desktop-attachments/`) are just files the user placed there — they are NOT automatically deployed into `scripts/` or imported by any active trading code. The agent must check both existence AND import/reference by active scripts.
**Fix**: Before answering "yes, X handles stops", verify the module is (a) present in `scripts/` AND (b) imported by at least one active cron script. Use `grep -rl "module_name" ~/AppData/Local/hermes/scripts/*.py` to confirm wiring. Standalone modules like `auto_stop_loss.py` and `position_ratchet.py` may exist as well-written but completely unwired code.
**Verification**: `grep -rl "StopLossEnforcer\\|RatchetLedger" ~/AppData/Local/hermes/scripts/*.py` — if empty, the module is not deployed.

## User Terminology May Reference Non-Existent Infrastructure

**Symptom**: User asks about "the quantum nexus" or similar named system that doesn't exist anywhere in the codebase.
**Root cause**: User may be using informal/internal names for proposed but unbuilt systems, or referencing concepts from a different context (e.g., a trading concept they want implemented, not one that already exists).
**Fix**: Search broadly (`find`, `grep -r`) before assuming the infrastructure exists. If not found, tell the user directly: "There is no [X] in the codebase." Then audit what DOES exist that's closest to what they're asking about (e.g., for stop-loss + ratchet, show the active scalper scripts that already handle it inline).

## No Market Orders — Paper Account (2026-07-23)

**ALL orders must be limit orders or native trailing_stop.** Market orders are not allowed on the paper account. User explicitly corrected: "limit orders because market is not allowed."

- Extended hours: only `type: "limit"` with `extended_hours: true`
- Regular hours: `type: "trailing_stop"` with `trail_percent` for protective exits
- Scale-outs: `type: "limit"` at ratchet prices
- Market orders fill at terrible prices in thin liquidity or are rejected entirely in extended hours

## No Short Positions in Momentum Scalping (2026-07-23)

**Momentum scalping is long-only.** No shorts, no sell-to-open. User corrected: "momentum scalping does not do shorts."

- Short positions consume ~50% of short value as margin
- A single $83K short (CRNX) consumed ALL buying power on a $78K equity account
- If shorts appear, close immediately with limit covers

## No Overnight Holds (2026-07-23)

**All positions close by 3:50 PM ET.** User corrected: "we never hold overnight." EOD flatten is mandatory.

## No After-Hours Trading (2026-07-30)

**Trading hours: premarket (4 AM ET) → regular session (9:30 AM) → market close (4 PM ET). No extended-hours trading.**

User corrected: "no more after hours... just premarket and regular."

**Impact on cron schedules**: All trading crons must stop at 4 PM CT = 4 PM ET equivalent:
- `ruthless-momentum-scalper`: `*/2 3-14 * * 1-5` (stops at 2:59 PM CT = 3:59 PM ET)
- `moomoo-ruthless-scalper`: `*/3 5-14 * * 1-5` (stops at 2:59 PM CT = 3:59 PM ET)
- `germ-forward-test`: `*/5 4-14 * * 1-5`
- `position-alert-cycle`: `*/1 3-14 * * 1-5`

**Impact on session logic**: Change the extended-hours window from `MARKET_CLOSE_ET + 240` (8 PM) to `MARKET_CLOSE_ET` (4 PM):
```python
is_extended = not is_regular and PREMARKET_START_ET <= et_minutes < MARKET_CLOSE_ET
```

## CF Workers AI Free Tier — 10ms CPU Limit (2026-07-31)

**Symptom**: HTTP POST to CF Worker `/telemetry` times out with `The read operation timed out` after 10s. The worker health endpoint returns OK but the AI reasoning never completes.

**Root cause**: CF Workers free tier allocates 10ms CPU time per request. The `@cf/zai-org/glm-4.7-flash` model (or any Workers AI model) cannot complete AI reasoning within this budget. The worker HTTP handler returns fast, but the actual AI inference queued via `env.AI.run()` exceeds the CPU limit.

**Fix**: Move all AI reasoning to the Python bridge client, which calls OpenRouter or inference.sh directly. The CF Worker becomes an optional relay.

**Verification**: `curl /api/hermes/alpaca-harness/status` shows `"state": "connected"` and `"model": "deepseek/deepseek-v4-flash"` with no errors.

## Python urllib User-Agent Blocked by Cloudflare (2026-07-31)

**Symptom**: HTTP POST to Cloudflare worker returns 403 Forbidden. Curl works fine with same URL and token.

**Root cause**: Cloudflare bot detection rejects default Python urllib User-Agent.

**Fix**: Set `"User-Agent": "Hermes-FibStation/1.0"` on all urllib requests to Cloudflare endpoints.

## Harness Agent Manifest Injection (2026-07-31)

**Symptom**: CF harness agents don't appear in `/api/hermes/agents` even though running.

**Fix**: Three steps: (1) module-level globals, (2) manifest injection in `_agent_manifest_payload()`, (3) status endpoints in `_route_hermes()`.

## Looping Diagnostic Cycle (2026-07-31)

**Fix**: Do not repeat the same diagnostic cycle more than twice. After two failed attempts, summarize and propose a fix.

## Stops Not Firing After List→Dict Fix (2026-08-03)

**Symptom**: Positions bleed to -28%/-44% with the 10% hard stop never firing,
even AFTER the `get_positions` list→dict normalization is applied.

**Root cause — three stacked bugs** (full detail + code in
`references/stops-not-firing-broker-adoption-2026-08-03.md`):
1. **Monitor loop only iterates `state["positions"]`** — a broker-held position
   that never entered state (desync, crash, fresh state file) is never checked,
   so no stop is armed. **Fix**: after the fill-adopt reconcile, add a block that
   ADOPTS any broker-held position missing from state (compute `compute_levels(broker_entry)`,
   arm its stop, log `adopted untracked broker position ... [stop armed $X]`).
2. **Hard stop used a LIMIT sell at the stop price** — on a gap-down the market is
   BELOW the stop, so that limit sell never fills. **Fix**: **market sell during
   regular hours** (user-confirmed), limit-sell only as an extended-hours fallback.
   Add a `place_market_sell()` (type `"market"`) if absent.
3. **`pos_info.get("stop")` returns a float, code indexed it as a dict** →
   `TypeError: 'float' object is not subscriptable`. **Fix**: read the price
   directly, `compute_levels` only in the not-set branch.

**Detection**: decision log shows `reconcile ... adopted untracked broker position`
entries, then `stop ... hard stop market ...% @ $...` once price crosses. If
positions sit past the stop with no `stop` action logged, check the loader is a
dict and the adopt-block exists.

## Alpaca `qty` is a STRING — raw `> 0` compare crashes reconcile, kills stop arming (2026-08-04)

**Symptom**: A held position (e.g. ENSC 1658 sh @ $0.4299) bleeds past 10% with
NO protective stop at the broker. Every cron cycle logs nothing useful and the
script exits with a traceback. User: "no stop losses are working."

**Root cause**: `/v2/positions` returns `qty` as a **string** (`"1658"`), not an
int. A raw comparison in the reconcile loop throws on every cycle:
```python
if sym in alpaca_positions and alpaca_positions[sym]["qty"] > 0:
# TypeError: '>' not supported between instances of 'str' and 'int'
```
The exception fires in the reconcile **before** `_ensure_protective_stop()`, so
stop arming never runs → 0 protective stops, silently. The position is "held +
confirmed" per the broker but invisible to the arming loop.

**Fix — coerce qty to float on EVERY comparison** (all copies — root,
`-acct2.py`, Desktop refactor):
```python
if sym in alpaca_positions and float(alpaca_positions[sym].get("qty") or 0) > 0:
```
Already-`float()`-wrapped lines are fine — it's the bare `.get("qty")` /
`["qty"] > 0` form that bites. Greps show some wrapped and some not — easy to miss.

**Second blocker — stale open order holds qty → 403**: a stuck MARKET SELL in
`new` status holds `qty_available` to `qty − held_for_orders`, so every
full-position protective sell is rejected `403 insufficient qty available`.
Cancel the stale order (`DELETE /v2/orders/{id}`), verify `qty_available == qty`,
then re-run to arm.

**Audit rule before claiming "stops armed"**: (1) `GET /v2/positions` →
`qty_available == qty`; (2) `GET /v2/orders?status=open` → a `trailing_stop` (RTH)
or `limit` at stop level + `extended_hours: true` (pre/after) exists for the symbol.

Full diagnosis + live error transcripts: `references/alpaca-qty-string-and-stale-order-blocks-stops-2026-08-04.md`

## "Stop" Order That Is Actually a Limit Sell ABOVE Market = Zero Protection (2026-08-05)

**Symptom**: A position shows an "open order" so the audit thinks it's protected,
but the order is a **limit SELL priced ABOVE the current market** — it can only
fill if price RISES to the limit. It never triggers on a drop. Example: ADGM
900sh @ $0.6667, current $0.6550, open order = `limit sell @ $0.72` (left over
from when state thought entry was $0.80). The $0.72 limit is upside-only; it is
NOT a protective stop.

**Root cause**: A stale state/entry-price desync produced a limit at a level
that nobody re-derived from the actual broker fill. The order looks like a stop
in a cursory `GET /v2/orders?status=open` listing, but the order TYPE is
`limit`, not `stop`/`stop_limit`/`trailing_stop`.

**Audit rule — never count a bare `limit` sell as protection**: when checking
"stops armed", only accept:
- RTH: `trailing_stop` (trail_percent set), or
- Extended hours: `stop_limit` with `stop_price` at/below entry, or
- An explicit hard-stop `limit sell` priced **below** current market (the
  extended-hours substitution) — NOT above.
A limit sell above market is a take-profit artifact, not protection.

## Adopt-Untracked Broker Positions Must Exist in EVERY Scalper — acct1 Lacked It (2026-08-05)

**Symptom**: QNME 9,600sh @ $0.6064 bled to $0.5294 (**-12.7%**, past the 10%
hard stop) with **NO stop order at the broker**. Acct1 state file
(`ruthless_scalper_state.json`) had `positions: {}` — empty — while the broker
held ADGM + QNME. The monitor loop only iterates `state["positions"]`, so the
untracked QNME was never checked, never adopted, never stopped.

**Root cause — the adopt-untracked block is NOT in every scalper**: `acct2`
(`ruthless-momentum-scalper-acct2.py`) has the full reconcile:
```python
for sym, alp in alpaca_positions.items():
    if sym in state["positions"]: continue
    levels = compute_levels(broker_entry)
    state["positions"][sym] = adopted   # + _ensure_protective_stop(...)
```
But **acct1** (`ruthless-momentum-scalper.py`) has only the fill-adopt loop and
NO broker-held-position adoption. Positions entered after-hours (8 limit buys
of QNME 00:02-02:12 UTC) never entered state → never got a stop.

**Audit rule before trusting any scalper**: grep for the adoption block in
EVERY live scalper copy:
```bash
grep -n "adopted untracked\|adopt.*broker\|for sym, alp in alpaca_positions" scripts/*.py
```
If a scalper lacks it, broker-held positions outside state run unprotected.
Also verify the state file is non-empty when the broker has positions:
`jq '.positions | keys[]' <state.json` vs `GET /v2/positions` symbols.

## Stale Entry Orders Accumulate When Fills Never Confirm — Cancel-Before-Replace (2026-08-05)

**Symptom**: Acct2 had **10 open buy-limit orders** (3× BJDX 5,724sh, 3× CISS
64,603sh, 2× ONFO 71,470sh + more) — duplicates piling up. State tracked the
symbols with `entry_confirmed: false` (never filled), and each cron cycle the
scalper placed ANOTHER buy limit without canceling the previous unfilled one.

**Root cause**: entries are placed on rank, but the "did it fill?" path never
cancels the stale order before re-entering. Result: notional exposure grows
with every cycle even though no fills occur; a later surprise fill can stack
3x intended size.

**Fix pattern**: before placing a new entry for a symbol that already has an
unfilled `buy limit` open, cancel the existing one first (or reuse its id).
After a fill, confirm via `/v2/positions` qty and cancel any remaining buys.
Audit: `GET /v2/orders?status=open` and flag any symbol with >1 open buy.

## Market Clock Gate — Every Script Must Start With It (2026-08-03)

**Rule**: Every trading script/cron MUST call `log_market_status(scan_id)` at the start of every cycle. This logs ET time, market open/close, tradeable status, and EOD flag to `decision_log.jsonl`. Never trade blind.

**Implementation** (add to `decision_log.py`):
```python
def log_market_status(scan_id):
    """Log current market status at the start of every cycle."""
    now = datetime.now(ET)
    clock = get_market_clock()
    status = {
        "is_open": clock.get("is_open", False) if clock else None,
        "next_open": clock.get("next_open") if clock else None,
        "et_time": now.strftime("%H:%M:%S"),
        "et_date": now.strftime("%Y-%m-%d"),
        "weekday": now.strftime("%A"),
        "tradeable": is_tradeable(),
        "eod": is_eod(),
    }
    log_decision(scan_id, "_system", "market_status",
                 f"{status['et_time']} ET {status['weekday']} | "
                 f"open={status['is_open']} tradeable={status['tradeable']} eod={status['eod']}",
                 status)
    return status
```

**In each script's main cycle**:
```python
from decision_log import log_market_status
log_market_status(SCAN_ID)
```

**Why**: Without this, scripts log "enter" decisions during market-closed hours, creating phantom trades that poison pattern learning. The market status entry also provides an auditable timestamp for every cycle.

## Ledger Staleness Across Account Switches (2026-08-03)

**Symptom**: `/api/hermes/stats` shows massive negative P&L (e.g., -$245K) despite current account having $10K equity. Dashboard KPIs disagree with API values.

**Root cause**: `ledger.sqlite3` aggregates ALL historical trades across account switches. When the user switched from live to paper accounts, the old trade data remained in the ledger. The stats endpoint computes from this stale data.

**Fix**: Either reset the ledger database or add a date/account filter to the stats endpoint. This is a deeper architectural fix — the ledger needs a migration or a `since` parameter.

**Detection**:
```python
import json, urllib.request
stats = json.loads(urllib.request.urlopen("http://127.0.0.1:5000/api/hermes/stats").read())
acct = json.loads(urllib.request.urlopen("http://127.0.0.1:5000/api/hermes/account").read())
if abs(float(stats.get("total_pnl", 0))) > float(acct.get("equity", 0)) * 2:
    print("WARNING: Ledger P&L exceeds 2x current equity — stale data")
```

## Stale .env API Keys Across Multiple Files (2026-08-03)

**Symptom**: `crypto-ruthless-scalper.py` gets `401 Authorization Required` from Alpaca API. Script reads from `profiles/hermes-trading/.env` which has old key (PK7I), but the active key is PK6S4 in the project root `.env`.

**Root cause**: When switching Alpaca accounts, the project root `.env` was updated but `profiles/hermes-trading/.env` was not. The crypto scalper's `load_alpaca_creds()` reads from the profile `.env`, not the root. Two .env files, two different key sets.

**Fix**: Updated `profiles/hermes-trading/.env` with the current PK6S4 key. Both files now match.

**Detection**:
```bash
# Compare Alpaca keys across all .env files
grep "ALPACA_API_KEY" ~/AppData/Local/hermes/.env ~/AppData/Local/hermes/profiles/hermes-trading/.env ~/Desktop/trading-system-overhaul-2026-07-23/.env 2>/dev/null
# All should show the same key
```

**Generalize**: When changing API keys, update ALL .env files:
1. `C:\Users\germi\Desktop\trading-system-overhaul-2026-07-23\.env` (project root)
2. `C:\Users\germi\AppData\Local\hermes\profiles\hermes-trading\.env` (profile)
3. Any script that hardcodes or reads from a specific path
Then verify: `curl -s https://paper-api.alpaca.markets/v2/account -H "APCA-API-KEY-ID: <key>" | head -1`

## Content-Length Mandatory on HTTP/1.0 Keep-Alive (2026-08-03)

**Symptom**: `curl -s http://127.0.0.1:5000/` returns 200 and all bytes, but hangs for 10+ seconds before completing. Browser shows perpetual loading spinner or blank page. Server logs show requests completing successfully.

**Root cause**: `_send_file()` and `_send_json()` in `windows_fib_station_server.py` did NOT send `Content-Length` headers. The server uses HTTP/1.0 (Python's `BaseHTTPRequestHandler` default) with `Connection: keep-alive` (added in the connection-exhaustion fix). Without `Content-Length`, the browser cannot tell when the response body ends — it waits forever since the connection stays open.

**Fix**: Compute `len(body)` before writing and send `Content-Length` header:
```python
def _send_file(self, path, status=200):
    body = path.read_bytes()
    self.send_response(status)
    self.send_header("Content-Type", MIME_TYPES.get(path.suffix.lower(), "application/octet-stream"))
    self.send_header("Content-Length", str(len(body)))
    # ... cookies, CORS, end_headers, write body

def _send_json(self, data, status=200, headers=None):
    body = _json_safe(data)
    self.send_response(status)
    self.send_header("Content-Type", "application/json; charset=utf-8")
    self.send_header("Content-Length", str(len(body)))
    # ... headers, CORS, end_headers, write body
```

**Verification**: `curl -v --max-time 3 http://127.0.0.1:5000/ 2>&1 | grep Content-Length` — must show the actual byte count, not hang.

## Immediate Stop Placement — ruthless-momentum-scalper Fix (2026-07-30, FIXED 2026-08-03)

**Symptom**: Positions gap past the stop price between entry and the next cron cycle. The stop is never triggered because it was placed 2 minutes late.

**Root cause**: The scalper's entry code creates a position with `protective_kind: None`, then waits for the next cron cycle to evaluate `have_kind != want_kind` and place the protective order. If the stock drops in those 2 minutes, the stop is already underwater.

**Before (broken)**:
```
Cycle N:  BUY order placed → position created (protective_kind=None)
          ↓ 2-MINUTE GAP — ZERO PROTECTION ↓
Cycle N+1: Protective order loop runs → places stop
```

**Fix (applied 2026-08-03 to ruthless-momentum-scalper.py)**: Place a trailing stop immediately after entry, in the same cycle:
```python
# After state["positions"][sym] = pos_info
if is_regular:
    try:
        trail_res = place_trailing_stop(
            sym, int(abs(qty)), abs(TRAIL_PCT),
            ALPACA_API_KEY, ALPACA_SECRET_KEY,
        )
        if trail_res and "error" not in trail_res:
            pos_info["protective_kind"] = "trailing_stop"
            pos_info["protective_stop_price"] = pos_info["stop"]
            remember_order(pos_info, trail_res)
            actions.append(f"PROTECTIVE STOP placed for {sym}")
    except Exception as e:
        log.warning("Failed to place protective stop for %s: %s", sym, e)
```
If the buy hasn't filled yet, Alpaca rejects the sell (can't sell what you don't have), and the next cycle handles it as before.

**Verification**: Check `decision_log.jsonl` for immediate PROTECTIVE STOP entries after BUY entries.

**Generalize**: Every entry point in every scalper script must place a protective stop at the broker in the same cycle as the buy order. Never rely on "next cycle will do it."

## 3:30 PM ET Entry Cutoff (2026-07-30)

**Symptom**: Bot enters positions at 3:55 PM ET, minutes before market close. Position can't be managed before EOD flatten.

**Fix**: Hard cutoff at 3:30 PM ET for new entries:
```python
et_now = datetime.now(timezone(timedelta(hours=-4)))
if et_now.hour == 15 and et_now.minute >= 30:
    actions.append("ENTRY CUTOFF: 3:30 PM ET reached, no new entries")
    break
```

## Scanner Cross-Verification with Web Search (2026-07-30)

**Symptom**: Scanner shows top gainers, but some symbols are missing or data is stale. User asks "verify every scan results with a websearch."

**Fix**: Cross-verify TradingView scanner results against at least one independent source:
1. **Alpha Vantage API** (free, no auth needed for basic): `https://www.alphavantage.co/query?function=TOP_GAINERS_LOSERS&apikey=KEY`
2. **Web search** for "top pre-market gainers today" on FILTRIX, StockAnalysis, or TipRanks
3. **Moomoo pre-market rank endpoint** (if available): `https://moomoo-agent.gjl305.workers.dev/api/pre-market-rank?token=hermes-harness-2026`

Compare symbol, gap %, and volume. Discrepancies indicate stale data or a disconnected scanner.

## Scanner Logging (2026-07-30)

**Symptom**: Post-mortem analysis is impossible because scanner results are never saved. User asks "what was the scanner showing when we entered?"

**Fix**: Log every scan cycle to `scripts/logs/scanner_log.jsonl` with top-10 symbols, gap %, and rel_volume. Wire it at the point where `scan_top_gainers()` returns:
```python
# Log scanner results for post-mortem analysis
try:
    scan_data = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "top10": [{"symbol": g["symbol"], "gap_pct": g["change_pct"], "rel_vol": g["rel_volume"]} for g in gainers[:10]],
    }
    with open(SCRIPTS_DIR / "logs" / "scanner_log.jsonl", "a") as f:
        f.write(json.dumps(scan_data) + "\n")
except Exception as e:
    pass
```

## Post-Exit Tracking (2026-07-30)

**Symptom**: User asks "did we get out too soon? too late? what happened after exit?" No data captured.

**Fix**: Log every exit to `exit_tracking.jsonl` with symbol, exit_price, exit_reason, entry_price, and timestamp:
```python
track_data = {
    "ts": datetime.now(timezone.utc).isoformat(),
    "symbol": symbol,
    "exit_price": exit_price,
    "exit_reason": exit_reason,
    "entry_price": entry_price,
    "exit_time": str(exit_time),
}
```
This enables post-hoc analysis of exit quality.

## Scanner Cross-Verification with Alpha Vantage (2026-07-30)

**Symptom**: Scanner shows top gainers, but some symbols are missing or data is stale. User asks "verify every scan results with a websearch."

**Fix**: Cross-verify TradingView scanner results against Alpha Vantage's independent TOP_GAINERS_LOSERS endpoint. Via Fib Station:
```
GET /api/hermes/alphavantage/verify
```
Returns a symbol-by-symbol comparison with match/warn status.

**Reference**: `hermes-bridge.py` has `alphavantage_query()` function.
**Env var**: `ALPHA_VANTAGE_API_KEY=4AAM08UA32BRWL8H`

## Missing Script Files in Cron (2026-07-30)

**Symptom**: Cron job shows `last_status: error` — "Script not found" or broken import chain.

**Root cause**: Scripts referenced by cron jobs don't exist in `~/AppData/Local/hermes/scripts/`.

**Fix**: For each missing script, create it with the correct imports and API calls. Also copy `strategy_core.py` if any scalper imports it.

**Verification**: `python -c "compile(open(path).read(), path, 'exec')"` for each script.

## TradingView /america/scan is STALE Pre-Market — Use Moomoo Native Rank API (2026-08-03)

**Symptom**: During pre-market (4AM-9:30AM ET) the TradingView scanner reports
Friday's closes, not today's live pre-market moves. Verified 2026-08-03: TV showed
FCUV #1 at +517% and didn't even return HYFM; Webull live pre-market showed HYFM
#1 at +529% (FCUV was only +32%). A cron trader scanning TV pre-market trades the
wrong top-5 entirely.

**Rule**: TradingView is fine for REGULAR hours (9:30AM-4PM ET). For PRE-MARKET and
after-hours use Moomoo OpenD's native rank API which has real pre/after-hours fields.

**Correct live pre-market source (Moomoo native rank):**
```python
from moomoo import OpenQuoteContext, RET_OK, RankSortDir
ctx = OpenQuoteContext(host="127.0.0.1", port=11111)
ret, (all_count, df) = ctx.get_us_pre_market_rank(sort_dir=RankSortDir.DESCENDING, count=200)
# df columns: security, name, pre_market_price, pre_market_change_ratio,
#   pre_market_change_amount, pre_market_turnover, pre_market_volume,
#   close_price, change_ratio, change_amount
```
- `pre_market_change_ratio` is a FRACTION (5.0 = 500%) — ×100 when abs ≤ 1.0.
- Returns up to 200; filter by min price / min volume afterward.
- Siblings: `get_us_after_hours_rank`, `get_us_overnight_rank`.
- Use `RankSortDir.DESCENDING` (NOT `.DESC` — does not exist).

**Moomoo quote-adapter gotchas (hit this session):**
- Must `ctx.subscribe(code_list=[...], subtype_list=[SubType.QUOTE])` BEFORE any
  `get_stock_quote`, or you get "please subscribe to Basic data first".
- Param is `subtype_list`, NOT `sub_type_list`.
- Pre/after-hours: pass `extended_time=True` to subscribe.
- `get_stock_quote` batch call fails if ANY symbol in the batch is OTC — quote
  individually and skip failures, or just use `get_us_pre_market_rank`.
- Full-universe scan via `get_stock_basicinfo(market=Market.US, stock_type=SecurityType.STOCK)`
  (~13k rows) is NOT viable — Moomoo caps subscriptions. Use the rank API instead.

**Wiring into a live scalper (the `scan_top_gainers()` phase-routing pattern):**
Route the scanner by market phase so the same script is always correct:
```python
from datetime import datetime
from zoneinfo import ZoneInfo
now_et = datetime.now(ZoneInfo("America/New_York"))
et_min = now_et.hour * 60 + now_et.minute
if 4*60 <= et_min < 9*60+30:                       # pre-market → Moomoo
    from premarket_moomoo import scan_premarket_moomoo
    gainers = scan_premarket_moomoo(top_n=TOP_N)
    if gainers:
        return gainers
    # else fall through to TradingView
# regular hours / fallback → TradingView
payload = { ... }
```
- Returned rows carry `"source": "moomoo"` so downstream rel_volume gates know to
  branch: Moomoo rank has NO `rel_volume` field (it's set to 1.0), so the 5x
  rel_volume gate would silently skip ALL pre-market entries. Branch it:
  ```python
  if g.get("source") == "moomoo":
      if g["volume"] < HEAVY_VOL_MULT * MIN_VOLUME: continue
  elif g["rel_volume"] < HEAVY_VOL_MULT:
      continue
  ```
- A pre-market entry patch should also fix stale module imports (e.g. the
  moomoo scalper imported `SCAN_ID` from `decision_log`, which exports
  `log_decision`/`log_market_status` but NOT `SCAN_ID` — set `global SCAN_ID`
  locally before logging).

**Reference**: `references/moomoo-premarket-rank-native.md` (working scanner +
stale-TV failure transcript). Also `market-data-pipeline` skill §"Data Sources".

## System Clock Runs UTC — Always Verify Before Stating Time (2026-08-03)

**Symptom / correction**: Agent stated "Sunday, 06:25 CT" and "12:06 PM ET" when
the real time was Monday 8:07 AM ET. The host `date` command returns UTC, which
mislead the agent into the wrong day and session window. User: "you need some sort
of live time update. you are always off."

**Fix**: NEVER use MSYS `TZ=... date` for timezone conversion on this Windows host; the override is unreliable. Prefer Fib Station's `/api/time` or `/api/hermes/time`. If those are unavailable, use Python `zoneinfo`:
```bash
python -c "from datetime import datetime; from zoneinfo import ZoneInfo; print('ET',datetime.now(ZoneInfo('America/New_York')).isoformat()); print('CT',datetime.now(ZoneInfo('America/Chicago')).isoformat())"
```
Never infer day-of-week or market session from conversation context or bare `date`; verify the timezone-aware timestamp before acting.

## Moomoo SIMULATE — Cannot Use GTC Trailing Stops (2026-07-29)

**Symptom**: Trailing stop orders are rejected on Moomoo SIMULATE accounts.

**Root cause**: SIMULATE accounts do not support GTC orders. All orders revert to DAY-only.

**Fix**: Use `OrderType.MARKET` for all stop exits:
```python
order_type=OrderType.MARKET,  # NOT trailing_stop with GTC
time_in_force=TimeInForce.DAY,
```

## Cron Relaunch Watchdog (2026-07-30)

**Fix**: Deploy `trading_watchdog.py` background process that checks every 30s during trading hours (4 AM - 4 PM ET). Checks Fib Station, CopilotRuntime, Moomoo OpenD, Honcho, OmniRoute. After 3 consecutive failures, kills the hung process and restarts. Logs to `logs/watchdog.log`.

## Alpaca Stream Sync from Scanner (2026-07-25)

**Symptom**: Alpaca market stream subscribes to hardcoded symbols (QQQ, SPY only). Top movers from scanner never get stream coverage.

**Fix**: Wire `_sync_scanner_to_stream()` in `windows_fib_station_server.py` to subscribe the Alpaca market stream to the scanner's current top-20 symbols + SPY/QQQ baseline. Runs on every `/api/hermes/scanner` poll and every 60s via background thread.

## Fib Station Log Shows Disconnect-Reconnect Loop (harmless, 2026-07-29)

**Symptom**: Logs show `on_disconnect: ... reason=CallClose` followed by `New connect ready`. Every Moomoo poll cycle.

**Root cause**: Each Moomoo account fetch opens a context, queries, then closes it. The "disconnect" is `ctx.close()` — this is normal Moomoo SDK behavior. Ignore it.

**Do NOT attempt to fix.** Multiple agents have tried to "fix" this by caching the Moomoo context, which introduces stale data problems. The brief open/close is by design.

## Immediate Stop Placement (2026-07-30)

**Symptom**: Positions gap past the stop price between entry and the next cron cycle. Stop was placed 2 minutes late because the scalper waits for the next cycle to evaluate protective orders.

**Fix**: Place the protective order IMMEDIATELY after the buy, in the same cycle:
```python
try:
    place_protective_order(sym, qty, pos_info, API_KEY, SECRET_KEY, is_extended)
except:
    pass  # next cycle handles it if buy hasn't filled
```

## 3:30 PM ET Entry Cutoff (2026-07-30)

**Symptom**: Bot enters positions at 3:55 PM ET, can't manage them before close.

**Fix**: Hard gate before the entry loop:
```python
if et_now.hour == 15 and et_now.minute >= 30:
    break  # no new entries
```

## Alpha Vantage as Fib Station Data Source (2026-07-30)

**Pattern**: Alpha Vantage is wired as an in-process REST route inside Fib Station (`windows_fib_station_server.py`), not as a separate MCP server. Same pattern as Alpaca/Moomoo broker routes.

**Routes**:
- `GET /api/hermes/alphavantage?function=TOP_GAINERS_LOSERS`
- `GET /api/hermes/alphavantage/verify` — cross-checks scanner vs AV

**Bridge function**: `alphavantage_query()` in `hermes-bridge.py`. Uses `ALPHA_VANTAGE_API_KEY` env var. Direct `urllib.request` call.

## Moomoo SIMULATE — No GTC / Trailing Stops (2026-07-29)

**Symptom**: Trailing stop orders rejected on SIMULATE accounts. `time_in_force=GTC` silently fails.

**Fix**: Use `OrderType.MARKET` with `TimeInForce.DAY` for stop exits on SIMULATE. Not limit, not trailing_stop.

## Scanner Logging (2026-07-30)

**Symptom**: Post-mortem impossible — scanner results never saved.

**Fix**: Log each scan cycle to `logs/scanner_log.jsonl` with top-10 symbols, gap %, rel_volume. Wire into `scan_top_gainers()` right before the return statement.

## Position Sizing Cap (2026-07-30)

**Symptom**: Single position was 275% of equity (EGG).

**Fix**: Hard gate at entry: `max_notional = equity * 0.30`. Reject entry if exceeded.

## Post-Exit Tracking (2026-07-30)

**Fix**: Log every exit to `exit_tracking.jsonl` with symbol, exit_price, exit_reason, entry_price, timestamp. Enables post-hoc exit quality analysis.

## Missing Scripts in Cron (2026-07-30)

**Fix**: Always verify scripts exist before writing cron configs. For each enabled cron job, check `script:` path exists. If missing, create it.

## Pre-Market Rank via Moomoo Agent (2026-07-30)

**Endpoint**: `https://moomoo-agent.gjl305.workers.dev/api/pre-market-rank?token=hermes-harness-2026`

Returns top 20 gainers from Moomoo OpenD snapshots, ranked by pre-market change %. Session type (pre-market/regular/post-market/closed) included. The MoomooCloudflareWorker agent has `getPreMarketRank()` callable method that queries a curated symbol list via `getBasicQuote()`.

## Position Sizing: Max 30% Equity Per Trade (2026-07-30)

**Symptom**: EGG was 86,666 shares at $3.79 = $328,000 position on $108,000 equity. That's **275% of equity** — a single stock reversal wiped out multiple weeks of gains.

**Fix**: Enforce max 30% equity per position at entry:
```python
max_notional = equity * 0.30
notional = qty * mid
if notional > max_notional:
    qty = int(max_notional / mid)
```
This is a hard gate, not a soft recommendation. The scalper rejects any entry that would exceed 30% of equity.

## Backtest Finding: 8% Stop Beats 10% — Tighter Cuts Losers Faster (2026-07-31)

**Finding**: 3-way sweep (Fixed 8% vs Fixed 10% vs Low-Conf 8/10%) on 21 symbols from `learned_patterns.jsonl`:

| Mode | P&L | Win% | Profit Factor | Gross Losses |
|------|-----|------|---------------|-------------|
| **Fixed 8%** | **+$968K** | **39.8%** | **21.27x** | **-$47.8K** |
| Fixed 10% | +$933K | 37.8% | 17.35x | -$57.1K |
| Low-Conf 8/10% | +$933K | 37.8% | 17.35x | -$57.1K |

**Key insight**: Tighter stops (8%) cut losers faster, saving $9.3K in gross losses. Win rate jumps from 37.8% to 39.8% because more exits happen near breakeven instead of deep in the red. Low-Conf variant is identical to Fixed 10% because most symbols have confidence > 0 in pattern data.

**Recommendation**: 8% stop is the better default. 10% is more lenient but costs $35K in lost edge.

## Dynamic Stop Loss — Tested, Rejected (2026-07-31)

**Tested**: Dynamic trail (10% default, 15% at +100%, 18% at +200%, 12% for sub-$1).

**Result**: Fixed 10% beat Dynamic by +$431K. The 12% sub-$1 rule fired 48% of the time and hurt more than helped — penny stocks need tight stops, not wider ones. The 15/18% widening only fired 11 times total, not enough to offset the 12% damage.

**Lesson**: Dynamic trailing sounds elegant but fixed % wins because the winners hit the same massive gains regardless of trail width, while tighter stops on losers protect capital.

## Market Order Stops for SIMULATE Accounts (2026-07-29)

**Symptom**: Moomoo SIMULATE account rejects GTC trailing stops. The `time_in_force=TimeInForce.GTC` trailing_stop fails silently. Exit orders with `OrderType.NORMAL` at limit prices don't fill when price gaps past.

**Fix**: Use `OrderType.MARKET` for stop exits on SIMULATE accounts. Market orders fill immediately regardless of price gaps:
```python
def place_moomoo_exit(trade_ctx, code, qty, current_price, stop_price, is_ext):
    return trade_ctx.place_order(
        price=round(current_price, 2),
        qty=qty, code=code, trd_side=TrdSide.SELL,
        order_type=OrderType.MARKET,  # not OrderType.NORMAL
        trd_env=trd_env, fill_outside_rth=is_ext,
        time_in_force=TimeInForce.DAY,
    )
```

## Alpaca Pre-Market Limit Orders Require `extended_hours: true` (2026-07-31)

**Symptom**: Limit sell orders placed during pre-market (4-9:30 AM ET) sit in
"new" status indefinitely and never fill. Positions remain open and unprotected.

**Root cause**: Alpaca paper accounts require `extended_hours: true` on limit
orders for them to route to the pre-market session. Without this flag, the order
is only active during regular hours (9:30 AM-4 PM ET). The order isn't rejected
— it silently waits until regular open.

**Fix**: Always pass `extended_hours: true` on limit orders placed before 9:30 AM ET:
```python
data = {
    "symbol": symbol, "qty": qty, "side": "sell", "type": "limit",
    "limit_price": price, "time_in_force": "gtc",
    "extended_hours": True,  # REQUIRED for pre-market fills
}
```
For regular-hours orders, `extended_hours` can be omitted or set to `false`.

**Verification**: After placing an order during pre-market, check `status` field
immediately. If it's "new" and you're in pre-market, the flag is missing.

**Real example (2026-07-31)**: 3 limit sell orders (CYCU 25,827sh @ $2.20,
NUWE 16,616sh @ $2.59, PN 3,384sh @ $18.70) sat in "new" status for
minutes because `extended_hours` was omitted. Cancelled and re-placed with
`extended_hours: true`, pending fill.

## Extended Hours Stop Limitations (2026-07-23)

During pre-market (4-9:30 AM) and after-hours (4-8 PM):
- Stop orders → 422 "not eligible for extended hours"
- Bracket orders → 403 "do not support extended hours"
- Trailing stops → rejected
- Only limit orders work with `extended_hours: true`
- Exit workaround: place limit sell at stop price, `extended_hours: true`, `time_in_force: "gtc"`

## Dynamic Stop Repositioning for Extended Hours (2026-08-06)

**Problem**: Alpaca rejects trailing stops during extended hours (422 error), but fixed stop-limits don't trail price movement.

**Solution**: Use WebSocket price alerts to manually reposition stop-limits as price moves up:

```python
# On entry (extended hours):
stop_price = entry_price * 0.90  # 10% stop
place_stop_limit_sell(symbol, qty, stop_price, stop_price * 0.99,
                      api_key, secret_key, extended_hours=True)
alert_price = entry_price * 1.10  # 10% upside alert
positions[symbol]["alert_price"] = alert_price

# On alert trigger (price >= alert_price):
alpaca_cancel_all_for_symbol(symbol, api_key, secret_key)
new_stop = current_price * 0.90
place_stop_limit_sell(symbol, qty, new_stop, new_stop * 0.99,
                      api_key, secret_key, extended_hours=True)
new_alert = current_price * 1.10
positions[symbol]["alert_price"] = new_alert
```

**Key points**:
- Stop only moves UP (ratchets tighter, never looser)
- Each reposition cancels old stop-limit and places new one
- 0.99 multiplier on limit_price provides 1% fill buffer
- Pre-market daemon (`premkt_daemon.py`) implements this via WebSocket thread
- Verify after reposition: exactly 1 stop-limit order active for the symbol

**Why this works**: Broker-side stop-limit provides hard protection, WebSocket alert enables dynamic trailing without relying on unsupported trailing stop type.

**Reference**: `trading/premkt/premkt_daemon.py` lines 85-120 (alert handler), 150-175 (repositioning).

## Buying Power = $0 Recovery (2026-07-23)

When positions consume all margin:
1. Cancel ALL open orders (they lock `qty_available`)
2. Extended hours: place limit covers/sells with `extended_hours: true`
3. Regular hours: `DELETE /v2/positions/{symbol}` (market close)
4. Verify buying power restored before placing new entries

See `references/alpaca-moomoo-order-execution-rules.md` for full API patterns.

## DELETE /v2/positions Fails in Extended Hours (2026-07-23)

**Symptom**: `DELETE /v2/positions/{symbol}` returns 403 "insufficient qty available for order (requested: 1000, available: 0)"
**Root cause**: DELETE places a market order. Market orders rejected in extended hours. Also, pending orders hold shares via `held_for_orders`.
**Fix**: 
1. Cancel ALL open orders first: `DELETE /v2/orders/{id}` for each open order
2. Wait 2 seconds for share release
3. Place limit sell with `extended_hours: true` at 2% from current price
4. NEVER use `DELETE /v2/positions/{symbol}` during extended hours

## Moomoo SDK Import Name (2026-07-23)

**Symptom**: `ImportError: cannot import name 'SyncWebSocket' from 'yfinance.live'`
**Root cause**: yfinance v1.5.1 names the class `WebSocket`, not `SyncWebSocket`
**Fix**: `from yfinance.live import WebSocket` (not SyncWebSocket)
**Verification**: `python -c "from yfinance.live import WebSocket; print(dir(WebSocket))"` → should show `subscribe`, `listen`, `close`
",

## SCALE_OUT_PCT NameError After Removal (2026-07-31) — see "SCALE_OUT_PCT NameError After Constant Removal" below for the duplicate entry
## OpenD "Connection Refused" When Port Shows LISTENING (2026-08-02)

**Symptom**: `netstat -ano | grep 11111` shows LISTENING, but `socket.create_connection()` fails with `[WinError 10061] No connection could be made because the target machine actively refused it`. Fib Station streams show `moomoo:market` offline with "OpenD unavailable".

**Root cause**: OpenD process is running (shows in `wmic process` as `moomoo_OpenD.exe`) but not accepting API connections. The process may need restart or re-login via the desktop app. Netstat LISTENING is stale or the process is in a bad state.

**Fix**: Kill and restart OpenD:
```bash
powershell.exe -Command "Stop-Process -Name moomoo_OpenD -Force"
sleep 2
"/c/Users/germi/AppData/Roaming/moomoo_OpenD/moomoo_OpenD.exe" &
sleep 5
# Verify TCP connect works:
python -c "import socket; s=socket.create_connection(('127.0.0.1',11111),timeout=3); print('OK'); s.close()"
```

Then restart Fib Station to reconnect streams. **Do NOT assume LISTENING = working** — always verify with an actual TCP connect.

## Second Alpaca Account (alpaca-2) Routes Missing (2026-08-02)

**Symptom**: `hermes-trading-2` card shows $0 balance in UI despite the account having equity.

**Root cause**: Three layers must be wired for a second broker card to show data:
1. Server GET routes (`/api/hermes/alpaca-2/account`, `/positions`, `/orders`)
2. UI `loadAgents()` must fetch the second account in `Promise.all` and have a dedicated `else if (a.id === 'hermes-trading-2')` handler
3. `crypto_status` must be `ACTIVE` on the Alpaca account

**Fix**: See `fib-station-dashboard` skill, "Multi-Account Wiring" section for the complete pattern with code blocks.

## SCALE_OUT_PCT NameError After Constant Removal (2026-07-31)

**Symptom**: `NameError: name 'SCALE_OUT_PCT' is not defined` in `compute_levels()` after removing the constant from the top of the file.

**Root cause**: Removed `SCALE_OUT_PCT = 0.10` but left a reference in `compute_levels()`:
```python
def compute_levels(entry_price):
    return {
        "stop": round(entry_price * (1 + HARD_STOP_PCT), 2),
        "trail": round(entry_price * (1 + TRAIL_PCT), 2),
        "hard_target": round(entry_price * (1 + HARD_PROFIT_TARGET), 2),
        "scale_out": round(entry_price * (1 + SCALE_OUT_PCT), 2),  # <-- still here
    }
```

**Fix**: When removing a constant, grep for ALL references first:
```bash
grep -n "SCALE_OUT_PCT" scripts/ruthless-momentum-scalper.py
```
Remove every line that references it — the definition AND all usages. Also check the Desktop copy.

**Generalize**: Any time you remove a module-level constant, run `grep -rn "CONSTANT_NAME" scripts/` before declaring victory. The definition is one line; references can be scattered across the file.

## State.json Drift from Actual Broker Positions (2026-07-31)

**Symptom**: `ruthless_state.json` shows CYCU=673 shares, PN=673 shares. Actual Alpaca positions: CYCU=24,094, NUWE=15,501, PN=3,357. The bot thinks it has tiny positions while the broker has massive ones. No stops were ever placed because the bot was managing phantom positions.

**Root cause**: State file is written by the scalper script, but if the script crashes (e.g., NameError on SCALE_OUT_PCT), the state never updates. Positions were entered by a prior run. The state and broker diverge silently.

**Fix**: At the top of every scalper cycle, reconcile state against broker:
```python
alpaca_positions = get_positions(...)
for sym in list(state["positions"].keys()):
    if sym not in alpaca_positions:
        del state["positions"][sym]  # drop phantom
```

**Detection**: `diff <(jq -r '.positions | keys[]' state.json) <(curl -s .../v2/positions | jq -r '.[].symbol')`

## Orders Placed But Never Filled — Verify Before Claiming Success (2026-07-31)

**Symptom**: Agent says "flatten orders placed" but positions remain open hours later. Limit sells were submitted but never filled.

**Root cause**: Agent reported success based on HTTP 200 from order placement API, not on actual fill confirmation. Order status was "pending_new" — submitted to exchange but not yet matched.

**Fix**: After placing orders, poll until filled or timeout:
```python
import time
time.sleep(10)
resp = urllib.request.urlopen(urllib.request.Request(
    "https://paper-api.alpaca.markets/v2/positions", headers=hdr))
remaining = json.loads(resp.read().decode())
if not remaining:
    print("FLATTENED")
else:
    print(f"STILL OPEN: {len(remaining)} positions")
```

**Rule**: Never claim "positions closed" without verifying `GET /v2/positions` returns empty.

## Market Orders Fail in Pre-Market (2026-07-31)

**Symptom**: Market sell orders placed during pre-market (4-9:30 AM ET) show `status: "pending_new"` but never fill. Positions remain open.

**Root cause**: Alpaca paper accounts only accept market orders during regular hours (9:30 AM - 4 PM ET). In pre-market, only limit orders with `extended_hours: true` work.

**Fix**: Check `GET /v2/clock` before placing orders:
- If `is_open == false` → use limit orders with `extended_hours: true`
- If `is_open == true` → market orders OK

**Verification**: `curl -s https://paper-api.alpaca.markets/v2/clock | jq .is_open`

## Decision Log Phantom Entries (2026-07-31) — DATA QUALITY CRITICAL

**Symptom**: 97 unique symbols in decision_log.jsonl, 836 "enter" actions, but
only 8 "fill" actions — meaning 828 entries are phantom trades the system tried
to log but never actually executed. Only 168 of 5,037 entries have valid
timestamps (3.3%).

**Root cause**: The scalper logs intent ("enter a symbol") as a separate action
from broker execution ("fill this order"). The decision log mixes these two
concepts, making P&L analysis, win-rate calculation, and exit tracking impossible.
Only 8 real fills means ~100 real trades total (fills + exits), but you cannot
match which exits correspond to which enters.

**Detection** (one pass):
```python
import json
from collections import Counter
entries = [json.loads(l) for l in open("decision_log.jsonl") if l.strip()]
acts = Counter(e.get("action") for e in entries)
print(f"enters={acts['enter']} fills={acts['fill']} exits={acts['exit']}")
# If enters/fills > 50:1, tracking is broken
```

**Fix**:
1. Treat `fill` as the ground truth — matches real broker transactions.
2. Treat `enter` as intent-only — useful for scanner post-mortem (what WAS the
   bot considering?), not for P&L analysis.
3. Every exit must reference a `fill`-action entry, not just any `enter`.
4. Add `fill_id` or `entry_id` to exit entries so post-hoc analysis works.

**Impact of not fixing**: You cannot calculate accurate win rate, average P&L
per trade, or exit quality because every exit is an orphan with no linked fill.

**Real example**: CYCU — state.json lists CYCU with 673 shares but Alpaca live
shows 25,827 shares. Three levels of tracking broken and don't match.

## State-Broker Position Mismatch (2026-07-31)

**Symptom**: state.json shows 3 positions (CYCU: 673 shares, NUWE: 0, PN: 673)
but actual Alpaca account shows CYCU: 25,827, NUWE: 16,616, PN: 3,384 —
quantities are off by factors of 5x to 25x.

**Root cause**: state.json is written by the scalper's internal tracking layer,
which may have lost share count after partial fills, fill retries, or a crash
mid-fill. It never re-syncs with the broker. A `reconcile` action (843 logged)
exists but reconciliation does not update state.json — it only logs the
discrepancy without correcting it.

**Detection**:
```python
import json, urllib.request
state = json.load(open("scripts/state/ruthless_state.json"))
# For each position, compare qty against broker via GET /v2/positions
# If ratio > 2x in either direction, flag immediately
```

**Fix**: At the top of every scalper cycle, before any entry/exit logic:
1. Query broker for current positions and open orders.
2. Compare against state.json entries.
3. If qty differs by >10%, write broker qty to state.json with a "forced sync"
   log entry.
4. If a broker position exists but is absent from state.json, add it with a
   note that it was discovered (not entered by this cycle).
5. If a state position exists but is absent from broker, it may be a fill that
   hasn't shown up yet — defer deletion for 2 minutes.

**Impact**: Every position exit, stop-loss placement, and ratchet calculation
uses wrong quantities from state.json, leading to partial fills, over-exits,
or unfilled protective orders.

## Negative Cash / Margin Exhaustion (2026-07-31)

**Symptom**: Alpaca account shows negative cash balance (e.g., cash=-$64,170.80)
with equity of $100,168. This means positions consume 164% of equity, well
above the 30% per-position hard limit.

**Root cause**: The 30% position size gate in code is theoretical — the actual
Alpaca fills can differ from the intended quantity due to: (a) partial fills on
a single order, (b) multiple cron cycles filling the same symbol before the
gate check updates state, (c) the state file being stale (see #2 above). The
gate reads from a stale state file, believes it only has 673 shares of CYCU
(not 25,827), and allows more buying that pushes total exposure past margin.

**Detection**:
```python
acct = urllib.request.urlopen(...)  # GET /v2/account
if float(acct.get("cash", 0)) < 0:
    # CRITICAL: position consumes buying power — emergency action needed
```

**Fix**:
1. **Emergency**: Place limit sell orders for any position where cash < 0 or
   the single position exceeds 30% of equity.
2. **Preventive**: After every fill, query fresh positions from broker and
   update the state file BEFORE evaluating the size gate for the next entry.
3. **Hard gate**: If cash < 0, block all new entries until cash is restored.

## Comprehensive Audit Every Session (User Expectation)

User explicitly expects "a comprehensive system audit with every session, not
only task-specific work." Run the full audit on every session boot BEFORE
accepting tasks:

1. **Port checks**: 5000 (Fib Station), 3001 (CopilotRuntime), 8000 (Honcho),
   11111 (Moomoo OpenD), 20128 (OmniRoute)
2. **Data freshness cross-reference**: During pre-market (4AM-9:30AM ET), compare
   Fib Station quote against external source (StockMarketWatch). If >2% diff,
   flag stale data. See `references/data-freshness-cross-reference.md`.
2. **Cron jobs**: list all, flag enabled+error AND disabled+error
3. **Open positions**: read state.json, query broker, compare quantities
4. **Decision log**: parse actions, detect phantom entries (fills << enters)
5. **Strategy alignment**: compare canonical skill table vs code constants
6. **Code trees**: verify running tree matches claimed canonical tree
7. **Broker**: verify account, positions, no negative cash
8. **Data files**: check non-emptiness of learned_patterns, exit_tracking,
   trade_outcomes
9. **Telegram**: verify delivery works
10. **Constants**: check for duplicate module-level assignments

Critical failures to report FIRST (before any other work):
- Open positions with protective_kind=None (zero stop-loss protection)
- Negative cash in any broker account
- Primary scalper enabled but in error state
- State quantities differ from broker quantities by >10%
- No fill entries exist despite enter entries (total tracking failure)

## Canonical Risk Parameters (2026-07-31, revised)
## Canonical Risk Parameters (2026-07-31, revised)

> **Strategy revision (2026-08-03):** 10% trailing stop (user corrected 8%→10%
> 2026-08-03 → backtest had shown 8% optimal, but user directive is 10%; 10% wins as
> canonical). No scale-outs, no profit target. Trail does all the work. Full position
> in, full position out. Source of truth: `trading/germ-strategy` (see `references/canonical-params-2026-08-03.md`).

### Core Rules
| Rule | Detail |
|---|---|
| Universe | Daily top 10 gainers (Moomoo pre-market rank during 4-9:30AM ET; TradingView during regular hours) |
| Entry | Only buy current top 5 |
| Rotation | Stock falls out of top 5 → sell immediately → buy new top-5 entrant |
| Alerts | Price alerts on ALL 10 stocks (top 5 + watchlist 6-10) |

### Risk & Profit Management
| Parameter | Value | Notes |
|---|---|---|
| Trailing stop | **10% fixed (never changes)** | User hard-corrected from 8% on 2026-08-03 |
| Hard stop | **10%** | Same as trail — only protection in premarket; executes as MARKET sell during regular hours |
| Scale-out | **NONE** | Full position, no partial exits |
| Profit target | **NONE** | Trail does all the work — no cap on winners |
| Stop movement | NEVER ratcheted | Trailing stop is fixed at 10% |
| Qty | **WHOLE integers only** | No fractional orders ever (user hard rule) |

### Order Rules
| Rule | Detail |
|---|---|
| Stop-limit orders | NOT allowed in extended hours |
| Trailing stops | **Only during regular market hours** (9:30 AM – 4 PM ET) |
| Premarket protection | Hard 10% stop only — no trailing in premarket |
| Hard-stop execution | **MARKET sell during RTH** (user-confirmed 2026-08-03); limit-only extended |
| Preferred order type | Limit orders near mid-price for entries; market for RTH stop exits |
| Execution | Listening sockets + broker-side price alerts |
| Extended hours | Limit orders only (`extended_hours: true`) — no market orders |

## Zombie PID Holding Port 5000 — Health Still Returns OK (2026-07-31)

**Symptom**: New Fib Station server fails to bind port 5000, but `curl http://127.0.0.1:5000/api/health` returns OK. Server appears healthy but serves stale code. New patches don't appear. Routes like `/api/time` return 404.

**Root cause**: An OLD process (different PID) still holds port 5000 via `LISTEN`. The new process either silently failed to start or errored. The old zombie serves its old code. Health check succeeds because the zombie is alive.

**Detection**:
```bash
netstat -ano | grep ':5000.*LISTEN'
```
Multiple PIDs or a PID you didn't start = zombie.

**Fix**: Kill ALL pids on port 5000 before starting:
```bash
for pid in $(netstat -ano 2>/dev/null | awk '/:5000.*LISTEN/{print $5}'); do
  powershell.exe -Command "Stop-Process -Id $pid -Force"
done
sleep 2
```
Then start fresh. **Never assume "the old one was killed" — verify with `netstat` after kill.**

## mcp-server-time Package Broken (2026-07-31)

**Symptom**: `ImportError: cannot import name 'McpError' from 'mcp.shared.exceptions'` when starting mcp-server-time via `uvx`.

**Fix**: Do NOT install `mcp-server-time`. Use Fib Station's built-in `/api/time` endpoint instead:
```
GET /api/time → { utc, ct, et, market_session_et }
GET /api/hermes/time → same
```

## Verify Before Claiming Success — User Correction (2026-07-31)

**User correction**: "why is none of this implemented" — I claimed endpoints were working but never tested them with live `curl` calls.

**Rule**: Every implementation claim MUST be backed by live curl/test output. After deploying a route or patch: (1) kill old process, (2) start new process, (3) `curl` every new endpoint, (4) show response to user, (5) only then claim "done". Do NOT claim "endpoint is live" based on reading source code or running a patch script alone.

## Tradier Fully Removed — alpaca-2 (2026-07-31)

**User**: "theres nomore tradier i needs to be replace by the second alpaca account"

Tradier gone from topology, streams, execution. Second Alpaca desk: `ALPACA_LIVE_DATA_API_KEY` + `ALPACA_LIVE_DATA_SECRET_KEY`, broker id `alpaca-2`, profile `hermes-trading-2`.

After removal, grep ALL files for leftover `tradier` references:
```bash
rg -i "tradier" bridge/ scripts/ --glob '*.py' | grep -v __pycache__
```

## No Fractional Orders — User Hard Rule (2026-08-03)

**User rule**: "no fractional orders... ever!!" Every order qty must be a WHOLE integer.

**Symptom seen 2026-08-03**: account-2 had a fractional position (BAND qty=87.32).
**Root cause**: `crypto-ruthless-scalper.py` `compute_qty()` used `round(equity * POSITION_PCT_MAX / price, 4)` — deliberately fractional for crypto.
**Fix**: floor to whole units with `int()`:
```python
def compute_qty(equity, price):
    qty = int(equity * POSITION_PCT_MAX / price)   # not round(...,4)
    if qty < 1:
        return 0
    return qty
```
> **⚠️ CORRECTION (2026-08-03):** the earlier version of this "fix" gated on
> `if qty <= 0 or qty * price < equity * POSITION_PCT_MIN: return 0`. That
> guard is a silent sizing killer: `int()` FLOORS, so `qty * price` is always
> *strictly* below the `equity * POSITION_PCT_MIN` line → **returns 0 for every
> price**. On the moomoo desk this made the buy gate `if qty <= 0: continue`
> skip **every** candidate all day (desk only managed leftovers, never opened a
> new position; smoke test `compute_qty(893725, $11.60)` → 0). Only gate on
> `qty < 1`; never compare floored notional against a min-notional (floor breaks it).

**Audit**: the two stock scalpers (`ruthless-momentum-scalper.py`, `-acct2.py`)
already used `int(... // price)` — only the crypto scalper was fractional. Grep
every scalper for `round(equity` / `round(` inside `compute_qty` after any
sizing change.

## Separate Premarket / RTH Scripts + Crons (2026-08-03)

**User directive**: "we need separate crons and scripts for regular and premarket."

The phase-routing inside `scan_top_gainers()` is correct but the user wants
**dedicated cron entries per phase** so premarket only uses the Moomoo live rank
and RTH only uses TradingView. Pattern:

1. Add an env override in the base scalper's `scan_top_gainers()`:
```python
forced = os.getenv("FORCE_SCAN_SOURCE", "").strip().lower()
if forced == "moomoo":
    premarket_open, market_open = 0, 24 * 60   # force the Moomoo branch
if premarket_open <= et_min < market_open:
    # ... Moomoo get_us_pre_market_rank ...
    # else falls through to TradingView for regular hours
```
2. Create thin wrapper scripts that set the override then `runpy` the base:
```python
# ruthless-premarket.py  (forces Moomoo)
import os
os.environ["FORCE_SCAN_SOURCE"] = "moomoo"
import runpy
runpy.run_path(r"C:\Users\germi\AppData\Local\hermes\scripts\ruthless-momentum-scalper.py", run_name="__main__")

# ruthless-rth.py  (clears override → TradingView during RTH)
import os
os.environ.pop("FORCE_SCAN_SOURCE", None)
import runpy
runpy.run_path(r"...\ruthless-momentum-scalper.py", run_name="__main__")
```
3. Wire separate crons (ET schedules):
   - premarket: `*/3 4-9 * * 1-5` → `ruthless-premarket.py`
   - RTH: `*/2 9-15 * * 1-5` → `ruthless-rth.py`
4. Repeat per account (acct1 + acct2 wrappers).

## Cron Script Invocation — `.bat` Runs as Python (2026-08-03)

**Symptom**: a cron with `no_agent: true` pointing at `run-X.bat` fails with
`SyntaxError: invalid syntax` / `File "...run-X.bat", line 1 @echo off`.
**Root cause**: Hermes cron runs non-`.sh`/`.bash` scripts through **Python**.
A Windows `.bat` is not valid Python → `SyntaxError`. Even a `.sh` wrapper can
hit MSYS backslash-stripping on Windows paths (`cd "C:\..."` → `C:...`).
**Fix**: the most robust route is to make the `.py` **self-load its creds/env**
and point the cron directly at the `.py` (the cleanest of the options below):
1. Add a `_load_*_creds()` to the script that reads the `.env` file it needs
   (mirroring `crypto-ruthless-scalper.py`'s `load_alpaca_creds()`), so no env
   injection via wrapper is required.
2. Point the cron `script:` at the `.py` with `workdir` set to the scripts dir.
3. Verify with a cron `run` (force-run) → `last_status: ok`,
   `execution_success: true`. A `.bat` → replace with the self-loading `.py`.

Do NOT rely on `.bat` (Python-parsed) or a `.sh` with backslash Windows paths
(path mangled). Self-loading `.py` is the reliable pattern.

## Moomoo subscribe() POISONED by one invalid/delisted symbol (2026-08-03)

**Symptom**: `ctx.subscribe(codes, SubType.QUOTE)` returns `RET_ERROR (-1)` even
though the same call works for other symbol lists. The whole subscription fails,
not just for the bad ticker.

**Root cause**: a single delisted/unavailable symbol in the `code_list` makes the
ENTIRE `subscribe()` batch return -1. Confirmed: subscribing `["US.TKLS"]` (a
delisted name that yfinance says "possibly delisted; no price data found") → -1;
adding it to an otherwise-valid batch (`["US.RITR","US.TKLS"]`) → -1 too.

**Fix**: filter the subscription list to symbols with a valid live price first.
Wire it so the data layer marks valid symbols (e.g. yfinance last-price > 0) and
only subscribes Moomoo to those; keep yfinance as the fallback for the rest:
```python
codes = [to_moomoo(s) for s in syms if valid_price(s)]   # skip delisted/stale
ret, _ = ctx.subscribe(codes, SubType.QUOTE)              # RET_OK once clean
```
Do NOT swallow the -1 and assume only some symbols are missing — the batch is all
or nothing.

## Rotation rank-eject guard that NEVER fires (2026-08-03)

**Symptom**: a held position that falls out of the top-5 is never sold — no
rotation. State keeps the stale rank.

**Root cause**: the eject guard required the code to be in the current top-5 set
to eject it:
```python
if (rank is None or rank > CORE_TOP) and code in core_set:   # BUG
```
If a code fell out of the top 5, it is by definition NOT in `core_set`, so the
`and code in core_set` is always False → the eject never fires. Contradictory
condition.

**Fix**: drop the contradictory set membership — eject any held position not in
the current top 5:
```python
if rank is None or rank > CORE_TOP:    # fell out of top 5 -> rotate out
    ...sell immediately, free the slot for the new entrant...
```
`check_rotation()` was also present but dead (never called) — remove unused
rotation helpers so the inline path is the single source of truth.

## "Price alerts on all 10" was DEAD CODE — verify alert helpers are wired (2026-08-03)

**Symptom**: strategy doc says "price alerts on ALL 10 (top 5 + watchlist 6-10)",
and a `setup_price_alerts(symbols, prices)` helper exists — but **nothing ever
calls it**, and its body only writes a `"ALERT SET: ..."` string to the decision
log (no real broker-side alert). The watchlist ranks 6-10 had **zero** monitoring.

**Root cause**: the helper was scaffolded and never wired into the cycle; grep
for `setup_price_alerts(` found only the `def` line (zero call sites).

**Fix**: before reporting "alerts are set", verify the helper is actually invoked
AND does a real thing:
```bash
grep -rn "setup_price_alerts(" scripts/*.py   # zero hits after the def = dead code
```
If you build an always-on price-alert listener, use **Moomoo quote PUSH** via
`OpenQuoteContext.set_handler(fn)` + `subscribe(codes, SubType.QUOTE)` (real-time
through OpenD, no 15-min delay), with **yfinance** polling as fallback for symbols
Moomoo can't subscribe (delisted/OTC). Alpaca's IEX stream is 15-min delayed — the
user prefers Moomoo + yfinance for live reads. Log alerts to
`decision_log.jsonl` (`PRICE_ALERT` action) so pattern-learner sees them; dedupe
one alert per threshold step per symbol.

**Reference**: `references/top10-alert-daemon-and-backtest-validation-2026-08-03.md`

## Moomoo-ruthless-scalper.py — Cascading Failures (2026-08-02, full root cause 2026-08-03)

**Symptom**: Cron job `moomoo-ruthless-scalper` (every 3min Mon-Fri 5-14 ET) shows `last_status: error`. First `SyntaxError: unterminated string literal`, then after fixing that, `NameError: name 'HARD_PROFIT_TARGET' is not defined`, then `KeyError: 'hard_target'`.

**Root causes (5 separate issues, all found and fixed 2026-08-03)**:
1. **3 broken string literals**: `f.write(json.dumps(track_data) + "\n` split across lines (missing closing `")`). Lines 440, 520, 564 in `scripts/` copy.
2. **Missing `HARD_PROFIT_TARGET` constant**: The `scripts/` copy was missing `HARD_PROFIT_TARGET = 0.30` (present in Desktop refactor copy). The assertion at line 67 referenced it but it was never defined.
3. **Missing `SCRIPTS_DIR` and `ALPACA_BASE`**: The `scripts/` copy used these but never defined them. The Desktop copy had them.
4. **Empty `compute_levels()` body**: The function was defined but had no return statement — just the next function definition immediately after. Missing `"hard_target"` key caused KeyError at line 696.
5. **15 wrongly-indented `track_post_exit` calls**: Lines with 24-space indent (should be 8-space) inside a `del state["positions"][code]` block. Caused `IndentationError`.

**Detection** (run before any cron tick):
```bash
python -c "compile(open(r'C:\Users\germi\AppData\Local\hermes\scripts\moomoo-ruthless-scalper.py').read(), 'moomoo-ruthless-scalper.py', 'exec')"
# Should exit 0 with no output. Any error = script will fail in cron.
```

**Fix**: Fixed all 5 issues. Added `from pathlib import Path`, `SCRIPTS_DIR`, `ALPACA_BASE`, `HARD_PROFIT_TARGET`, fixed `compute_levels()` return value, removed 15 bad `track_post_exit` lines.

**Impact**: While broken:
- No new Moomoo entries placed
- Existing Moomoo positions have NO stop protection
- `last_status: error` every 3 minutes — silent risk accumulation

**Prevention**: After ANY edit to a trading script, run the `compile()` check above. The `scripts/` copy and the Desktop refactor copy MUST be kept in sync — they are NOT symlinks.

## `~/state.json` entry_halted/loss_counter leak halts ALL entries silently (2026-08-07)

**Symptom**: The scalpers never place new entries even though their own state
file shows no circuit breaker tripped. Root cause is a **separate** `state.json`
in `$HOME` (`C:\Users\germi\state.json`), not the scalper's own
`ruthless_scalper_state.json`. It carried `{"entry_halted": true, "pause_until":
null, "loss_counter": 3}` — a stale halt from the retired/orphaned
`trailing_stop.py` (see quarantine below). Every scalper that reads this file
stops entering.

**Fix**: clear the flag in ALL state files before claiming entries are live:
```bash
python -c "import json; p=r'C:\Users\germi\state.json'; d=json.load(open(p)); d['entry_halted']=False; d['pause_until']=None; d['loss_counter']=0; json.dump(d,open(p,'w'),indent=2)"
```
Also clear `daily_stats.halted` / `cooldown_until` / `loss_streak` in the
scalper state files. **Audit rule**: grep every `state*.json` for
`entry_halted` / `halted` / `loss_counter` — a true value you didn't intend is
silently gating entries.

**Related — cooldown never resets**: `entries_halted()` checked
`if until and now.isoformat() < until` but after the cooldown timestamp passed,
it left `loss_streak >= LOSS_STREAK_LIMIT` in state with `cooldown_until`
unset → the gate stayed tripped **forever**. Fix: on expiry, reset
`loss_streak = 0` and `cooldown_until = None` so entries resume.

## Trailing-stop stack-up — CANCEL before every re-place (2026-08-07)

**Symptom**: a scalper trails its stop up each cron tick by placing a NEW
`trailing_stop` order every time price moves in its favor, never canceling the
prior one. The order book accumulates multiple trailing stops per symbol; the
stale one (left at the older level) can trigger first, or the broker rejects
queued orders. State's `trail_order_id` also points at the old id.

**Fix**: before placing a new trailing/limit stop for a symbol, cancel all open
orders for it first, then place, then store the returned id:
```python
cancel_all_orders_for(sym, API_KEY, SECRET_KEY)
result = place_trailing_stop_sell(sym, qty, trail_pct, API_KEY, SECRET_KEY)
if result and "error" not in result:
    pos_info["trail_order_id"] = result.get("id")
```
**Generalize**: any per-tick order refresh (trail move, stop re-arm, protective
reset) must cancel-then-replace, never place-again. Audit open orders grouped by
symbol: `GET /v2/orders?status=open` and flag any symbol with >1 protective sell.

## Hardcoded `-4` EDT offset is wrong every winter — use ZoneInfo (2026-08-07)

**Symptom**: session classification (`is_regular` / `is_extended` / `is_eod`,
EOD cutoff, date rollover) silently runs an hour off from ~Nov–Mar because the
code hardcodes `timezone(timedelta(hours=-4))`.

**Fix**: `from zoneinfo import ZoneInfo; NY_TZ = ZoneInfo("America/New_York")`.
Audit every trading script for `timedelta(hours=-4)` / `hours=-5` — they should
all be `ZoneInfo("America/New_York")`. ESLint: `grep -n "timedelta(hours=" scripts/*.py`.
(Note `moomoo-ruthless-scalper.py` already used ZoneInfo; acct1/acct2 had the
hardcode.)

## Ghost-chase throttle — skip new entries when top-5 churns (2026-08-07)

**Symptom**: a rank-rotation scalper flips in/out of positions repeatedly when
the top-5 gainers board churns tick to tick, buying "yesterday's momentum into
tomorrow's fade" and churning trading count against the daily cap.

**Fix**: track `last_top5` in state; if ≥3 of the current top-5 rotated out since
last scan, skip NEW core entries that tick (still manage existing positions).
Log `ghost_chase_skip` to the decision log:
```python
prev = set(state.get("last_top5", [])); cur = {g["symbol"] for g in gainers[:CORE_TOP]}
ghost = prev and (len(prev | cur) - len(prev & cur)) >= 3
state["last_top5"] = list(cur)
# in entry loop:  if ghost: break
```
Add `"last_top5": []` to `load_state()` defaults or the key is missing on cold
start. Keep the guard in **every** account scalper (acct1 and acct2) — drift
between copies re-introduces the churn.

## Orphaned helper/daemon scripts — quarantine, don't trust "defined" (2026-08-07)

**Symptom**: a `trailing_stop.py` script sits in `$HOME` with "trailing stop"
logic that is actually **inverse** protection: it computes the stop from
`max(cost_basis, market_value)` (treats growth as the stop reference), sums
unrealized losses as realized, and hits a dead `127.0.0.1:8081` port. No cron
or scheduler references it — it's orphaned dead weight, but if it were ever
scheduled it would mis-flatten.

**Fix**: quarantine by renaming to `.DISABLED` so nothing can execute it
(`mv trailing_stop.py _quarantined_20260807/trailing_stop.DISABLED.py`), and
make the scalpers the single risk owner. **Audit rule**: before trusting a
script, confirm (a) a cron/scheduler actually invokes it AND (b) its logic is
directionally correct — "stop/alert" names don't guarantee protection.

## `check_watchlist_alerts` / dead alert helpers — wire or delete (2026-08-07)

Reinforces the earlier "price alerts on all 10 was dead code" section: a
`check_watchlist_alerts()` re-entry helper, `setup_price_alerts()`, and
`check_rotation()` all existed but **never were called**. Strategy doc promised
"re-entry on 10% bounce + volume + news" — the code only wrote strings to the
decision log. Fix: wire `check_watchlist_alerts(top10, prices, state)` into the
cycle after position monitoring (and `add_to_watchlist` on exit), or delete the
dead helpers entirely rather than leave them claiming coverage. Before reporting
"re-entry/rotation/alerts work", `grep -rn "helper_name(" scripts/*.py` must show
a call site, not just the `def`.

## Moomoo `rel_volume: 1.0` stub — bypass the 5x gate with $ volume (2026-08-07)

Extends the pre-market Moomoo section: `premarket_moomoo.py` hardcodes
`"rel_volume": 1.0` (the rank API doesn't provide it), so the 5x relative-volume
gate `if g["rel_volume"] < HEAVY_VOL_MULT: continue` silently skips **every**
pre-market candidate. Fix: have the loader return `dollar_volume =
round(vol * price, 2)`, and branch the gate:
```python
if g.get("source") == "moomoo":
    if (g.get("dollar_volume") or 0) < 5.0 * MIN_VOLUME:
        continue
elif g["rel_volume"] < HEAVY_VOL_MULT:
    continue
```
Apply the branch in EVERY copy (acct1 core + scalp, moomoo scalper). Verify with
`grep -n 'source" == "moomoo' scripts/*.py`.