# Dry-Run ALL Trading Systems — Technique (2026-08-03)

When the user asks "do a dry run on all trading systems," the live scalpers have
**no `--dry-run` flag** and would place real (paper) orders. Run the full
decision pipeline safely with a read-only monkeypatch harness
(`scripts/dry_run_all.py` in this skill, mirrored at
`~/AppData/Local/hermes/scripts/dry_run_all.py`).

## Why the harness, not runpy
`runpy.run_path(..., run_name="__main__")` executes the whole file including the
`if __name__ == "__main__"` order path — with no chance to patch. Instead:
`importlib`-load the module, patch, then call `execute_cycle()`/`main()` yourself.

## The three non-negotiable steps
1. **Namespaced module key** — `mod_name = "drymod_" + name`. Registering a
   scalper under its bare name (`sys.modules["moomoo"]`) shadows the real
   `moomoo` SDK package that its own `from moomoo import ...` needs.
   Symptom if missed: `ImportError: cannot import name 'OpenQuoteContext' from
   'moomoo'`.
2. **Stub order fns to record, return fake-accepted** — Alpaca stock/crypto:
   `place_limit_buy/sell, place_market_sell, place_trailing_stop,
   place_stop_limit, place_limit_order`. Moomoo: patch the SDK class method
   `moomoo.OpenSecTradeContext.place_order` → `return (0, [])` (RET_OK).
3. **Stub `save_state`/`save_state_file` to a no-op.** The step people miss.

## The pitfall (real, 2026-08-03)
Stubbing the order fn to appear-successful makes the scalper's state machine
believe the buy "filled" → it **persists phantom positions + increments `trades`
into the real state file**. First run grew `moomoo_scalper_state.json`
355→918 bytes with phantom RITR/HYFM/UPC positions while the real Moomoo
SIMULATE broker held **zero** positions (EOD flatten already ran, state file
flag `today_flattened: true`).

**Verify read-only**: md5sum every state file before + after a full run; must be
byte-identical:
```bash
md5sum state/*.json *state*.json > /tmp/before.md5 && python dry_run_all.py all && md5sum -c /tmp/before.md5
```

## Recover an already-polluted state file
Broker is the source of truth for holdings. `position_list_query(trd_env=
TrdEnv.SIMULATE)` shows real positions (headers only = none held). Rewrite the
state file to match: empty `positions`, keep `last_top10`/`peak_equity`/
`today_flattened`, zero the inflated `trades`/`pnl`. Back up the corrupt copy
first (`cp state.json state.json.dryrun-corrupted-YYYYMMDD`).

## Interpreting results
- **Stock scalpers**: gate on market clock → when closed they log `market
  closed, next open ...` + place 0 stubbed orders. That is a PASS.
- **Crypto**: runs 24/7 → full cycle, 0 held visible.
- **Moomoo**: connects OpenD (port 11111), reports would-be buys.
- A would-be entry at a time the cron never fires (moomoo cron is `*/3 5-14 ET`
  but you run manually at 9:45 PM ET) is a manual-run artifact, NOT a live path
  — check the cron schedule before flagging it as a bug.

## Real bug this technique surfaced (2026-08-03)
Moomoo scalper's clock pre-flight silently failed **every cycle**:
`fetch_alpaca_clock()` called an undefined `alpaca_headers()` inside a
try/except, so the `NameError` was swallowed and the market-clock guard never
ran. Dry-run output: `Clock pre-flight skipped: name 'alpaca_headers' is not
defined`. Fix: inline the Alpaca auth headers
(`APCA-API-KEY-ID` / `APCA-API-SECRET-KEY`) in that function.

## Stale tests caveat
Pre-existing `pytest tests/` failures — `test_entry_gates` asserts retired ATR
constants, `test_ross_scalper_termination` references the deleted
`ross-scalper.py` — are stale tests, not live-path failures. Don't let them block
a dry-run sign-off; flag them separately.

## The 4 live scalpers mapped
| Harness target | Script | Kind |
|---|---|---|
| ruthless1 | ruthless-momentum-scalper.py | Alpaca stock acct1 |
| ruthless2 | ruthless-momentum-scalper-acct2.py | Alpaca stock acct2 |
| crypto | crypto-ruthless-scalper.py | Alpaca crypto (24/7) |
| moomoo | moomoo-ruthless-scalper.py | Moomoo SIMULATE |
